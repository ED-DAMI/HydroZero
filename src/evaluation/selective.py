"""Métriques de fiabilité / lecture sélective de HydroZero (T05, P1).

Statuts : "proposed", "review_required", "invalid".
Une lecture est "acceptée" quand son statut est "proposed". L'exactitude se
juge toujours sur l'index COMPLET (exact match), jamais sur un chiffre isolé.

Fonctions :
- coverage, selective_risk, em_among_proposed, accepted_errors_over_n,
  deep_review_rate : métriques à seuil fixé (statuts déjà décidés) ;
- risk_coverage_curve, select_threshold : courbe risque-couverture et choix
  de τ SUR VALIDATION pour un risque sélectif cible ;
- expected_calibration_error, brier_score : calibration au niveau de l'index.
"""

from __future__ import annotations

from typing import Sequence

import numpy as np

from src.evaluation.metrics import Pred, exact_match_flags

PROPOSED = "proposed"
VALID_STATUSES = frozenset({PROPOSED, "review_required", "invalid"})


# Validation
def _check_statuses(n: int, statuses: Sequence[str]) -> None:
    if len(statuses) != n:
        raise ValueError(f"statuses et refs de longueurs différentes : {len(statuses)} != {n}")
    unknown = set(statuses) - VALID_STATUSES
    if unknown:
        raise ValueError(f"Statuts inconnus : {sorted(unknown)}")


def _check_scores(n: int, scores: Sequence[float]) -> np.ndarray:
    if len(scores) != n:
        raise ValueError(f"scores et refs de longueurs différentes : {len(scores)} != {n}")
    arr = np.asarray(
        [np.nan if s is None else s for s in scores], dtype=float
    )
    if np.isnan(arr).any():
        raise ValueError("Scores absents ou NaN : fournir un score pour chaque image.")
    return arr


# Métriques à statuts fixés
def coverage(statuses: Sequence[str]) -> float:
    """Couverture = lectures `proposed` / N."""
    if len(statuses) == 0:
        raise ValueError("Liste vide : impossible de calculer la couverture.")
    _check_statuses(len(statuses), statuses)
    return sum(s == PROPOSED for s in statuses) / len(statuses)


def deep_review_rate(statuses: Sequence[str]) -> float:
    """Taux de vérification approfondie = 1 - couverture (invalides inclus)."""
    return 1.0 - coverage(statuses)


def _proposed_flags(
    refs: Sequence[str], preds: Sequence[Pred], statuses: Sequence[str]
) -> list[bool]:
    """Exactitude (EM) des seules lectures `proposed`."""
    flags = exact_match_flags(refs, preds)
    _check_statuses(len(flags), statuses)
    return [ok for ok, s in zip(flags, statuses) if s == PROPOSED]


def em_among_proposed(
    refs: Sequence[str], preds: Sequence[Pred], statuses: Sequence[str]
) -> float | None:
    """EM restreint aux `proposed`. None si couverture nulle."""
    kept = _proposed_flags(refs, preds, statuses)
    return sum(kept) / len(kept) if kept else None


def selective_risk(
    refs: Sequence[str], preds: Sequence[Pred], statuses: Sequence[str]
) -> float | None:
    """Risque sélectif = incorrectes parmi les `proposed` / nombre de `proposed`.

    Indéfini (None) si couverture nulle. Un `proposed` de format invalide
    compte comme incorrect.
    """
    kept = _proposed_flags(refs, preds, statuses)
    return (len(kept) - sum(kept)) / len(kept) if kept else None


def accepted_errors_over_n(
    refs: Sequence[str], preds: Sequence[Pred], statuses: Sequence[str]
) -> float:
    """Erreurs silencieuses : `proposed` incorrectes / N (N = toutes les images)."""
    flags = exact_match_flags(refs, preds)
    _check_statuses(len(flags), statuses)
    wrong = sum((not ok) and s == PROPOSED for ok, s in zip(flags, statuses))
    return wrong / len(flags)


# Courbe risque-couverture et choix du seuil
def _curve(
    refs: Sequence[str], preds: Sequence[Pred], scores: Sequence[float]
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(seuils, couverture, risque) : un point par valeur de score distincte.

    Accepter une lecture <=> score >= seuil. Les ex aequo sont regroupés : on ne
    coupe jamais au milieu d'un groupe de scores identiques (sinon le résultat
    dépendrait de l'ordre arbitraire des images).
    """
    flags = np.asarray(exact_match_flags(refs, preds), dtype=bool)
    s = _check_scores(len(flags), scores)

    order = np.argsort(-s, kind="stable")
    s_sorted = s[order]
    errors = np.cumsum(~flags[order])
    k = np.arange(1, len(flags) + 1)

    last_of_group = np.r_[s_sorted[1:] != s_sorted[:-1], True]
    return s_sorted[last_of_group], k[last_of_group] / len(flags), errors[last_of_group] / k[last_of_group]


def risk_coverage_curve(
    refs: Sequence[str], preds: Sequence[Pred], scores: Sequence[float]
) -> tuple[np.ndarray, np.ndarray]:
    """Courbe risque-couverture : (couverture, risque), couverture croissante."""
    _, cov, risk = _curve(refs, preds, scores)
    return cov, risk


def select_threshold(
    refs: Sequence[str],
    preds: Sequence[Pred],
    scores: Sequence[float],
    target_risk: float,
) -> dict | None:
    """Seuil τ de couverture MAXIMALE dont le risque sélectif est <= target_risk.

    À calculer sur la VALIDATION, jamais sur le test. Politique appliquée
    ensuite : `proposed` si format valide et score >= τ.
    Retourne {"tau", "coverage", "risk"} ou None si aucun seuil n'atteint la cible.
    """
    if not 0 <= target_risk <= 1:
        raise ValueError(f"target_risk doit être dans [0, 1] : {target_risk}")
    thresholds, cov, risk = _curve(refs, preds, scores)
    ok = np.flatnonzero(risk <= target_risk)
    if ok.size == 0:
        return None
    i = ok[-1]  # couverture croissante : le dernier point valide est le plus couvrant
    return {"tau": float(thresholds[i]), "coverage": float(cov[i]), "risk": float(risk[i])}


# Calibration au niveau de l'index
def _check_confidences(
    refs: Sequence[str], preds: Sequence[Pred], confidences: Sequence[float]
) -> tuple[np.ndarray, np.ndarray]:
    flags = np.asarray(exact_match_flags(refs, preds), dtype=float)
    conf = _check_scores(len(flags), confidences)
    if ((conf < 0) | (conf > 1)).any():
        raise ValueError("Les confiances doivent être dans [0, 1].")
    return flags, conf


def brier_score(
    refs: Sequence[str], preds: Sequence[Pred], confidences: Sequence[float]
) -> float:
    """Brier au niveau de l'index : moyenne de (confiance - exact)^2."""
    flags, conf = _check_confidences(refs, preds, confidences)
    return float(np.mean((conf - flags) ** 2))


def expected_calibration_error(
    refs: Sequence[str],
    preds: Sequence[Pred],
    confidences: Sequence[float],
    n_bins: int = 10,
) -> float:
    """ECE : somme sur les classes de |exactitude - confiance moyenne| * poids.

    Classes de largeur égale sur [0, 1] ; la confiance 1.0 va dans la dernière.
    """
    if n_bins < 1:
        raise ValueError("n_bins doit être >= 1.")
    flags, conf = _check_confidences(refs, preds, confidences)
    bins = np.minimum((conf * n_bins).astype(int), n_bins - 1)
    ece = 0.0
    for b in range(n_bins):
        mask = bins == b
        if mask.any():
            ece += abs(flags[mask].mean() - conf[mask].mean()) * mask.sum() / len(flags)
    return float(ece)


# Rapport groupé
def reliability_report(
    refs: Sequence[str],
    preds: Sequence[Pred],
    statuses: Sequence[str],
    confidences: Sequence[float] | None = None,
) -> dict:
    """Toutes les métriques de fiabilité ensemble (à ne jamais séparer)."""
    flags = exact_match_flags(refs, preds)
    report = {
        "n": len(flags),
        "em_global": sum(flags) / len(flags),
        "coverage": coverage(statuses),
        "em_among_proposed": em_among_proposed(refs, preds, statuses),
        "selective_risk": selective_risk(refs, preds, statuses),
        "accepted_errors_over_n": accepted_errors_over_n(refs, preds, statuses),
        "deep_review_rate": deep_review_rate(statuses),
    }
    if confidences is not None:
        report["ece"] = expected_calibration_error(refs, preds, confidences)
        report["brier"] = brier_score(refs, preds, confidences)
    return report