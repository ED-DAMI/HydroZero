"""Recadrage et redressement géométrique de l'afficheur."""

from __future__ import annotations

import cv2
import numpy as np


def crop_display(image: np.ndarray, box: tuple[int, int, int, int] | None = None) -> np.ndarray:
    """Recadre une boîte x1,y1,x2,y2, ou retourne l'image sans boîte."""
    if box is None:
        return image.copy()
    x1, y1, x2, y2 = box
    height, width = image.shape[:2]
    x1, x2 = max(0, min(width, x1)), max(0, min(width, x2))
    y1, y2 = max(0, min(height, y1)), max(0, min(height, y2))
    if x2 <= x1 or y2 <= y1:
        raise ValueError(f"Boîte de recadrage vide ou invalide : {box}")
    return image[y1:y2, x1:x2].copy()


def rectify_display(image: np.ndarray, corners: np.ndarray) -> np.ndarray:
    """Redresse un quadrilatère d'afficheur en rectangle frontal."""
    points = np.asarray(corners, dtype=np.float32).reshape(4, 2)
    top_left, top_right, bottom_right, bottom_left = points
    width = max(
        int(np.linalg.norm(bottom_right - bottom_left)),
        int(np.linalg.norm(top_right - top_left)),
        1,
    )
    height = max(
        int(np.linalg.norm(top_right - bottom_right)),
        int(np.linalg.norm(top_left - bottom_left)),
        1,
    )
    destination = np.array(
        [[0, 0], [width - 1, 0], [width - 1, height - 1], [0, height - 1]],
        dtype=np.float32,
    )
    matrix = cv2.getPerspectiveTransform(points, destination)
    return cv2.warpPerspective(image, matrix, (width, height))
