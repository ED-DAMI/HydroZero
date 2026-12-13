"""Orchestration de l'évaluation HydroZero (T05).

Prédictions (chaînes brutes) -> métriques -> IC bootstrap -> EM par tag
-> rapport JSON dans `experiments/`.

Sur le split "test", `run_evaluation` applique le garde-fou de protocol.py :
une configuration figée n'est évaluée qu'une seule fois.
"""

from __future__ import annotations

import json
import re
import statistics
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

import pandas as pd

from src.evaluation.metrics import (
    Pred,
    compute_metrics,
    em_by_tag,
    exact_match_flags,
)
from src.evaluation.protocol import (
    DEFAULT_LEDGER,
    EvalProtocol,
    assert_test_allowed,
    compute_config_hash,
    mark_test_completed,
)
from src.evaluation.stats import bootstrap_ci

VALID_SPLITS = ("val", "test")
_NON_TAG_COLUMNS = ("image_path", "source")


# Prédictions <-> CSV (les chaînes restent des chaînes)
def save_predictions_csv(
    path: str | Path, image_paths: Sequence[str], preds: Sequence[Pred]
) -> Path:
    """Écrit image_path, pred. Une sortie absente (None) devient une cellule vide."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(
        {"image_path": list(image_paths), "pred": ["" if p is None else p for p in preds]}
    ).to_csv(path, index=False)
    return path


def load_predictions_csv(path: str | Path) -> tuple[list[str], list[Pred]]:
    """Relit les prédictions SANS inférence numérique : "00427" reste "00427".

    Une cellule vide est relue comme None (sortie absente).
    """
    df = pd.read_csv(path, dtype={"image_path": str, "pred": str}, keep_default_na=False)
    preds: list[Pred] = [p if p != "" else None for p in df["pred"].tolist()]
    return df["image_path"].tolist(), preds


# Évaluation d'un jeu de prédictions
def evaluate_predictions(
    refs: Sequence[str],
    preds: Sequence[Pred],
    protocol: EvalProtocol | None = None,
    tags: pd.DataFrame | None = None,
    tag_cols: Sequence[str] | None = None,
    model_name: str = "unknown",
    split: str = "val",
) -> dict[str, Any]:
    """Retourne un dict sérialisable en JSON (métriques, IC, EM par tag)."""
    if split not in VALID_SPLITS:
        raise ValueError(f"split doit être dans {VALID_SPLITS} : {split!r}")
    protocol = protocol or EvalProtocol()

    full = compute_metrics(refs, preds).to_dict()
    metrics: dict[str, Any] = {}
    for name in protocol.metrics:
        metrics[name] = full[name]
        if name == "acc_per_position":
            metrics["acc_mean"] = full["acc_mean"]

    flags = exact_match_flags(refs, preds)
    low, high = bootstrap_ci(
        flags, n_boot=protocol.n_bootstrap, alpha=protocol.alpha, seed=protocol.seed
    )

    report: dict[str, Any] = {
        "model_name": model_name,
        "split": split,
        "n": full["n"],
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "protocol": {
            "n_bootstrap": protocol.n_bootstrap,
            "alpha": protocol.alpha,
            "seed": protocol.seed,
        },
        "metrics": metrics,
        "em_ci": {"level": round(1 - protocol.alpha, 4), "low": low, "high": high},
    }

    if tags is not None:
        cols = list(tag_cols) if tag_cols is not None else [
            c for c in tags.columns if c not in _NON_TAG_COLUMNS
        ]
        report["by_tag"] = em_by_tag(refs, preds, tags, cols)
    return report


# Agrégation sur plusieurs seeds
def aggregate_seeds(reports: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Moyenne ± écart-type (échantillon) sur les seeds d'un même modèle.

    Les rapports doivent porter sur le même split et le même effectif.
    """
    if not reports:
        raise ValueError("Aucun rapport à agréger.")
    if len({r["split"] for r in reports}) != 1 or len({r["n"] for r in reports}) != 1:
        raise ValueError("Les rapports doivent avoir le même split et le même effectif.")

    out: dict[str, Any] = {
        "n_seeds": len(reports),
        "split": reports[0]["split"],
        "n": reports[0]["n"],
    }
    for key in ("em", "acc_mean", "cer", "invalid_rate"):
        if all(key in r["metrics"] for r in reports):
            values = [r["metrics"][key] for r in reports]
            out[key] = {
                "mean": statistics.fmean(values),
                "std": statistics.stdev(values) if len(values) > 1 else 0.0,
            }
    return out


# Sauvegarde
def _slug(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "-", text).strip("-") or "model"


def save_report(
    report: dict[str, Any],
    model_name: str,
    split: str,
    out_dir: str | Path = "experiments",
) -> Path:
    """Écrit AAAAMMJJ_modèle_split.json.

    Sur le split "test", un fichier existant n'est jamais écrasé.
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d")
    path = out_dir / f"{stamp}_{_slug(model_name)}_{split}.json"
    if split == "test" and path.exists():
        raise FileExistsError(f"Rapport test déjà présent, non écrasé : {path}")
    path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return path


# Point d'entrée complet (avec garde-fou sur le test)
def run_evaluation(
    refs: Sequence[str],
    preds: Sequence[Pred],
    model_name: str,
    split: str = "val",
    protocol: EvalProtocol | None = None,
    tags: pd.DataFrame | None = None,
    tag_cols: Sequence[str] | None = None,
    out_dir: str | Path = "experiments",
    config_path: str | Path | None = None,
    weights_path: str | Path | None = None,
    extra: dict[str, Any] | None = None,
    ledger: str | Path = DEFAULT_LEDGER,
) -> tuple[dict[str, Any], Path]:
    """Évalue, sauvegarde, et applique la règle d'or si split == "test".

    Pour "test", `config_path` est obligatoire (empreinte de la configuration
    figée). L'ordre est : autorisation -> calcul -> écriture -> verrouillage.
    Un plantage avant l'écriture ne verrouille pas la configuration.
    """
    if split not in VALID_SPLITS:
        raise ValueError(f"split doit être dans {VALID_SPLITS} : {split!r}")

    config_hash = None
    if split == "test":
        if config_path is None:
            raise ValueError("config_path est obligatoire pour évaluer le test.")
        config_hash = compute_config_hash(config_path, weights_path, extra)
        assert_test_allowed(config_hash, ledger, model_name=model_name)

    report = evaluate_predictions(
        refs, preds, protocol, tags, tag_cols, model_name=model_name, split=split
    )
    if config_hash is not None:
        report["config_hash"] = config_hash

    path = save_report(report, model_name, split, out_dir)

    if config_hash is not None:
        mark_test_completed(config_hash, ledger)
    return report, path