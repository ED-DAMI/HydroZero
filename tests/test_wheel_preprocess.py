"""Tests du prétraitement des cases de roues."""

from __future__ import annotations

import cv2
import numpy as np
import pytest

from src.data.wheel_config import PREP_MODES
from src.preprocessing.wheel_preprocess import preprocess_cases

ACTIVE_MODES = [mode for mode in PREP_MODES if mode != "none"]


def _low_contrast_cases() -> np.ndarray:
    rng = np.random.default_rng(0)
    return rng.integers(100, 140, size=(3, 5, 60, 40), dtype=np.uint8)


def test_none_retourne_les_cases_telles_quelles() -> None:
    cases = _low_contrast_cases()
    assert preprocess_cases(cases, "none") is cases


@pytest.mark.parametrize("mode", ACTIVE_MODES)
def test_forme_et_type_conserves(mode: str) -> None:
    cases = _low_contrast_cases()
    original = cases.copy()
    result = preprocess_cases(cases, mode)
    assert result.shape == cases.shape
    assert result.dtype == np.uint8
    np.testing.assert_array_equal(cases, original)  # l'entrée n'est pas modifiée


@pytest.mark.parametrize("mode", ACTIVE_MODES)
def test_resultat_deterministe(mode: str) -> None:
    cases = _low_contrast_cases()
    np.testing.assert_array_equal(preprocess_cases(cases, mode), preprocess_cases(cases, mode))


def test_sharpen_augmente_la_nettete() -> None:
    rng = np.random.default_rng(1)
    noise = rng.integers(0, 255, size=(4, 60, 40), dtype=np.uint8)
    soft = np.stack([cv2.GaussianBlur(image, (0, 0), 2.0) for image in noise])
    sharp = preprocess_cases(soft, "sharpen")
    before = np.mean([cv2.Laplacian(image, cv2.CV_64F).var() for image in soft])
    after = np.mean([cv2.Laplacian(image, cv2.CV_64F).var() for image in sharp])
    assert after > before


def test_sharpen_laisse_une_case_uniforme_inchangee() -> None:
    cases = np.full((2, 5, 60, 40), 128, dtype=np.uint8)
    np.testing.assert_array_equal(preprocess_cases(cases, "sharpen"), cases)


def test_equalize_elargit_la_dynamique() -> None:
    cases = _low_contrast_cases()
    result = preprocess_cases(cases, "equalize")
    assert int(result.max()) - int(result.min()) > 4 * (int(cases.max()) - int(cases.min()))


def test_mode_inconnu_et_type_invalide() -> None:
    with pytest.raises(ValueError, match="Prétraitement inconnu"):
        preprocess_cases(_low_contrast_cases(), "inconnu")
    with pytest.raises(ValueError, match="uint8"):
        preprocess_cases(_low_contrast_cases().astype(np.float32), "clahe")
