"""Métriques de lecture d'index à cinq chiffres."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np


def _validate_pairs(predictions: Sequence[str], targets: Sequence[str]) -> None:
    if len(predictions) != len(targets):
        raise ValueError("Prédictions et cibles doivent avoir la même longueur.")
    if any(len(value) != 5 or not value.isdigit() for value in [*predictions, *targets]):
        raise ValueError("Chaque prédiction et cible doit être une chaîne de cinq chiffres.")


def exact_match(predictions: Sequence[str], targets: Sequence[str]) -> float:
    """Proportion d'index entièrement corrects."""
    _validate_pairs(predictions, targets)
    return float(
        np.mean(
            [prediction == target for prediction, target in zip(predictions, targets, strict=True)]
        )
    )


def digit_accuracy(predictions: Sequence[str], targets: Sequence[str]) -> float:
    """Accuracy calculée sur l'ensemble des chiffres."""
    _validate_pairs(predictions, targets)
    if not targets:
        return 0.0
    correct = sum(
        prediction[index] == target[index]
        for prediction, target in zip(predictions, targets, strict=True)
        for index in range(5)
    )
    return correct / (5 * len(targets))


def position_accuracy(predictions: Sequence[str], targets: Sequence[str]) -> list[float]:
    """Accuracy séparée pour chacune des cinq positions."""
    _validate_pairs(predictions, targets)
    if not targets:
        return [0.0] * 5
    return [
        float(
            np.mean(
                [
                    prediction[index] == target[index]
                    for prediction, target in zip(predictions, targets, strict=True)
                ]
            )
        )
        for index in range(5)
    ]


def character_error_rate(predictions: Sequence[str], targets: Sequence[str]) -> float:
    """Distance d'édition totale normalisée par le nombre de caractères attendus."""
    _validate_pairs(predictions, targets)
    if not targets:
        return 0.0
    total_errors = 0
    for prediction, target in zip(predictions, targets, strict=True):
        previous = list(range(len(target) + 1))
        for row, left in enumerate(prediction, 1):
            current = [row]
            for column, right in enumerate(target, 1):
                current.append(
                    min(current[-1] + 1, previous[column] + 1, previous[column - 1] + (left != right))
                )
            previous = current
        total_errors += previous[-1]
    return total_errors / (5 * len(targets))


def last_digit_within_one(predictions: Sequence[str], targets: Sequence[str]) -> float:
    """Proportion dont le chiffre des unités diffère d'au plus une unité."""
    _validate_pairs(predictions, targets)
    if not targets:
        return 0.0
    return float(
        np.mean(
            [
                abs(int(prediction[-1]) - int(target[-1])) <= 1
                for prediction, target in zip(predictions, targets, strict=True)
            ]
        )
    )


def coverage_precision_curve(
    predictions: Sequence[str],
    targets: Sequence[str],
    confidences: Sequence[float],
    thresholds: Sequence[float] | None = None,
) -> list[dict[str, float]]:
    """Calcule couverture et précision exacte pour plusieurs seuils de rejet."""
    _validate_pairs(predictions, targets)
    if len(confidences) != len(targets):
        raise ValueError("Une confiance est requise par exemple.")
    cutoffs = thresholds if thresholds is not None else np.linspace(0.0, 1.0, 11)
    result: list[dict[str, float]] = []
    for cutoff in cutoffs:
        accepted = [i for i, confidence in enumerate(confidences) if confidence >= cutoff]
        precision = (
            float(np.mean([predictions[i] == targets[i] for i in accepted])) if accepted else 0.0
        )
        result.append({"threshold": float(cutoff), "coverage": len(accepted) / max(1, len(targets)), "precision": precision})
    return result
