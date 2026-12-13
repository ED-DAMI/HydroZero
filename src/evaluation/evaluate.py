"""Évaluation d'un lecteur sur un split CSV."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
import torch
import yaml
from tqdm import tqdm

from src.evaluation.metrics import (
    character_error_rate,
    digit_accuracy,
    exact_match,
    last_digit_within_one,
    position_accuracy,
)
from src.inference.pipeline import MeterReadingPipeline
from src.postprocessing.confidence import global_confidence
from src.postprocessing.consistency import apply_rollover_consistency
from src.postprocessing.format import format_reading


def _predict_cnn_in_batches(
    pipeline: MeterReadingPipeline,
    csv_path: Path,
    batch_size: int,
    split: str,
) -> tuple[list[str], list[float]]:
    """Évalue le CNN par lots tout en conservant le post-traitement de l'application."""
    from torch.utils.data import DataLoader

    from src.data.augmentations import eval_augmentations
    from src.data.dataset import MeterDataset

    options = pipeline.config
    reader = pipeline.reader
    if not isinstance(reader, torch.nn.Module):
        raise TypeError("L'évaluation par lots nécessite un lecteur PyTorch.")
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    reader.to(device).eval()
    dataset = MeterDataset(
        csv_path,
        tuple(options.get("data", {}).get("image_size", (64, 224))),
        eval_augmentations(),
    )
    loader = DataLoader(dataset, batch_size=batch_size, shuffle=False)
    predictions: list[str] = []
    confidences: list[float] = []
    with torch.inference_mode():
        for images, _labels, _digits in tqdm(loader, desc=f"Évaluation {split}", unit="batch"):
            logits = reader(images.to(device))
            probabilities = logits.softmax(dim=-1)
            scores, digits = probabilities.max(dim=-1)
            for digit_row, score_row in zip(
                digits.cpu().tolist(), scores.cpu().tolist(), strict=True
            ):
                text = format_reading("".join(str(digit) for digit in digit_row))
                digit_confidences = [float(score) for score in score_row]
                text = apply_rollover_consistency(text, digit_confidences)
                predictions.append(text)
                confidences.append(global_confidence(digit_confidences))
    return predictions, confidences


def evaluate(config: Path, weights: Path | None, split: str) -> dict[str, object]:
    """Prédit un split et retourne les métriques principales."""
    options = yaml.safe_load(config.read_text(encoding="utf-8"))
    csv_path = Path(options["data"][split])
    frame = pd.read_csv(csv_path, dtype={"label": str}, keep_default_na=False)
    pipeline = MeterReadingPipeline.from_config(options, weights)
    model_name = options.get("model", {}).get("name")
    has_clahe = options.get("preprocessing", {}).get("clahe", False)
    if model_name == "cnn_multihead" and pipeline.detector is None and not has_clahe:
        batch_size = int(options.get("evaluation", {}).get("batch_size", 64))
        predictions, confidences = _predict_cnn_in_batches(pipeline, csv_path, batch_size, split)
    else:
        predictions = []
        confidences = []
        for image_path in tqdm(frame["image_path"], desc=f"Évaluation {split}"):
            reading = pipeline.read(image_path)
            predictions.append(reading.text)
            confidences.append(reading.confidence)
    targets = frame["label"].tolist()
    results: dict[str, object] = {
        "exact_match": exact_match(predictions, targets),
        "digit_accuracy": digit_accuracy(predictions, targets),
        "position_accuracy": position_accuracy(predictions, targets),
        "cer": character_error_rate(predictions, targets),
        "last_digit_within_one": last_digit_within_one(predictions, targets),
    }
    output = pd.DataFrame(
        {
            "image_path": frame["image_path"],
            "target": targets,
            "prediction": predictions,
            "confidence": confidences,
        }
    )
    output_path = Path("experiments") / f"{config.stem}_{split}_predictions.csv"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output.to_csv(output_path, index=False)
    print(results)
    print(f"Prédictions sauvegardées : {output_path}")
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--weights", type=Path)
    parser.add_argument("--split", choices=("train", "val", "test"), default="test")
    args = parser.parse_args()
    evaluate(args.config, args.weights, args.split)


if __name__ == "__main__":
    main()
