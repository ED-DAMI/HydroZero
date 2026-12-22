"""Lance et résume les ablations du CNN par roue (prétraitement et augmentations).

Chaque expérience entraîne ``train_wheel`` avec un preset d'augmentation et un mode de
prétraitement, pour une ou plusieurs graines. Les runs déjà terminés sont ignorés : on peut
donc relancer la commande après une déconnexion de Colab.

    uv run python -m src.training.wheel_ablation --seeds 42 43
    uv run python -m src.training.wheel_ablation --only blur__none glare__none
    uv run python -m src.training.wheel_ablation --summarize-only

Les options inconnues sont transmises à ``train_wheel`` (par exemple ``--device cuda``).
Les métriques sont celles de la validation : le test officiel n'est jamais touché ici.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

from src.data.wheel_config import EXPERIMENTS


def experiment_name(aug: str, prep: str) -> str:
    """Nom d'une expérience, par exemple ``blur__none``."""
    return f"{aug}__{prep}"


def run_name(aug: str, prep: str, seed: int) -> str:
    """Nom d'un run (expérience + graine), utilisé pour les fichiers de sortie."""
    return f"{experiment_name(aug, prep)}__s{seed}"


def pending_runs(
    out_dir: Path, seeds: list[int], only: list[str] | None = None
) -> list[tuple[str, str, int]]:
    """Runs à lancer : ceux dont le fichier JSON de résultats n'existe pas encore."""
    runs = []
    for aug, prep in EXPERIMENTS:
        if only and experiment_name(aug, prep) not in only:
            continue
        for seed in seeds:
            if not (out_dir / f"{run_name(aug, prep, seed)}.json").exists():
                runs.append((aug, prep, seed))
    return runs


def build_command(
    aug: str, prep: str, seed: int, out_dir: Path, extra: list[str] | None = None
) -> list[str]:
    """Commande qui entraîne un run avec ``train_wheel``."""
    checkpoint = out_dir / f"{run_name(aug, prep, seed)}.pt"
    return [
        sys.executable,
        "-m",
        "src.training.train_wheel",
        "--preset",
        aug,
        "--prep",
        prep,
        "--seed",
        str(seed),
        "--out",
        str(checkpoint),
        *(extra or []),
    ]


def summarize(out_dir: Path, results_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Agrège les JSON de ``out_dir`` en deux CSV : un par run, un par expérience."""
    rows = []
    for path in sorted(out_dir.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if "history" not in data or not data["history"]:
            continue  # fichier *_test.json ou run incomplet
        args = data.get("args", {})
        best = max(data["history"], key=lambda item: item["exact_match"])
        row = {
            "aug": args.get("preset", "current"),
            "prep": args.get("prep", "none"),
            "seed": args.get("seed"),
            "best_round": best.get("round"),
            "val_exact": round(float(best["exact_match"]), 4),
            "rotated_chosen": round(float(best.get("rotated_chosen", float("nan"))), 4),
            "minutes": round(float(data.get("seconds", 0.0)) / 60, 1),
        }
        for position, value in enumerate(best.get("per_position", []), start=1):
            row[f"pos_{position}"] = round(float(value), 4)
        rows.append(row)
    runs = pd.DataFrame(rows)
    if runs.empty:
        return runs, pd.DataFrame()
    metrics = [column for column in runs.columns if column.startswith("pos_")]
    grouped = runs.groupby(["aug", "prep"])
    summary = grouped["val_exact"].agg(["count", "mean", "std"]).rename(
        columns={"count": "n_seeds", "mean": "val_exact_mean", "std": "val_exact_std"}
    )
    for column in metrics:
        summary[f"{column}_mean"] = grouped[column].mean()
    summary = summary.round(4).sort_values("val_exact_mean", ascending=False).reset_index()
    results_dir.mkdir(parents=True, exist_ok=True)
    runs.to_csv(results_dir / "ablation_runs.csv", index=False)
    summary.to_csv(results_dir / "ablation_summary.csv", index=False)
    return runs, summary


def main() -> None:
    """Interface en ligne de commande."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, nargs="+", default=[42])
    parser.add_argument("--out-dir", default="experiments/ablation")
    parser.add_argument("--results-dir", default="results")
    parser.add_argument("--only", nargs="*", help="noms d'expériences, par ex. blur__none")
    parser.add_argument("--summarize-only", action="store_true")
    parser.add_argument("--dry-run", action="store_true", help="affiche les commandes sans lancer")
    args, extra = parser.parse_known_args()
    out_dir, results_dir = Path(args.out_dir), Path(args.results_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if not args.summarize_only:
        runs = pending_runs(out_dir, args.seeds, args.only)
        print(f"{len(runs)} run(s) à lancer.")
        for index, (aug, prep, seed) in enumerate(runs, start=1):
            command = build_command(aug, prep, seed, out_dir, extra)
            print(f"[{index}/{len(runs)}] {run_name(aug, prep, seed)}")
            if args.dry_run:
                print("   ", " ".join(command))
            else:
                subprocess.run(command, check=True)

    if not args.dry_run:
        _, summary = summarize(out_dir, results_dir)
        if summary.empty:
            print("Aucun résultat à résumer.")
        else:
            print(summary.to_string(index=False))
            print(f"CSV écrits dans {results_dir}/")


if __name__ == "__main__":
    main()
