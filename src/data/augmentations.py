"""Pipelines d'augmentation Albumentations pour les images de compteurs."""

from __future__ import annotations

import cv2
import numpy as np
import albumentations as A


def _synthetic_glare(image: np.ndarray, **_: object) -> np.ndarray:
    """Ajoute un reflet elliptique doux sans altérer la forme de l'image."""
    height, width = image.shape[:2]
    overlay = np.zeros_like(image, dtype=np.uint8)
    center = (int(width * 0.65), int(height * 0.35))
    axes = (max(2, width // 6), max(2, height // 3))
    cv2.ellipse(overlay, center, axes, -25, 0, 360, (255, 255, 255), -1)
    overlay = cv2.GaussianBlur(overlay, (0, 0), sigmaX=max(1, width / 30))
    return cv2.addWeighted(image, 0.82, overlay, 0.45, 0)


def train_augmentations() -> A.Compose:
    """Construit les augmentations aléatoires de l'entraînement."""
    return A.Compose(
        [
            A.OneOf(
                [
                    A.GaussianBlur(blur_limit=(3, 7)),
                    A.MotionBlur(blur_limit=(3, 7)),
                ],
                p=0.3,
            ),
            A.Lambda(image=_synthetic_glare, p=0.2),
            A.RandomBrightnessContrast(
                brightness_limit=0.2,
                contrast_limit=0.3,
                p=0.5,
            ),
            A.Perspective(scale=(0.02, 0.06), p=0.25),
            A.ImageCompression(quality_range=(35, 90), p=0.25),
        ]
    )


def eval_augmentations() -> A.Compose:
    """Pipeline d'évaluation sans transformation aléatoire."""
    return A.Compose([])
