"""Tests de la configuration des augmentations et du prétraitement par roue."""

from __future__ import annotations

import pytest

from src.data.wheel_config import (
    AUG_EXPERIMENTS,
    AUG_PRESETS,
    CURRENT,
    EXPERIMENTS,
    PREP_MODES,
    resolve_config,
)


def test_current_reproduit_l_augmentation_historique() -> None:
    """Le preset current correspond aux amplitudes de l'ancienne fonction augment."""
    assert CURRENT.rotation_deg == 6.0
    assert CURRENT.scale == 0.10
    assert (CURRENT.shift_x, CURRENT.shift_y) == (0.10, 0.12)
    assert (CURRENT.contrast, CURRENT.brightness) == (0.3, 0.15)
    assert CURRENT.blur_p == CURRENT.noise_std == CURRENT.glare_p == 0.0


def test_none_ne_change_rien() -> None:
    config = AUG_PRESETS["none"]
    assert not config.has_affine
    assert (config.contrast, config.brightness, config.blur_p) == (0.0, 0.0, 0.0)


def test_chaque_experience_est_valide_et_unique() -> None:
    assert len(EXPERIMENTS) == len(set(EXPERIMENTS))
    for aug, prep in EXPERIMENTS:
        assert aug in AUG_PRESETS
        assert prep in PREP_MODES
    assert set(AUG_EXPERIMENTS) <= set(AUG_PRESETS)


def test_resolve_config_valide_les_noms() -> None:
    config = resolve_config("blur", "clahe")
    assert config.aug.blur_p > 0
    assert config.prep == "clahe"
    with pytest.raises(ValueError, match="Preset inconnu"):
        resolve_config("inconnu")
    with pytest.raises(ValueError, match="Prétraitement inconnu"):
        resolve_config("current", "inconnu")
