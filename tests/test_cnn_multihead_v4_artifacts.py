"""Integrity checks for the committed V4 validation reproduction artifacts."""

from __future__ import annotations

import csv
import hashlib
import json
import math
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


def test_publication_figures_trace_to_validation_data_and_measured_architecture() -> None:
    manifest = json.loads((EXPERIMENT / "evaluation_manifest.json").read_text(encoding="utf-8"))
    metrics = json.loads((EXPERIMENT / "metrics.json").read_text(encoding="utf-8"))
    checkpoint = ROOT / manifest["checkpoint"]["path"]
    split = ROOT / manifest["validation_split"]["path"]
    reproduction_script = ROOT / manifest["reproduction_script"]["path"]
    figure_script = ROOT / manifest["figure_refinement"]["source_script"]
    assert hashlib.sha256(checkpoint.read_bytes()).hexdigest() == manifest["checkpoint"]["sha256"]
    assert (
        hashlib.sha256(split.read_bytes()).hexdigest()
        == manifest["validation_split"]["sha256_raw_bytes"]
    )
    assert (
        hashlib.sha256(reproduction_script.read_bytes()).hexdigest()
        == manifest["reproduction_script"]["sha256"]
    )
    assert (
        hashlib.sha256((ROOT / figure_script).read_bytes()).hexdigest()
        == manifest["figure_refinement"]["source_sha256"]
    )
    derived = metrics["publication_derived_analysis"]
    expected_stems = [
        "architecture_cnn",
        "model_evolution",
        "aspect_ratio_comparison",
        "confusion_validation",
        "confusion_normalized_validation",
        "confusion_off_diagonal_validation",
        "precision_position_validation",
        "errors_validation",
        "difficulty_analysis_validation",
        "half_digit_annotation_coverage",
        "performance_summary",
    ]
    for stem in expected_stems:
        for suffix in ("", "_print", "_fr", "_fr_print"):
            for extension in ("png", "svg"):
                assert f"{stem}{suffix}.{extension}" in manifest["generated_artifacts"]
    assert {"architecture_cnn.mmd", "architecture_cnn_fr.mmd"}.issubset(
        manifest["generated_artifacts"]
    )
    assert manifest["figure_refinement"]["validation_inference_performed"] is False
    assert manifest["figure_refinement"]["official_test_evaluated"] is False
    assert manifest["figure_refinement"]["styles"] == ["Clear Water", "white print"]
    assert manifest["figure_refinement"]["languages"] == ["English", "French"]
    assert manifest["architecture_probe"]["model_display_name"] == (
        "CNN Multi-head ResNet18 (V4)"
    )
    assert manifest["architecture_probe"]["input_nchw"] == [1, 3, 48, 160]
    assert manifest["architecture_probe"]["stages_nchw"]["layer4"] == [1, 512, 2, 5]
    assert manifest["architecture_probe"]["adaptive_pool_nchw"] == [1, 512, 1, 5]
    assert manifest["architecture_probe"]["position_features_npc"] == [1, 5, 512]
    assert manifest["architecture_probe"]["logits_npc"] == [1, 5, 10]

    assert derived["validation_reading_error_distribution_0_to_5"] == [1342, 264, 58, 13, 3, 0]
    assert derived["fully_correct_readings"] == 1342
    assert derived["incorrect_readings"] == 338
    assert derived["incorrect_digit_positions"] == 431
    assert derived["total_digit_positions"] == 8400
    assert derived["incorrect_digits_by_position"] == [23, 59, 40, 79, 230]
    assert math.isclose(derived["fifth_digit_error_share"], 230 / 431)
    assert derived["rollover_postprocessing_changed_rows"] == 0
    assert math.isclose(
        derived["official_test_minus_validation_exact_match_percentage_points"],
        13.61904761904762,
    )
    assert all(math.isclose(sum(row), 100.0, abs_tol=1e-9) for row in derived[
        "row_normalized_confusion_percent"
    ])

    half_digit = derived["half_digit"]
    assert half_digit["positive"]["n"] == 59
    assert half_digit["negative"]["n"] == 41
    assert half_digit["unknown"] == 1580
    assert half_digit["unknown_d5"]["n"] == 1580
    assert half_digit["unknown_d5"]["d5_errors"] == 212
    assert 0 < half_digit["positive"]["wilson_95"][0] < half_digit["positive"]["wilson_95"][1] < 1

    with (EXPERIMENT / "confusion_validation_counts.csv").open(
        newline="", encoding="utf-8"
    ) as matrix_file:
        rows = list(csv.reader(matrix_file))
    recorded = metrics["error_analysis"]["confusion_matrix_actual_rows_predicted_columns"]
    assert len(rows) == 11
    assert [int(value) for value in rows[1][1:]] == recorded[0]
    assert sum(int(value) for value in rows[1][1:]) == 3174
