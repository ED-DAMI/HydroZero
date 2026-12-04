"""Prétraitements classiques pour l'afficheur du compteur."""

from __future__ import annotations

import cv2
import numpy as np


def apply_clahe(image: np.ndarray, clip_limit: float = 2.0) -> np.ndarray:
    """Améliore localement le contraste, en préservant les images couleur."""
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB) if image.ndim == 3 else image
    if lab.ndim == 2:
        return cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=(8, 8)).apply(lab)
    lightness, a_channel, b_channel = cv2.split(lab)
    enhanced = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=(8, 8)).apply(lightness)
    return cv2.cvtColor(cv2.merge((enhanced, a_channel, b_channel)), cv2.COLOR_LAB2BGR)


def binarize(image: np.ndarray) -> np.ndarray:
    """Binarise automatiquement une image en niveaux de gris."""
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image
    return cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]


def deskew(image: np.ndarray) -> np.ndarray:
    """Redresse une image selon l'orientation dominante de ses pixels."""
    binary = binarize(image)
    coordinates = np.column_stack(np.where(binary < 255))
    if len(coordinates) < 2:
        return image.copy()
    angle = cv2.minAreaRect(coordinates.astype(np.float32))[-1]
    angle = -(90 + angle) if angle < -45 else -angle
    height, width = image.shape[:2]
    matrix = cv2.getRotationMatrix2D((width / 2, height / 2), angle, 1.0)
    return cv2.warpAffine(image, matrix, (width, height), flags=cv2.INTER_CUBIC)


def segment_digits(image: np.ndarray) -> list[np.ndarray]:
    """Découpe un afficheur aligné en cinq bandes verticales égales."""
    width = image.shape[1]
    boundaries = np.linspace(0, width, 6, dtype=int)
    return [image[:, boundaries[index] : boundaries[index + 1]] for index in range(5)]
