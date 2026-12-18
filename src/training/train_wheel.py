"""Entraînement du CNN partagé par roue, avec estimation de l'orientation des images.

Beaucoup d'images sont retournées de 180°. L'orientation n'étant pas annotée, on l'estime
à partir du label connu : à chaque tour, on compare la vraisemblance du label si l'image est
lue à l'endroit ou retournée, on garde la meilleure hypothèse, puis on continue l'entraînement.

Commande (à lancer depuis la racine du projet, les chemins des CSV sont relatifs) :

    uv run python -m src.training.train_wheel --splits data/splits --out experiments/wheel_cnn.pt
    uv run python -m src.training.train_wheel --eval-test   # une seule fois, en fin de projet
"""

from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import torch
from torch import nn
from torch.nn import functional

from src.models.wheel_cnn import (
    CASE_HEIGHT,
    CASE_WIDTH,
    WheelNet,
    choose_orientation,
    label_logprobs,
    make_cases,
    read_cases,
)


def read_split(csv_path: Path) -> tuple[list[str], list[str]]:
    """Lit un CSV de splits (colonnes image_path, label) en gardant les zéros initiaux."""
    frame = pd.read_csv(csv_path, dtype={"label": str}, keep_default_na=False)
    return frame["image_path"].tolist(), frame["label"].tolist()


def build_cases(paths: list[str]) -> tuple[np.ndarray, np.ndarray]:
    """Cases (N, 5, 60, 40) pour l'image à l'endroit et pour l'image retournée de 180°."""
    upright = np.empty((len(paths), 5, CASE_HEIGHT, CASE_WIDTH), dtype=np.uint8)
    rotated = np.empty_like(upright)
    for index, path in enumerate(paths):
        image = cv2.imread(path, cv2.IMREAD_COLOR)
        if image is None:
            raise FileNotFoundError(f"Image illisible : {path}")
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        upright[index] = make_cases(rgb, rotated=False)
        rotated[index] = make_cases(rgb, rotated=True)
    return upright, rotated


def digits_of(labels: list[str]) -> np.ndarray:
    """Chiffres cibles (N, 5) à partir des labels sous forme de chaînes."""
    return np.array([[int(char) for char in label] for label in labels], dtype=np.int64)


def augment(x: torch.Tensor) -> torch.Tensor:
    """Petites déformations (décalage, échelle, rotation) et variation de contraste."""
    count, device = x.shape[0], x.device
    angle = (torch.rand(count, device=device) * 2 - 1) * math.radians(6)
    scale = 1 + (torch.rand(count, device=device) * 2 - 1) * 0.10
    shift_x = (torch.rand(count, device=device) * 2 - 1) * 0.10
    shift_y = (torch.rand(count, device=device) * 2 - 1) * 0.12
    cos, sin = torch.cos(angle) / scale, torch.sin(angle) / scale
    theta = torch.stack(
        [torch.stack([cos, -sin, shift_x], dim=1), torch.stack([sin, cos, shift_y], dim=1)], dim=1
    )
    grid = functional.affine_grid(theta, list(x.shape), align_corners=False)
    x = functional.grid_sample(x, grid, padding_mode="border", align_corners=False)
    contrast = 0.7 + torch.rand(count, 1, 1, 1, device=device) * 0.6
    brightness = (torch.rand(count, 1, 1, 1, device=device) * 2 - 1) * 0.15
    return (x * contrast + brightness).clamp(0, 1)


def evaluate(
    net: nn.Module, upright: np.ndarray, rotated: np.ndarray, digits: np.ndarray
) -> dict[str, object]:
    """Exactitude de l'index entier et par position, orientation choisie sans le label."""
    predicted, _, use_rotated = read_cases(net, upright, rotated)
    correct = predicted.numpy() == digits
    best_rotated, _ = choose_orientation(
        label_logprobs(net, upright, digits), label_logprobs(net, rotated, digits)
    )
    return {
        "exact_match": float(correct.all(axis=1).mean()),
        "per_position": [round(float(value), 4) for value in correct.mean(axis=0)],
        "rotated_chosen": float(use_rotated.float().mean()),
        "orientation_agrees_with_label": float((use_rotated.numpy() == best_rotated).mean()),
    }


def pick_device(name: str) -> torch.device:
    """Choisit le périphérique : GPU si disponible (``auto``), sinon processeur."""
    if name == "auto":
        name = "cuda" if torch.cuda.is_available() else "cpu"
    return torch.device(name)


def train(args: argparse.Namespace) -> None:
    """Entraîne, estime l'orientation à chaque tour et garde le meilleur modèle sur val."""
    device = pick_device(args.device)
    print(f"Périphérique : {device}")
    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    started = time.time()
    splits = Path(args.splits)
    train_paths, train_labels = read_split(splits / "train.csv")
    val_paths, val_labels = read_split(splits / "val.csv")
    print(f"Lecture des images : {len(train_paths)} train, {len(val_paths)} val")
    up_train, rot_train = build_cases(train_paths)
    up_val, rot_val = build_cases(val_paths)
    y_train, y_val = digits_of(train_labels), digits_of(val_labels)

    net = WheelNet(width=args.width).to(device)
    steps_per_epoch = math.ceil(len(train_paths) * 5 / args.batch_size)
    total_steps = args.rounds * args.epochs_per_round * steps_per_epoch
    optimizer = torch.optim.AdamW(net.parameters(), lr=args.lr, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.OneCycleLR(
        optimizer, max_lr=args.lr, total_steps=total_steps, pct_start=0.1
    )
    rotated = np.zeros(len(train_paths), dtype=bool)  # tour 0 : tout est supposé à l'endroit
    history: list[dict[str, object]] = []
    best_exact, out = -1.0, Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    for round_index in range(args.rounds):
        cases = np.where(rotated[:, None, None, None], rot_train, up_train)
        wheels = torch.from_numpy(cases.reshape(-1, CASE_HEIGHT, CASE_WIDTH)).to(device)
        targets = torch.from_numpy(y_train.reshape(-1)).to(device)
        for epoch in range(args.epochs_per_round):
            net.train()
            order = torch.randperm(len(wheels), device=device)
            running = 0.0
            for start in range(0, len(order), args.batch_size):
                batch = order[start : start + args.batch_size]
                x = augment(wheels[batch].float().div(255.0).unsqueeze(1))
                loss = functional.cross_entropy(net(x), targets[batch], label_smoothing=0.05)
                optimizer.zero_grad()
                loss.backward()
                optimizer.step()
                scheduler.step()
                running += loss.item() * len(batch)
            print(f"tour {round_index} époque {epoch}: perte {running / len(order):.4f}")

        lp_up = label_logprobs(net, up_train, y_train)
        lp_rot = label_logprobs(net, rot_train, y_train)
        rotated, margin = choose_orientation(lp_up, lp_rot)
        metrics = evaluate(net, up_val, rot_val, y_val)
        metrics.update(round=round_index, train_rotated=float(rotated.mean()),
                       train_margin_median=float(np.median(margin)))
        history.append(metrics)
        print(f"== fin du tour {round_index}: {json.dumps(metrics)}")
        if metrics["exact_match"] > best_exact:  # type: ignore[operator]
            best_exact = float(metrics["exact_match"])  # type: ignore[arg-type]
            state = {key: value.cpu() for key, value in net.state_dict().items()}
            torch.save({"model": state, "width": args.width, "val": metrics}, out)

    orientation = pd.DataFrame({"image_path": train_paths, "rotated": rotated, "margin": margin})
    orientation.to_csv(out.with_name(out.stem + "_orientation_train.csv"), index=False)
    out.with_suffix(".json").write_text(
        json.dumps({"args": vars(args), "history": history, "seconds": time.time() - started},
                   indent=2, default=str),
        encoding="utf-8",
    )
    print(f"Meilleure exactitude val : {best_exact:.4f} -> {out}")
    if args.eval_test:
        evaluate_test(args, out, set(train_labels) | set(val_labels))


def evaluate_only(args: argparse.Namespace) -> None:
    """Évalue un checkpoint déjà entraîné sur le test officiel, sans réentraîner."""
    _, train_labels = read_split(Path(args.splits) / "train.csv")
    _, val_labels = read_split(Path(args.splits) / "val.csv")
    evaluate_test(args, Path(args.out), set(train_labels) | set(val_labels))


def evaluate_test(args: argparse.Namespace, checkpoint: Path, seen_labels: set[str]) -> None:
    """Évaluation finale sur le test officiel, séparée entre index vus et jamais vus."""
    state = torch.load(checkpoint, map_location="cpu", weights_only=True)
    net = WheelNet(width=state["width"]).to(pick_device(args.device))
    net.load_state_dict(state["model"])
    paths, labels = read_split(Path(args.splits) / "test.csv")
    upright, rotated = build_cases(paths)
    digits = digits_of(labels)
    predicted, _, _ = read_cases(net, upright, rotated)
    exact = (predicted.numpy() == digits).all(axis=1)
    seen = np.array([label in seen_labels for label in labels])
    report = {
        "test_exact_match": float(exact.mean()),
        "test_exact_match_seen_index": float(exact[seen].mean()) if seen.any() else None,
        "test_exact_match_unseen_index": float(exact[~seen].mean()) if (~seen).any() else None,
        "n_seen": int(seen.sum()),
        "n_unseen": int((~seen).sum()),
    }
    print(json.dumps(report, indent=2))
    Path(checkpoint).with_name(Path(checkpoint).stem + "_test.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )


def main() -> None:
    """Interface en ligne de commande."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--splits", default="data/splits")
    parser.add_argument("--out", default="experiments/wheel_cnn.pt")
    parser.add_argument("--rounds", type=int, default=4)
    parser.add_argument("--epochs-per-round", type=int, default=6)
    parser.add_argument("--batch-size", type=int, default=128)
    parser.add_argument("--lr", type=float, default=2e-3)
    parser.add_argument("--width", type=int, default=16)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--device", default="auto", help="auto, cpu ou cuda")
    parser.add_argument("--eval-test", action="store_true", help="entraîne puis évalue le test")
    parser.add_argument("--eval-only", action="store_true", help="évalue --out sans réentraîner")
    args = parser.parse_args()
    if args.eval_only:
        evaluate_only(args)
    else:
        train(args)


if __name__ == "__main__":
    main()
