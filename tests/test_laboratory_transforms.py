"""Actual pixel transform tests; these fixtures never enter the running UI as data."""

import numpy as np
import pytest

from app.ui.lab_transforms import (
    DEFAULT_STRESS,
    TRANSFORM_NAMES,
    apply_stress_transforms,
    parameters_for_sweep,
)


def _gradient() -> np.ndarray:
    x = np.linspace(0, 255, 220, dtype=np.uint8)
    y = np.linspace(0, 255, 72, dtype=np.uint8)
    xx, yy = np.meshgrid(x, y)
    return np.stack([xx, yy, (xx // 2 + yy // 2).astype(np.uint8)], axis=-1)


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("gaussian_blur", 3.0),
        ("motion_blur", 9),
        ("brightness", 25),
        ("contrast", 50),
        ("glare", 70),
        ("rotation", 11),
        ("jpeg_quality", 20),
        ("noise_std", 15.0),
        ("occlusion_percent", 25.0),
    ],
)
def test_each_stress_control_changes_real_pixels_and_preserves_shape(key, value):
    image = _gradient()
    parameters = dict(DEFAULT_STRESS)
    parameters[key] = value
    result = apply_stress_transforms(image, parameters, seed=42)
    assert result.shape == image.shape
    assert result.dtype == np.uint8
    assert not np.array_equal(result, image)


def test_noise_is_deterministic_when_seed_is_fixed():
    image = _gradient()
    parameters = dict(DEFAULT_STRESS, noise_std=12)
    first = apply_stress_transforms(image, parameters, seed=42)
    second = apply_stress_transforms(image, parameters, seed=42)
    assert np.array_equal(first, second)


@pytest.mark.parametrize(
    "parameters",
    [
        {"gaussian_blur": -1},
        {"motion_blur": 50},
        {"brightness": 101},
        {"contrast": 250},
        {"glare": 120},
        {"rotation": 31},
        {"jpeg_quality": 5},
        {"noise_std": 75},
        {"occlusion_percent": 60},
    ],
)
def test_stress_controls_reject_out_of_range_values(parameters):
    with pytest.raises(ValueError):
        apply_stress_transforms(_gradient(), parameters)


def test_bounded_sweep_maps_all_supported_transform_names():
    assert len(TRANSFORM_NAMES) == 9
    for name in TRANSFORM_NAMES:
        parameters = parameters_for_sweep(name, 0.75)
        assert isinstance(parameters, dict)
    with pytest.raises(ValueError):
        parameters_for_sweep("unknown", 0.5)
