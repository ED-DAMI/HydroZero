"""Cas de référence des métriques d'évaluation."""

import pytest

from src.evaluation.metrics import (
    character_error_rate,
    coverage_precision_curve,
    digit_accuracy,
    exact_match,
    last_digit_within_one,
    position_accuracy,
)


def test_metrics_on_known_predictions():
    predictions = ["00427", "12000"]
    targets = ["00427", "12001"]

    assert exact_match(predictions, targets) == 0.5
    assert digit_accuracy(predictions, targets) == 0.9
    assert position_accuracy(predictions, targets) == [1, 1, 1, 1, 0.5]
    assert character_error_rate(predictions, targets) == 0.1
    assert last_digit_within_one(predictions, targets) == 1.0


def test_coverage_precision_uses_rejection_thresholds():
    curve = coverage_precision_curve(
        ["00427", "00428"], ["00427", "00427"], [0.9, 0.2], thresholds=[0.0, 0.5]
    )

    assert curve == [
        {"threshold": 0.0, "coverage": 1.0, "precision": 0.5},
        {"threshold": 0.5, "coverage": 0.5, "precision": 1.0},
    ]


def test_metrics_reject_non_five_digit_strings():
    with pytest.raises(ValueError):
        exact_match(["427"], ["00427"])
