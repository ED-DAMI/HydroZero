"""Métriques d'évaluation de HydroZero (T05).

Toutes les fonctions travaillent sur des chaînes de caractères : l'index est
TOUJOURS une chaîne de 5 chiffres ("00427"). Aucune conversion numérique ni
`zfill` n'est appliquée aux prédictions avant le contrôle de format.

Conventions (README §10) :
- une prédiction invalide (mauvais format) ou absente (None) compte comme une
  erreur pour toutes les métriques ;
- les références doivent être valides : une référence invalide est un bug de
  données et lève une ValueError.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import TYPE_CHECKING, Sequence

if TYPE_CHECKING:  # pandas n'est requis que pour em_by_tag
    import pandas as pd

N_DIGITS = 5
_FORMAT = re.compile(r"[0-9]{5}")

Pred = str | None  # sortie brute du modèle ; None = aucune sortie


# --------------------------------------------------------------------------- #
# Validation
# --------------------------------------------------------------------------- #
def is_valid_format(pred: Pred) -> bool:
    """Vrai si `pred` est exactement 5 chiffres (zéros initiaux inclus)."""
    return pred is not None and _FORMAT.fullmatch(pred) is not None


def _check_inputs(refs: Sequence[str], preds: Sequence[Pred]) -> None:
    if len(refs) != len(preds):
        raise ValueError(
            f"refs et preds de longueurs différentes : {len(refs)} != {len(preds)}"
        )
    if len(refs) == 0:
        raise ValueError("Liste vide : impossible de calculer une métrique.")
    for i, ref in enumerate(refs):
        if not is_valid_format(ref):
            raise ValueError(f"Référence invalide à l'indice {i} : {ref!r}")


# --------------------------------------------------------------------------- #
# Exact match
# --------------------------------------------------------------------------- #
def exact_match_flags(refs: Sequence[str], preds: Sequence[Pred]) -> list[bool]:
    """Vecteur booléen par image (sert au bootstrap, à McNemar et aux tags)."""
    _check_inputs(refs, preds)
    # ref est valide, donc pred == ref implique que pred est valide aussi.
    return [pred is not None and pred == ref for ref, pred in zip(refs, preds)]


def exact_match(refs: Sequence[str], preds: Sequence[Pred]) -> float:
    """EM : index strictement identique / N. Invalide ou absent = erreur."""
    flags = exact_match_flags(refs, preds)
    return sum(flags) / len(flags)


# --------------------------------------------------------------------------- #
# Accuracy par position
# --------------------------------------------------------------------------- #
def per_position_accuracy(
    refs: Sequence[str], preds: Sequence[Pred]
) -> tuple[float, ...]:
    """Accuracy de chacune des 5 positions (gauche -> droite).

    Une sortie invalide ou absente est fausse à CHAQUE position.
    """
    _check_inputs(refs, preds)
    correct = [0] * N_DIGITS
    for ref, pred in zip(refs, preds):
        if not is_valid_format(pred):
            continue
        for pos in range(N_DIGITS):
            if pred[pos] == ref[pos]:
                correct[pos] += 1
    n = len(refs)
    return tuple(c / n for c in correct)


def mean_position_accuracy(refs: Sequence[str], preds: Sequence[Pred]) -> float:
    """Moyenne des 5 accuracies par position."""
    accs = per_position_accuracy(refs, preds)
    return sum(accs) / len(accs)


# --------------------------------------------------------------------------- #
# CER
# --------------------------------------------------------------------------- #
def levenshtein(a: str, b: str) -> int:
    """Distance de Levenshtein (insertion, suppression, substitution = 1)."""
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        current = [i]
        for j, cb in enumerate(b, start=1):
            current.append(
                min(
                    previous[j] + 1,  # suppression
                    current[j - 1] + 1,  # insertion
                    previous[j - 1] + (ca != cb),  # substitution
                )
            )
        previous = current
    return previous[-1]


def cer(refs: Sequence[str], preds: Sequence[Pred]) -> float:
    """CER = somme des distances de Levenshtein / somme des longueurs de réf.

    Sortie absente (None) = chaîne vide. Peut dépasser 1 (100 %).
    """
    _check_inputs(refs, preds)
    total_dist = sum(
        levenshtein(ref, "" if pred is None else pred)
        for ref, pred in zip(refs, preds)
    )
    total_len = sum(len(ref) for ref in refs)
    return total_dist / total_len


# --------------------------------------------------------------------------- #
# Format invalide et écart ±1
# --------------------------------------------------------------------------- #
def invalid_format_rate(preds: Sequence[Pred]) -> float:
    """Part des sorties hors `[0-9]{5}` (None inclus) sur N."""
    if len(preds) == 0:
        raise ValueError("Liste vide : impossible de calculer une métrique.")
    return sum(not is_valid_format(p) for p in preds) / len(preds)


def off_by_one_rate(refs: Sequence[str], preds: Sequence[Pred]) -> float:
    """Indicateur secondaire : part des images (sur N) dont la prédiction, de
    format valide, diffère de la référence d'exactement 1 unité.

    Ces lectures restent FAUSSES en EM. `int()` n'est appelé qu'après le
    contrôle de format ; l'index original n'est jamais modifié.
    """
    _check_inputs(refs, preds)
    count = 0
    for ref, pred in zip(refs, preds):
        if is_valid_format(pred) and abs(int(ref) - int(pred)) == 1:
            count += 1
    return count / len(refs)


# --------------------------------------------------------------------------- #
# EM par tag de difficulté
# --------------------------------------------------------------------------- #
def em_by_tag(
    refs: Sequence[str],
    preds: Sequence[Pred],
    tags: "pd.DataFrame",
    tag_cols: Sequence[str],
) -> dict[str, dict[str, float | int | None]]:
    """EM et effectif pour chaque tag (groupe = images où le tag vaut 1).

    - `tags` doit être aligné ligne à ligne avec `refs` / `preds`.
    - Valeur vide / NaN = INCONNUE : l'image est exclue du groupe (≠ 0).
    - Les tags se chevauchent : ne jamais additionner les effectifs `n`.
    - `em` vaut None si le groupe est vide.
    """
    import pandas as pd  # import local : dépendance optionnelle du module

    flags = exact_match_flags(refs, preds)
    if len(tags) != len(flags):
        raise ValueError(
            f"tags ({len(tags)} lignes) non aligné avec refs ({len(flags)})"
        )

    result: dict[str, dict[str, float | int | None]] = {}
    for col in tag_cols:
        group: list[bool] = []
        for value, ok in zip(tags[col].tolist(), flags):
            if value is None or (not isinstance(value, str) and pd.isna(value)):
                continue
            text = str(value).strip()
            if text in ("1", "1.0", "True", "true"):
                group.append(ok)
        n = len(group)
        result[col] = {"em": (sum(group) / n) if n else None, "n": n}
    return result


# --------------------------------------------------------------------------- #
# Rapport global
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class MetricsReport:
    n: int
    em: float
    acc_per_position: tuple[float, ...]
    acc_mean: float
    cer: float
    invalid_rate: float
    off_by_one: float

    def to_dict(self) -> dict:
        d = asdict(self)
        d["acc_per_position"] = list(self.acc_per_position)
        return d


def compute_metrics(refs: Sequence[str], preds: Sequence[Pred]) -> MetricsReport:
    """Calcule toutes les métriques principales en une passe de validation."""
    _check_inputs(refs, preds)
    accs = per_position_accuracy(refs, preds)
    return MetricsReport(
        n=len(refs),
        em=exact_match(refs, preds),
        acc_per_position=accs,
        acc_mean=sum(accs) / len(accs),
        cer=cer(refs, preds),
        invalid_rate=invalid_format_rate(preds),
        off_by_one=off_by_one_rate(refs, preds),
    )