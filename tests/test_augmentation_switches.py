"""Tests des interrupteurs d'augmentation et de la rotation (pipeline commun à l'équipe)."""

from __future__ import annotations

import albumentations as A
import cv2
import numpy as np
import pytest

from src.data.augmentations import (
    AUGMENTATION_PRESETS,
    AugmentationConfig,
    _synthetic_glare,
    augmentation_preset,
    eval_augmentations,
    train_augmentations,
)


def _legacy_train_augmentations(seed: int) -> A.Compose:
    """Copie de l'ancien pipeline, pour vérifier que le comportement par défaut est inchangé."""
    return A.Compose(
        [
            A.OneOf(
                [A.GaussianBlur(blur_limit=(3, 7)), A.MotionBlur(blur_limit=(3, 7))],
                p=0.3,
            ),
            A.Lambda(image=_synthetic_glare, p=0.2),
            A.RandomBrightnessContrast(brightness_limit=0.2, contrast_limit=0.3, p=0.5),
            A.Perspective(scale=(0.02, 0.06), p=0.25),
            A.ImageCompression(quality_range=(35, 90), p=0.25),
        ],
        seed=seed,
    )


def _images(count: int = 12) -> list[np.ndarray]:
    rng = np.random.default_rng(0)
    images = []
    for _ in range(count):
        image = rng.integers(0, 255, size=(64, 224, 3), dtype=np.uint8)
        cv2.rectangle(image, (30, 10), (190, 50), (255, 255, 255), 2)
        images.append(image)
    return images


def _names(pipeline: A.Compose) -> list[str]:
    return [type(transform).__name__ for transform in pipeline.transforms]


def test_defaut_identique_a_l_ancien_pipeline() -> None:
    new, legacy = train_augmentations(seed=5), _legacy_train_augmentations(seed=5)
    assert _names(new) == _names(legacy)
    for image in _images():
        np.testing.assert_array_equal(new(image=image)["image"], legacy(image=image)["image"])


def test_none_ne_modifie_pas_les_images() -> None:
    pipeline = train_augmentations(augmentation_preset("none"))
    assert _names(pipeline) == []
    for image in _images(3):
        np.testing.assert_array_equal(pipeline(image=image)["image"], image)


@pytest.mark.parametrize(
    ("preset", "expected"),
    [
        ("blur", ["OneOf"]),
        ("glare", ["Lambda"]),
        ("brightness", ["RandomBrightnessContrast"]),
        ("perspective", ["Perspective"]),
        ("compression", ["ImageCompression"]),
        ("rotation", ["Rotate"]),
    ],
)
def test_un_preset_active_une_seule_augmentation(preset: str, expected: list[str]) -> None:
    assert _names(train_augmentations(augmentation_preset(preset))) == expected


def test_default_rotation_ajoute_la_rotation_avant_la_perspective() -> None:
    names = _names(train_augmentations(augmentation_preset("default_rotation")))
    assert names == [
        "OneOf",
        "Lambda",
        "RandomBrightnessContrast",
        "Rotate",
        "Perspective",
        "ImageCompression",
    ]


def test_la_rotation_est_desactivee_par_defaut() -> None:
    assert "Rotate" not in _names(train_augmentations())
    assert AugmentationConfig().rotation_p == 0.0


def test_rotation_modifie_l_image_sans_changer_forme_ni_type() -> None:
    config = AugmentationConfig(
        blur_p=0, glare_p=0, brightness_contrast_p=0, perspective_p=0, compression_p=0,
        rotation_p=1.0, rotation_limit=5.0,
    )  # fmt: skip
    pipeline = train_augmentations(config, seed=1)
    image = _images(1)[0]
    result = pipeline(image=image)["image"]
    assert result.shape == image.shape
    assert result.dtype == image.dtype
    assert not np.array_equal(result, image)


def test_rotation_limit_nulle_desactive_la_rotation() -> None:
    config = AugmentationConfig(rotation_p=1.0, rotation_limit=0.0)
    assert "Rotate" not in _names(train_augmentations(config))


def test_seed_rend_les_tirages_reproductibles() -> None:
    config = augmentation_preset("default_rotation")
    first, second = train_augmentations(config, seed=3), train_augmentations(config, seed=3)
    for image in _images(5):
        np.testing.assert_array_equal(first(image=image)["image"], second(image=image)["image"])


def test_configuration_invalide() -> None:
    with pytest.raises(ValueError, match="blur_p"):
        AugmentationConfig(blur_p=1.5)
    with pytest.raises(ValueError, match="rotation_limit"):
        AugmentationConfig(rotation_limit=-1.0)
    with pytest.raises(ValueError, match="Preset inconnu"):
        augmentation_preset("inconnu")


def test_tous_les_presets_sont_utilisables() -> None:
    image = _images(1)[0]
    for config in AUGMENTATION_PRESETS.values():
        assert train_augmentations(config)(image=image)["image"].shape == image.shape


def test_eval_augmentations_est_l_identite() -> None:
    image = _images(1)[0]
    np.testing.assert_array_equal(eval_augmentations()(image=image)["image"], image)
