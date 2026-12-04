"""Agrégation de confiance et rejet des prédictions incertaines."""

from __future__ import annotations

from collections.abc import Sequence


MANUAL_REVIEW_MESSAGE = "À vérifier manuellement"


def global_confidence(digit_confidences: Sequence[float]) -> float:
    """Agrège les cinq scores par leur moyenne géométrique."""
    if not digit_confidences:
        raise ValueError("Au moins une confiance est requise.")
    if any(not 0.0 <= score <= 1.0 for score in digit_confidences):
        raise ValueError("Chaque confiance doit être comprise entre 0 et 1.")
    product = 1.0
    for score in digit_confidences:
        product *= score
    return product ** (1.0 / len(digit_confidences))


def review_message(confidence: float, threshold: float = 0.6) -> str | None:
    """Retourne un avertissement sous le seuil de confiance."""
    if not 0.0 <= threshold <= 1.0 or not 0.0 <= confidence <= 1.0:
        raise ValueError("Le seuil et la confiance doivent être compris entre 0 et 1.")
    return MANUAL_REVIEW_MESSAGE if confidence < threshold else None
