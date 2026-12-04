"""Vérifie la conservation des zéros initiaux et le format des index."""

import cv2
import numpy as np
import pandas as pd
import pytest

from src.data.dataset import MeterDataset
from src.postprocessing.format import format_reading, is_valid_reading


def test_leading_zero_survives_csv_dataset_and_format(tmp_path):
    image_path = tmp_path / "sample.png"
    assert cv2.imwrite(str(image_path), np.zeros((64, 224, 3), dtype=np.uint8))
    csv_path = tmp_path / "split.csv"
    pd.DataFrame([{"image_path": str(image_path), "label": "00427"}]).to_csv(
        csv_path, index=False
    )

    image, label, digits = MeterDataset(csv_path)[0]

    assert image.shape == (3, 64, 224)
    assert label == "00427"
    assert digits.tolist() == [0, 0, 4, 2, 7]
    assert format_reading(label) == "00427"


@pytest.mark.parametrize(
    ("value", "expected"),
    [("00427", "00427"), ("427", "00427"), ("0", "00000")],
)
def test_format_padding(value, expected):
    assert format_reading(value) == expected


@pytest.mark.parametrize("value", ["123456", "-1234", "12a45", ""])
def test_format_rejects_non_five_digit_values(value):
    with pytest.raises(ValueError):
        format_reading(value)


def test_format_never_accepts_an_integer():
    with pytest.raises(TypeError):
        format_reading(427)  # type: ignore[arg-type]


def test_regex_validation_is_exact():
    assert is_valid_reading("00427")
    assert not is_valid_reading("427")
    assert not is_valid_reading("00a27")
