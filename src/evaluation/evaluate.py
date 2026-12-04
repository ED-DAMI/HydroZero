"""Évaluation d'un lecteur sur un split CSV."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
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


def evaluate(config: Path, weights: Path | None, split: str) -> dict[str, object]:
    """Prédit un split et retourne les métriques principales."""
    options = yaml.safe_load(config.read_text(encoding="utf-8"))
    csv_path = Path(options["data"][split])
    frame = pd.read_csv(csv_path, dtype={"label": str}, keep_default_na=False)
    pipeline = MeterReadingPipeline.from_config(options, weights)
    predictions: list[str] = []
    confidences: list[float] = []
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
        {"image_path": frame["image_path"], "target": targets, "prediction": predictions, "confidence": confidences}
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
