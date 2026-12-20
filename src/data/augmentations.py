"""Pipelines d'augmentation Albumentations pour les images de compteurs.

Chaque augmentation a son interrupteur : sa probabilité d'application dans
``AugmentationConfig`` (0 la désactive). ``train_augmentations()`` sans argument garde le
comportement historique, donc les modèles existants ne changent pas. Exemples :

    train_augmentations()                                      # comportement historique
    train_augmentations(augmentation_preset("default_rotation"))   # + rotation
    train_augmentations(AugmentationConfig(blur_p=0.5, glare_p=0.0))
    train_augmentations(augmentation_preset("none"))           # aucune augmentation
"""

from __future__ import annotations

from dataclasses import dataclass, fields, replace

import albumentations as A
import cv2
import numpy as np


def _synthetic_glare(image: np.ndarray, **_: object) -> np.ndarray:
    """Ajoute un reflet elliptique doux sans altérer la forme de l'image."""
    height, width = image.shape[:2]
    overlay = np.zeros_like(image, dtype=np.uint8)
    center = (int(width * 0.65), int(height * 0.35))
    axes = (max(2, width // 6), max(2, height // 3))
    cv2.ellipse(overlay, center, axes, -25, 0, 360, (255, 255, 255), -1)
    overlay = cv2.GaussianBlur(overlay, (0, 0), sigmaX=max(1, width / 30))
    return cv2.addWeighted(image, 0.82, overlay, 0.45, 0)


@dataclass(frozen=True)
class AugmentationConfig:
    """Probabilité d'application de chaque augmentation (0 = désactivée, 1 = toujours).

    Les valeurs par défaut reproduisent l'ancien pipeline ; la rotation est désactivée par
    défaut pour ne rien changer aux entraînements existants.
    """

    blur_p: float = 0.3  # flou gaussien ou de mouvement
    glare_p: float = 0.2  # reflet lumineux synthétique
    brightness_contrast_p: float = 0.5  # luminosité et contraste
    perspective_p: float = 0.25  # déformation de perspective
    compression_p: float = 0.25  # compression JPEG
    rotation_p: float = 0.0  # petite rotation
    rotation_limit: float = 5.0  # angle maximal en degrés (tiré dans [-limite, +limite])

    def __post_init__(self) -> None:
        """Vérifie que les probabilités sont dans [0, 1] et que l'angle est positif."""
        for field in fields(self):
            value = getattr(self, field.name)
            if field.name == "rotation_limit":
                if value < 0:
                    raise ValueError(f"rotation_limit doit être positif, reçu {value}.")
            elif not 0.0 <= value <= 1.0:
                raise ValueError(f"{field.name} doit être dans [0, 1], reçu {value}.")


def _only(**active: float) -> AugmentationConfig:
    """Configuration où seules les augmentations citées sont actives."""
    off = {
        "blur_p": 0.0,
        "glare_p": 0.0,
        "brightness_contrast_p": 0.0,
        "perspective_p": 0.0,
        "compression_p": 0.0,
        "rotation_p": 0.0,
    }
    return replace(AugmentationConfig(), **{**off, **active})


DEFAULT = AugmentationConfig()

AUGMENTATION_PRESETS: dict[str, AugmentationConfig] = {
    "none": _only(),
    "default": DEFAULT,
    "default_rotation": replace(DEFAULT, rotation_p=0.3),
    "blur": _only(blur_p=DEFAULT.blur_p),
    "glare": _only(glare_p=DEFAULT.glare_p),
    "brightness": _only(brightness_contrast_p=DEFAULT.brightness_contrast_p),
    "perspective": _only(perspective_p=DEFAULT.perspective_p),
    "compression": _only(compression_p=DEFAULT.compression_p),
    "rotation": _only(rotation_p=0.3),
}


def augmentation_preset(name: str) -> AugmentationConfig:
    """Retourne un preset d'augmentation par son nom (utile pour les ablations)."""
    if name not in AUGMENTATION_PRESETS:
        raise ValueError(f"Preset inconnu : {name!r}. Choix : {sorted(AUGMENTATION_PRESETS)}")
    return AUGMENTATION_PRESETS[name]


def train_augmentations(
    config: AugmentationConfig | None = None, seed: int | None = None
) -> A.Compose:
    """Construit les augmentations aléatoires de l'entraînement.

    Sans argument, le pipeline est celui d'origine. ``seed`` rend les tirages reproductibles.
    """
    config = DEFAULT if config is None else config
    transforms: list[A.BasicTransform | A.BaseCompose] = []
    if config.blur_p > 0:
        transforms.append(
            A.OneOf(
                [
                    A.GaussianBlur(blur_limit=(3, 7)),
                    A.MotionBlur(blur_limit=(3, 7)),
                ],
                p=config.blur_p,
            )
        )
    if config.glare_p > 0:
        transforms.append(A.Lambda(image=_synthetic_glare, p=config.glare_p))
    if config.brightness_contrast_p > 0:
        transforms.append(
            A.RandomBrightnessContrast(
                brightness_limit=0.2,
                contrast_limit=0.3,
                p=config.brightness_contrast_p,
            )
        )
    if config.rotation_p > 0 and config.rotation_limit > 0:
        transforms.append(
            A.Rotate(
                limit=config.rotation_limit,
                border_mode=cv2.BORDER_REPLICATE,
                p=config.rotation_p,
            )
        )
    if config.perspective_p > 0:
        transforms.append(A.Perspective(scale=(0.02, 0.06), p=config.perspective_p))
    if config.compression_p > 0:
        transforms.append(A.ImageCompression(quality_range=(35, 90), p=config.compression_p))
    return A.Compose(transforms, **({} if seed is None else {"seed": seed}))


def eval_augmentations() -> A.Compose:
    """Pipeline d'évaluation sans transformation aléatoire."""
    return A.Compose([])
