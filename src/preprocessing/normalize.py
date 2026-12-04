"""Redimensionnement et normalisation des images."""

from __future__ import annotations

import cv2
import numpy as np


def resize_image(image: np.ndarray, size: tuple[int, int] = (64, 224)) -> np.ndarray:
    """Redimensionne en respectant le format (hauteur, largeur)."""
    height, width = size
    return cv2.resize(image, (width, height), interpolation=cv2.INTER_AREA)


def normalize_image(
    image: np.ndarray,
    size: tuple[int, int] = (64, 224),
    mean: tuple[float, float, float] = (0.5, 0.5, 0.5),
    std: tuple[float, float, float] = (0.5, 0.5, 0.5),
) -> np.ndarray:
    """Redimensionne et normalise chaque canal sur l'intervalle centré."""
    resized = resize_image(image, size).astype(np.float32) / 255.0
    mean_array = np.asarray(mean, dtype=np.float32).reshape(1, 1, -1)
    std_array = np.asarray(std, dtype=np.float32).reshape(1, 1, -1)
    return (resized - mean_array) / std_array
