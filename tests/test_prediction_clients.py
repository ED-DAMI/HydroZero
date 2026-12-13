"""Tests for front-end prediction providers."""

import numpy as np
import pytest

from app.prediction_clients import MockPredictionClient


def test_mock_prediction_is_a_five_digit_reading_with_leading_zeros():
    reading = MockPredictionClient().predict(np.zeros((32, 64, 3), dtype=np.uint8))

    assert reading.text == "00427"
    assert len(reading.digit_confidences) == 5
    assert reading.confidence == pytest.approx(0.58)


@pytest.mark.parametrize(
    "image",
    [np.zeros((0, 64, 3), dtype=np.uint8), np.zeros((32, 64), dtype=np.uint8)],
)
def test_mock_prediction_rejects_empty_or_non_rgb_images(image):
    with pytest.raises(ValueError, match="non-empty RGB image"):
        MockPredictionClient().predict(image)
