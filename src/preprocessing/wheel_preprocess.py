"""Prétraitement des cases de roues (images uint8 en niveaux de gris).

Remarque : ``WheelNet`` standardise déjà chaque case (moyenne et écart-type). Un étirement
linéaire du contraste n'apporterait donc rien ; on ne garde que des prétraitements qui
changent réellement la forme de l'histogramme ou la netteté de la case.
"""

from __future__ import annotations

import cv2
import numpy as np

from src.data.wheel_config import PREP_MODES

_SHARPEN_SIGMA = 1.0
_SHARPEN_AMOUNT = 0.5  # force du masque flou : sortie = (1 + a) * case - a * case_floue


def _sharpen(case: np.ndarray) -> np.ndarray:
    """Accentue la netteté par masque flou (les valeurs sont saturées dans [0, 255])."""
    blurred = cv2.GaussianBlur(case, (0, 0), sigmaX=_SHARPEN_SIGMA)
    return cv2.addWeighted(case, 1.0 + _SHARPEN_AMOUNT, blurred, -_SHARPEN_AMOUNT, 0)


def preprocess_cases(cases: np.ndarray, mode: str = "none") -> np.ndarray:
    """Applique un prétraitement à chaque case ; les dimensions de tête sont conservées.

    ``cases`` a la forme ``(..., hauteur, largeur)`` et le type ``uint8``.
    Modes : ``none``, ``sharpen`` (masque flou), ``equalize`` (égalisation d'histogramme)
    et ``clahe`` (égalisation adaptative limitée en contraste).
    """
    if mode not in PREP_MODES:
        raise ValueError(f"Prétraitement inconnu : {mode!r}. Choix : {list(PREP_MODES)}")
    if mode == "none":
        return cases
    if cases.dtype != np.uint8:
        raise ValueError(f"Cases attendues en uint8, reçu {cases.dtype}.")
    height, width = cases.shape[-2:]
    flat = np.ascontiguousarray(cases.reshape(-1, height, width))
    output = np.empty_like(flat)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(4, 4)) if mode == "clahe" else None
    for index, case in enumerate(flat):
        if mode == "sharpen":
            output[index] = _sharpen(case)
        elif mode == "equalize":
            output[index] = cv2.equalizeHist(case)
        else:
            output[index] = clahe.apply(case)  # type: ignore[union-attr]
    return output.reshape(cases.shape)
