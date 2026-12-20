"""Tests des augmentations par lot du CNN par roue (nécessitent torch)."""

from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")

from src.data.wheel_aug import build_augment  # noqa: E402
from src.data.wheel_config import AUG_PRESETS, AugConfig  # noqa: E402


def _batch(count: int = 16) -> torch.Tensor:
    generator = torch.Generator().manual_seed(0)
    return torch.rand(count, 1, 60, 40, generator=generator)


def test_none_est_l_identite() -> None:
    x = _batch()
    assert torch.equal(build_augment(AUG_PRESETS["none"])(x), x)


@pytest.mark.parametrize("name", sorted(AUG_PRESETS))
def test_forme_et_plage_conservees(name: str) -> None:
    x = _batch()
    y = build_augment(AUG_PRESETS[name])(x)
    assert y.shape == x.shape
    assert float(y.min()) >= 0.0
    assert float(y.max()) <= 1.0


def test_reproductible_avec_la_meme_graine() -> None:
    augment = build_augment(AUG_PRESETS["full"])
    x = _batch()
    torch.manual_seed(7)
    first = augment(x)
    torch.manual_seed(7)
    second = augment(x)
    assert torch.equal(first, second)


def test_flou_reduit_les_variations_locales() -> None:
    x = _batch()
    y = build_augment(AugConfig(blur_p=1.0, blur_sigma=1.5))(x)
    variation_before = (x[..., 1:] - x[..., :-1]).abs().mean()
    variation_after = (y[..., 1:] - y[..., :-1]).abs().mean()
    assert variation_after < variation_before


def test_flou_avec_probabilite_nulle_est_inactif() -> None:
    x = _batch()
    assert torch.equal(build_augment(AugConfig(blur_p=0.0))(x), x)


def test_bruit_a_l_ecart_type_demande() -> None:
    x = torch.full((64, 1, 60, 40), 0.5)
    y = build_augment(AugConfig(noise_std=0.05))(x)
    assert 0.03 < float((y - x).std()) < 0.07


def test_reflet_eclaircit_l_image() -> None:
    x = torch.full((16, 1, 60, 40), 0.2)
    y = build_augment(AugConfig(glare_p=1.0, glare_strength=0.5))(x)
    assert float(y.mean()) > float(x.mean())


def test_transformation_geometrique_modifie_l_image() -> None:
    x = _batch()
    y = build_augment(AUG_PRESETS["shift_scale"])(x)
    assert not torch.equal(x, y)
