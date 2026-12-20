"""Configuration des augmentations et du prétraitement du CNN par roue.

Ce module ne dépend pas de torch : il décrit seulement *quoi* appliquer. Les presets servent
aux ablations (une variable change à la fois) et le preset ``current`` reproduit exactement
l'augmentation historique de ``train_wheel.augment``.
"""

from __future__ import annotations

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class AugConfig:
    """Paramètres d'augmentation appliqués sur un lot de roues (valeurs en [0, 1]).

    Un paramètre à 0 désactive la transformation correspondante.
    """

    rotation_deg: float = 0.0  # rotation uniforme dans [-r, +r] degrés
    scale: float = 0.0  # facteur d'échelle dans [1 - s, 1 + s]
    shift_x: float = 0.0  # décalage horizontal (fraction de la demi-largeur)
    shift_y: float = 0.0  # décalage vertical (fraction de la demi-hauteur)
    contrast: float = 0.0  # facteur de contraste dans [1 - c, 1 + c]
    brightness: float = 0.0  # décalage de luminosité dans [-b, +b]
    blur_p: float = 0.0  # probabilité de flou gaussien
    blur_sigma: float = 1.2  # écart-type maximal du flou (en pixels)
    noise_std: float = 0.0  # écart-type du bruit gaussien additif
    glare_p: float = 0.0  # probabilité d'un reflet lumineux
    glare_strength: float = 0.5  # intensité maximale du reflet

    @property
    def has_affine(self) -> bool:
        """Vrai si une déformation géométrique est demandée."""
        return any((self.rotation_deg, self.scale, self.shift_x, self.shift_y))


@dataclass(frozen=True)
class WheelConfig:
    """Augmentation d'entraînement et prétraitement des cases."""

    aug: AugConfig
    prep: str = "none"


CURRENT = AugConfig(
    rotation_deg=6.0,
    scale=0.10,
    shift_x=0.10,
    shift_y=0.12,
    contrast=0.3,
    brightness=0.15,
)

AUG_PRESETS: dict[str, AugConfig] = {
    "none": AugConfig(),
    "current": CURRENT,
    "rotation": AugConfig(rotation_deg=6.0),
    "shift_scale": AugConfig(scale=0.10, shift_x=0.10, shift_y=0.12),
    "photometric": AugConfig(contrast=0.3, brightness=0.15),
    "blur": AugConfig(blur_p=0.3, blur_sigma=1.2),
    "noise": AugConfig(noise_std=0.03),
    "glare": AugConfig(glare_p=0.2, glare_strength=0.5),
    "current_blur": replace(CURRENT, blur_p=0.3, blur_sigma=1.2),
    "current_glare": replace(CURRENT, glare_p=0.2, glare_strength=0.5),
    "full": replace(
        CURRENT, blur_p=0.3, blur_sigma=1.2, noise_std=0.03, glare_p=0.2, glare_strength=0.5
    ),
}

PREP_MODES: tuple[str, ...] = ("none", "sharpen", "equalize", "clahe")

# Expériences d'ablation : (preset d'augmentation, mode de prétraitement).
# Bloc 1 : augmentations (prétraitement « none »).
# Bloc 2 : prétraitement (augmentation « current »).
AUG_EXPERIMENTS: tuple[str, ...] = (
    "none",
    "current",
    "rotation",
    "shift_scale",
    "photometric",
    "blur",
    "noise",
    "glare",
    "current_blur",
    "current_glare",
    "full",
)
PREP_EXPERIMENTS: tuple[str, ...] = ("sharpen", "equalize", "clahe")
EXPERIMENTS: list[tuple[str, str]] = [(aug, "none") for aug in AUG_EXPERIMENTS] + [
    ("current", prep) for prep in PREP_EXPERIMENTS
]


def resolve_config(preset: str = "current", prep: str = "none") -> WheelConfig:
    """Retourne la configuration d'un preset et d'un mode de prétraitement validés."""
    if preset not in AUG_PRESETS:
        raise ValueError(f"Preset inconnu : {preset!r}. Choix : {sorted(AUG_PRESETS)}")
    if prep not in PREP_MODES:
        raise ValueError(f"Prétraitement inconnu : {prep!r}. Choix : {list(PREP_MODES)}")
    return WheelConfig(aug=AUG_PRESETS[preset], prep=prep)
