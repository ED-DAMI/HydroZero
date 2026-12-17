"""Statistiques d'évaluation de HydroZero (T05).

- bootstrap_ci : intervalle de confiance (percentile) sur l'exact match ;
- mcnemar_test : comparaison de deux systèmes sur les MÊMES images
  (décisions exact / incorrect appariées par image).

Entrées : vecteurs booléens (True = index exact) issus de
`metrics.exact_match_flags`, alignés image par image.
"""

from __future__ import annotations

import math
from typing import Sequence

import numpy as np


# --------------------------------------------------------------------------- #
# Bootstrap
# --------------------------------------------------------------------------- #
def bootstrap_ci(
    flags: Sequence[bool],
    n_boot: int = 10_000,
    alpha: float = 0.05,
    seed: int = 42,
) -> tuple[float, float]:
    """IC (1 - alpha) par bootstrap percentile sur l'exact match.

    On rééchantillonne les images avec remise. Pour des indicateurs 0/1, le
    nombre de succès d'un rééchantillon de taille n suit exactement une loi
    Binomiale(n, p_hat) : on tire donc directement cette loi, ce qui est
    équivalent au rééchantillonnage image par image mais bien plus rapide et
    sans matrice (n_boot x n) en mémoire.

    Déterministe pour une seed donnée.
    """
    n = len(flags)
    if n == 0:
        raise ValueError("Liste vide : impossible de calculer un IC.")
    if not 0 < alpha < 1:
        raise ValueError(f"alpha doit être dans ]0, 1[ : {alpha}")
    if n_boot < 1:
        raise ValueError("n_boot doit être >= 1.")

    p_hat = sum(bool(f) for f in flags) / n
    rng = np.random.default_rng(seed)
    means = rng.binomial(n, p_hat, size=n_boot) / n
    low, high = np.percentile(means, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return float(low), float(high)


# --------------------------------------------------------------------------- #
# McNemar
# --------------------------------------------------------------------------- #
def _exact_two_sided_p(b: int, c: int) -> float:
    """p-value binomiale exacte bilatérale sous H0 : P(discordance) = 1/2."""
    n = b + c
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2**n
    return min(1.0, 2 * tail)


def mcnemar_test(
    flags_a: Sequence[bool],
    flags_b: Sequence[bool],
    exact_threshold: int = 25,
    ids_a: Sequence[str] | None = None,
    ids_b: Sequence[str] | None = None,
) -> dict:
    """Test de McNemar entre les systèmes A et B.

    b = A exact et B faux ; c = A faux et B exact (paires discordantes).
    - si b + c < exact_threshold : version exacte (binomiale bilatérale) ;
    - sinon : chi2 avec correction de continuité, (|b - c| - 1)^2 / (b + c),
      1 degré de liberté.

    Les deux vecteurs doivent être appariés image par image : même longueur
    et, si `ids_a` / `ids_b` (ex. image_path) sont fournis, mêmes identifiants
    dans le même ordre.
    """
    if len(flags_a) != len(flags_b):
        raise ValueError(
            f"Vecteurs non appariés : {len(flags_a)} != {len(flags_b)}"
        )
    if len(flags_a) == 0:
        raise ValueError("Liste vide : impossible de calculer McNemar.")
    if (ids_a is None) != (ids_b is None):
        raise ValueError("Fournir ids_a ET ids_b, ou aucun des deux.")
    if ids_a is not None and list(ids_a) != list(ids_b):
        raise ValueError("Les identifiants d'images ne correspondent pas.")

    b = sum(bool(x) and not bool(y) for x, y in zip(flags_a, flags_b))
    c = sum((not bool(x)) and bool(y) for x, y in zip(flags_a, flags_b))
    n_disc = b + c

    if n_disc == 0:
        return {"b": b, "c": c, "n_discordant": 0, "p_value": 1.0, "method": "none"}

    if n_disc < exact_threshold:
        p_value = _exact_two_sided_p(b, c)
        method = "exact"
    else:
        chi2 = (abs(b - c) - 1) ** 2 / n_disc
        p_value = math.erfc(math.sqrt(chi2 / 2))  # survie du chi2 à 1 ddl
        method = "chi2"

    return {
        "b": b,
        "c": c,
        "n_discordant": n_disc,
        "p_value": float(p_value),
        "method": method,
    }