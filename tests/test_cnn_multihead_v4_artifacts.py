"""Integrity checks for the committed V4 validation reproduction artifacts."""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT = ROOT / "experiments" / "cnn_multihead_v4"


def test_v4_validation_artifacts_match_manifest_and_keep_leading_zeroes() -> None:
    manifest = json.loads((EXPERIMENT / "evaluation_manifest.json").read_text(encoding="utf-8"))
    metrics = json.loads((EXPERIMENT / "metrics.json").read_text(encoding="utf-8"))

    assert manifest["evaluation_kind"].startswith("newly reproduced validation")
    assert manifest["official_test_evaluated"] is False
    assert manifest["training_or_tuning_performed"] is False
    for filename, expected_hash in manifest["generated_artifacts"].items():
        actual_hash = hashlib.sha256((EXPERIMENT / filename).read_bytes()).hexdigest()
        assert actual_hash == expected_hash, filename

    with (EXPERIMENT / "predictions_validation.csv").open(
        newline="", encoding="utf-8"
    ) as prediction_file:
        rows = list(csv.DictReader(prediction_file))
    assert len(rows) == 1680
    assert rows[0]["filename"] == "train889.jpg"
    assert rows[0]["target"] == rows[0]["raw_prediction"] == rows[0]["prediction"] == "00029"
    assert all(
        len(row["target"]) == len(row["raw_prediction"]) == len(row["prediction"]) == 5
        for row in rows
    )
    assert metrics["postprocessed"]["exact_match"] == 1342 / 1680
    assert metrics["postprocessed"]["digit_accuracy"] == 0.9486904761904762
