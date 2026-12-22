"""Tests du CNN partagé par roue, sans checkpoint ni accès réseau."""

import cv2
import numpy as np
import pytest
import torch

from src.models.base import BaseReader, Reading
from src.models.wheel_cnn import (
    CASE_HEIGHT,
    CASE_WIDTH,
    WheelCNNReader,
    WheelNet,
    choose_orientation,
    make_cases,
    read_cases,
)


@pytest.fixture
def image() -> np.ndarray:
    return np.random.default_rng(42).integers(0, 256, (60, 200, 3), dtype=np.uint8)


def test_make_cases_gives_five_cases_of_expected_size(image):
    cases = make_cases(image)
    assert cases.shape == (5, CASE_HEIGHT, CASE_WIDTH)
    assert cases.dtype == np.uint8


def test_make_cases_accepts_other_sizes_and_gray_images():
    gray = np.random.default_rng(0).integers(0, 256, (48, 160), dtype=np.uint8)
    assert make_cases(gray).shape == (5, CASE_HEIGHT, CASE_WIDTH)


def test_rotated_hypothesis_reverses_and_flips_the_cases(image):
    upright = make_cases(image, rotated=False)
    rotated = make_cases(image, rotated=True)
    for index in range(5):
        expected = cv2.rotate(upright[4 - index], cv2.ROTATE_180)
        assert np.array_equal(rotated[index], expected)


def test_net_output_shape():
    logits = WheelNet()(torch.rand(7, 1, CASE_HEIGHT, CASE_WIDTH))
    assert logits.shape == (7, 10)


def test_net_ignores_global_brightness_and_contrast():
    net = WheelNet().eval()
    x = torch.rand(3, 1, CASE_HEIGHT, CASE_WIDTH)
    assert torch.allclose(net(x), net(0.5 * x + 0.2), atol=1e-4)


def test_reader_respects_the_common_contract(image):
    reader = WheelCNNReader()
    assert isinstance(reader, BaseReader)
    result = reader.predict(image)
    assert isinstance(result, Reading)
    assert len(result.text) == 5 and result.text.isdigit()
    assert len(result.digit_confidences) == 5
    assert 0.0 <= result.confidence <= 1.0


def test_reader_accepts_a_file_path(tmp_path, image):
    path = tmp_path / "meter.png"
    cv2.imwrite(str(path), image)
    assert len(WheelCNNReader().predict(path).text) == 5


def test_reader_loads_a_saved_checkpoint(tmp_path, image):
    first, second = WheelCNNReader(), WheelCNNReader()
    checkpoint = tmp_path / "wheel.pt"
    torch.save({"model": first.net.state_dict(), "width": 16}, checkpoint)
    second.load(checkpoint)
    assert first.predict(image).text == second.predict(image).text


def test_read_cases_returns_one_orientation_per_image(image):
    cases = np.stack([make_cases(image), make_cases(image)])
    rotated = np.stack([make_cases(image, True), make_cases(image, True)])
    digits, confidences, use_rotated = read_cases(WheelNet().eval(), cases, rotated)
    assert digits.shape == (2, 5) and confidences.shape == (2, 5)
    assert use_rotated.shape == (2,)


def test_choose_orientation_picks_the_more_likely_hypothesis():
    upright = np.log(np.array([[0.9] * 5, [0.1] * 5]))
    rotated = np.log(np.array([[0.2] * 5, [0.8] * 5]))
    chosen, margin = choose_orientation(upright, rotated)
    assert chosen.tolist() == [False, True]
    assert (margin > 0).all()
