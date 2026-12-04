"""Vérifie la correction des transitions entre roues."""

import pytest

from src.postprocessing.consistency import apply_rollover_consistency


def test_uncertain_nine_rolls_over_when_lower_wheel_is_confident_zero():
    corrected = apply_rollover_consistency("01290", [0.9, 0.9, 0.9, 0.2, 0.99])
    assert corrected == "01300"


def test_confident_nine_is_not_modified():
    assert apply_rollover_consistency("01290", [0.9, 0.9, 0.9, 0.95, 0.99]) == "01290"


def test_rollover_does_not_wrap_the_maximum_index():
    assert apply_rollover_consistency("99990", [0.9, 0.9, 0.9, 0.1, 0.99]) == "99990"


def test_consistency_requires_five_digit_confidences():
    with pytest.raises(ValueError):
        apply_rollover_consistency("01290", [0.9])
