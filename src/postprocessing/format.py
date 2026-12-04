"""Validation et normalisation du format d'index."""

from __future__ import annotations

import re

INDEX_PATTERN = re.compile(r"^\d{5}$")


def format_reading(value: str) -> str:
    """Complète les zéros initiaux puis valide une chaîne numérique."""
    if not isinstance(value, str):
        raise TypeError("L'index doit être une chaîne de caractères, jamais un entier.")
    text = value.strip()
    if not text.isdigit() or len(text) > 5:
        raise ValueError(f"Index invalide : {value!r}. Cinq chiffres au maximum sont attendus.")
    padded = text.zfill(5)
    if not INDEX_PATTERN.fullmatch(padded):
        raise ValueError(f"Index invalide après normalisation : {value!r}")
    return padded


def is_valid_reading(value: str) -> bool:
    """Indique si la chaîne est exactement composée de cinq chiffres."""
    return bool(INDEX_PATTERN.fullmatch(value))
