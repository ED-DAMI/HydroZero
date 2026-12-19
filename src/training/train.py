"""Entraînement reproductible depuis un fichier YAML."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import torch
import yaml
from torch.utils.data import DataLoader
from torch.utils.tensorboard import SummaryWriter
from tqdm import tqdm

from src.data.augmentations import eval_augmentations, train_augmentations
from src.data.dataset import MeterDataset
from src.models.factory import build_reader
from src.postprocessing.consistency import apply_rollover_consistency
from src.postprocessing.format import format_reading
from src.training.losses import ctc_loss, multihead_cross_entropy
from src.training.schedulers import build_scheduler, set_backbone_trainable
from src.utils.seeding import seed_everything


def _read_config(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as file:
        result = yaml.safe_load(file)
    if not isinstance(result, dict):
        raise ValueError(f"Configuration YAML invalide : {path}")
    return result


def _compute_loss(
    name: str, model: torch.nn.Module, images: torch.Tensor, digits: torch.Tensor
) -> torch.Tensor:
    if name in {"cnn_multihead", "vit_multihead", "vit_queries"}:
        return multihead_cross_entropy(model(images), digits)
    if name == "crnn_ctc":
        log_probs = model(images)
        targets = (digits + 1).flatten()
        input_lengths = torch.full((images.shape[0],), log_probs.shape[0], dtype=torch.long)
        target_lengths = torch.full((images.shape[0],), 5, dtype=torch.long)
        return ctc_loss(log_probs, targets, input_lengths, target_lengths)
    if name == "trocr_small":
        labels = torch.cat(
            (
                digits + 2,
                torch.full((digits.shape[0], 1), 11, dtype=torch.long, device=digits.device),
            ),
            dim=1,
        )
        return model.model(pixel_values=images, labels=labels).loss
    raise ValueError(f"La perte pour {name!r} n'est pas définie.")


def _accuracy(
    name: str, model: torch.nn.Module, images: torch.Tensor, digits: torch.Tensor
) -> float:
    if name in {"cnn_multihead", "vit_multihead", "vit_queries"}:
        return float((model(images).argmax(dim=-1) == digits).all(dim=1).float().mean().item())
    return float("nan")


def train(config_path: Path) -> Path:
    """Entraîne un modèle, avec validation, early stopping et meilleur checkpoint."""
    config = _read_config(config_path)
    seed_everything(int(config.get("seed", 42)))
    model_config = config.get("model", {})
    name = model_config.get("name")
    if name == "detector_yolo":
        raise NotImplementedError(
            "L'entraînement YOLO nécessite un dataset de détection au format Ultralytics; "
            "le CSV de lecture ne contient pas de boîtes annotées."
        )
    model = build_reader(config)
    if name == "baseline_hog_svm":
        model.fit(config["data"]["train"])
        output = Path("models") / f"{config_path.stem}.joblib"
        output.parent.mkdir(parents=True, exist_ok=True)
        model.save(output)
        return output
    if not isinstance(model, torch.nn.Module):
        raise TypeError(f"{name} ne fournit pas un module PyTorch entraînable.")

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)
    train_dataset = MeterDataset(
        config["data"]["train"],
        tuple(config["data"].get("image_size", (64, 224))),
        train_augmentations(),
    )
    val_dataset = MeterDataset(
        config["data"]["val"],
        tuple(config["data"].get("image_size", (64, 224))),
        eval_augmentations(),
    )
    batch_size = int(config.get("train", {}).get("batch_size", 32))
    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True)
    val_loader = DataLoader(val_dataset, batch_size=batch_size)
    options = config.get("train", {})
    supports_exact_match = name in {"cnn_multihead", "vit_multihead", "vit_queries"}
    selection_metric = str(options.get("selection_metric", "val_loss"))
    if selection_metric not in {"val_loss", "exact_match"}:
        raise ValueError("train.selection_metric doit valoir 'val_loss' ou 'exact_match'.")
    if selection_metric == "exact_match" and not supports_exact_match:
        raise ValueError(f"{name} ne fournit pas d'exact match de validation pour la sélection.")
    epochs = int(options.get("epochs", 1))
    learning_rate = float(options.get("lr", 3e-4))
    if name == "cnn_multihead":
        backbone_lr = float(options.get("backbone_lr", learning_rate * 0.1))
        optimizer_parameters = [
            {"params": model.backbone.parameters(), "lr": backbone_lr},
            {"params": model.heads.parameters(), "lr": learning_rate},
        ]
    else:
        optimizer_parameters = model.parameters()
    optimizer = torch.optim.AdamW(
        optimizer_parameters,
        lr=learning_rate,
        weight_decay=float(options.get("weight_decay", 0.0)),
    )
    scheduler = build_scheduler(
        optimizer,
        options.get("scheduler", "cosine"),
        epochs * max(1, len(train_loader)),
        int(options.get("warmup_steps", 0)),
    )
    patience = int(options.get("patience", 7))
    freeze_epochs = int(options.get("freeze_epochs", 0))
    run_dir = Path("experiments") / config_path.stem
    run_dir.mkdir(parents=True, exist_ok=True)
    writer = SummaryWriter(str(run_dir / "tensorboard"))
    checkpoint = Path("models") / f"{config_path.stem}.pt"
    checkpoint.parent.mkdir(parents=True, exist_ok=True)
    best_loss, best_exact_match, stale_epochs, step = float("inf"), -1.0, 0, 0
    for epoch in range(epochs):
        set_backbone_trainable(model, epoch, freeze_epochs)
        model.train()
        for images, _labels, digits in tqdm(
            train_loader,
            desc=f"train {epoch + 1}/{epochs}",
            unit="batch",
            dynamic_ncols=True,
            leave=False,
        ):
            images, digits = images.to(device), digits.to(device)
            optimizer.zero_grad(set_to_none=True)
            loss = _compute_loss(name, model, images, digits)
            loss.backward()
            optimizer.step()
            scheduler.step()
            writer.add_scalar("train/loss", loss.item(), step)
            step += 1
        model.eval()
        validation_loss_total = 0.0
        validation_examples = 0
        exact_match_count = 0
        val_exact_match: float | None = None
        with torch.inference_mode():
            for images, _labels, digits in tqdm(
                val_loader,
                desc=f"val {epoch + 1}/{epochs}",
                unit="batch",
                dynamic_ncols=True,
                leave=False,
            ):
                images, digits = images.to(device), digits.to(device)
                batch_examples = images.shape[0]
                if supports_exact_match:
                    logits = model(images)
                    loss = multihead_cross_entropy(logits, digits)
                    probabilities = logits.softmax(dim=-1)
                    digit_scores, predicted_digits = probabilities.max(dim=-1)
                    for prediction_row, score_row, target_row in zip(
                        predicted_digits.cpu().tolist(),
                        digit_scores.cpu().tolist(),
                        digits.cpu().tolist(),
                        strict=True,
                    ):
                        text = format_reading("".join(str(digit) for digit in prediction_row))
                        text = apply_rollover_consistency(text, [float(score) for score in score_row])
                        target = "".join(str(digit) for digit in target_row)
                        exact_match_count += int(text == target)
                else:
                    loss = _compute_loss(name, model, images, digits)
                validation_loss_total += float(loss.item()) * batch_examples
                validation_examples += batch_examples
        val_loss = validation_loss_total / max(1, validation_examples)
        writer.add_scalar("val/loss", val_loss, epoch)
        if supports_exact_match:
            val_exact_match = exact_match_count / max(1, validation_examples)
            writer.add_scalar("val/exact_match", val_exact_match, epoch)
        metric_text = f"epoch={epoch + 1}/{epochs} val_loss={val_loss:.5f}"
        if val_exact_match is not None:
            metric_text += f" val_exact_match={val_exact_match:.5f}"
        print(metric_text)
        improved = val_loss < best_loss
        if selection_metric == "exact_match":
            assert val_exact_match is not None
            improved = val_exact_match > best_exact_match or (
                val_exact_match == best_exact_match and val_loss < best_loss
            )
        if improved:
            best_loss, stale_epochs = val_loss, 0
            if val_exact_match is not None:
                best_exact_match = val_exact_match
            torch.save(
                {
                    "model": model.state_dict(),
                    "epoch": epoch,
                    "val_loss": val_loss,
                    "val_exact_match": val_exact_match,
                    "selection_metric": selection_metric,
                    "config": config,
                },
                checkpoint,
            )
        else:
            stale_epochs += 1
            if stale_epochs >= patience:
                print(f"Arrêt anticipé après {epoch + 1} époques.")
                break
    writer.close()
    return checkpoint


def main() -> None:
    """Point d'entrée de la commande d'entraînement."""
    parser = argparse.ArgumentParser(
        description="Entraîner un lecteur à partir d'une configuration YAML."
    )
    parser.add_argument("--config", type=Path, required=True, help="Fichier YAML d'expérience.")
    args = parser.parse_args()
    output = train(args.config)
    print(f"Meilleur modèle sauvegardé : {output}")


if __name__ == "__main__":
    main()
