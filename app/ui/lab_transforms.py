"""Deterministic, image-derived robustness transforms for Stress Lab."""

from __future__ import annotations

from typing import Any

import cv2
import numpy as np

TRANSFORM_NAMES = (
    "Gaussian blur",
    "Motion blur",
    "Brightness",
    "Contrast",
    "Glare",
    "Rotation",
    "JPEG compression",
    "Gaussian noise",
    "Partial occlusion",
)

DEFAULT_STRESS = {
    "gaussian_blur": 0.0,
    "motion_blur": 0,
    "brightness": 0,
    "contrast": 100,
    "glare": 0,
    "rotation": 0,
    "jpeg_quality": 100,
    "noise_std": 0,
    "occlusion_percent": 0,
}


def apply_stress_transforms(
    image: np.ndarray, parameters: dict[str, Any], *, seed: int = 42
) -> np.ndarray:
    """Apply real pixel transformations to a non-empty RGB image."""
    source = np.asarray(image)
    if source.ndim != 3 or source.shape[-1] != 3 or source.size == 0:
        raise ValueError("Stress transforms require a non-empty HWC RGB image.")
    result = np.clip(source, 0, 255).astype(np.uint8).copy()

    sigma = float(parameters.get("gaussian_blur", 0))
    if sigma < 0 or sigma > 12:
        raise ValueError("Gaussian blur sigma must be between 0 and 12.")
    if sigma > 0:
        radius = min(25, max(1, int(np.ceil(3 * sigma))))
        result = cv2.GaussianBlur(result, (2 * radius + 1, 2 * radius + 1), sigma)

    motion = int(parameters.get("motion_blur", 0))
    if motion < 0 or motion > 31:
        raise ValueError("Motion blur size must be between 0 and 31.")
    if motion > 0:
        size = motion if motion % 2 else motion + 1
        kernel = np.zeros((size, size), dtype=np.float32)
        kernel[size // 2, :] = 1.0 / size
        result = cv2.filter2D(result, -1, kernel)

    brightness = int(parameters.get("brightness", 0))
    if not -100 <= brightness <= 100:
        raise ValueError("Brightness offset must be between -100 and 100.")
    contrast = float(parameters.get("contrast", 100)) / 100.0
    if not 0 <= contrast <= 2:
        raise ValueError("Contrast factor must be between 0 and 2.")
    if brightness != 0 or contrast != 1:
        result = np.clip(
            (result.astype(np.float32) - 127.5) * contrast + 127.5 + brightness, 0, 255
        )
        result = np.rint(result).astype(np.uint8)

    glare = float(parameters.get("glare", 0))
    if not 0 <= glare <= 100:
        raise ValueError("Glare strength must be between 0 and 100.")
    if glare > 0:
        height, width = result.shape[:2]
        yy, xx = np.mgrid[0:height, 0:width]
        radius_x, radius_y = max(1, width * 0.18), max(1, height * 0.42)
        mask = np.exp(
            -(((xx - width * 0.78) / radius_x) ** 2 + ((yy - height * 0.25) / radius_y) ** 2)
        )
        alpha = (glare / 100.0 * 0.78 * mask).astype(np.float32)[..., None]
        result = np.rint(result * (1 - alpha) + 255 * alpha).clip(0, 255).astype(np.uint8)

    angle = float(parameters.get("rotation", 0))
    if not -30 <= angle <= 30:
        raise ValueError("Rotation must be between -30 and 30 degrees.")
    if angle != 0:
        height, width = result.shape[:2]
        matrix = cv2.getRotationMatrix2D((width / 2, height / 2), angle, 1.0)
        result = cv2.warpAffine(
            result,
            matrix,
            (width, height),
            flags=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_REFLECT_101,
        )

    quality = int(parameters.get("jpeg_quality", 100))
    if not 10 <= quality <= 100:
        raise ValueError("JPEG quality must be between 10 and 100.")
    if quality < 100:
        ok, encoded = cv2.imencode(
            ".jpg", cv2.cvtColor(result, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, quality]
        )
        if not ok:
            raise RuntimeError("OpenCV could not encode the compressed image.")
        decoded = cv2.imdecode(encoded, cv2.IMREAD_COLOR)
        if decoded is None:
            raise RuntimeError("OpenCV could not decode the compressed image.")
        result = cv2.cvtColor(decoded, cv2.COLOR_BGR2RGB)

    noise_std = float(parameters.get("noise_std", 0))
    if not 0 <= noise_std <= 50:
        raise ValueError("Noise standard deviation must be between 0 and 50.")
    if noise_std > 0:
        rng = np.random.default_rng(seed)
        noise = rng.normal(0, noise_std, size=result.shape)
        result = np.rint(result.astype(np.float32) + noise).clip(0, 255).astype(np.uint8)

    occlusion = float(parameters.get("occlusion_percent", 0))
    if not 0 <= occlusion <= 50:
        raise ValueError("Occlusion width must be between 0 and 50 percent.")
    if occlusion > 0:
        height, width = result.shape[:2]
        patch_width = min(width, max(1, round(width * occlusion / 100)))
        patch_height = min(height, max(1, round(height * min(occlusion, 45) / 100)))
        x0 = max(0, (width - patch_width) // 2)
        y0 = max(0, (height - patch_height) // 2)
        result[y0 : y0 + patch_height, x0 : x0 + patch_width] = 0

    return result


def parameters_for_sweep(transform_name: str, intensity: float) -> dict[str, Any]:
    """Return one bounded transform setting for an explicitly requested sweep step."""
    if transform_name not in TRANSFORM_NAMES or not 0 <= intensity <= 1:
        raise ValueError("Unknown stress transform or intensity outside [0, 1].")
    parameters = dict(DEFAULT_STRESS)
    if transform_name == "Gaussian blur":
        parameters["gaussian_blur"] = 8.0 * intensity
    elif transform_name == "Motion blur":
        parameters["motion_blur"] = round(21 * intensity)
    elif transform_name == "Brightness":
        parameters["brightness"] = round(65 * intensity)
    elif transform_name == "Contrast":
        parameters["contrast"] = round(100 - 75 * intensity)
    elif transform_name == "Glare":
        parameters["glare"] = round(90 * intensity)
    elif transform_name == "Rotation":
        parameters["rotation"] = round(18 * intensity, 1)
    elif transform_name == "JPEG compression":
        parameters["jpeg_quality"] = round(100 - 85 * intensity)
    elif transform_name == "Gaussian noise":
        parameters["noise_std"] = round(36 * intensity, 1)
    elif transform_name == "Partial occlusion":
        parameters["occlusion_percent"] = round(42 * intensity, 1)
    return parameters
