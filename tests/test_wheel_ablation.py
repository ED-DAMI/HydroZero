"""Tests du lancement et de l'agrégation des ablations par roue."""

from __future__ import annotations

import json
from pathlib import Path

from src.data.wheel_config import EXPERIMENTS
from src.training.wheel_ablation import (
    build_command,
    experiment_name,
    pending_runs,
    run_name,
    summarize,
)


def _write_run(
    folder: Path, aug: str, prep: str, seed: int, exact: float, with_args: bool = True
) -> None:
    history = [
        {"round": 0, "exact_match": exact - 0.1, "per_position": [0.5] * 5, "rotated_chosen": 0.4},
        {"round": 1, "exact_match": exact, "per_position": [0.9] * 5, "rotated_chosen": 0.45},
    ]
    args = {"preset": aug, "prep": prep, "seed": seed} if with_args else {}
    payload = {"args": args, "history": history, "seconds": 120.0}
    (folder / f"{run_name(aug, prep, seed)}.json").write_text(json.dumps(payload))


def test_pending_runs_ignore_les_runs_termines(tmp_path: Path) -> None:
    _write_run(tmp_path, "none", "none", 42, 0.8)
    runs = pending_runs(tmp_path, [42, 43])
    assert ("none", "none", 42) not in runs
    assert ("none", "none", 43) in runs
    assert len(runs) == 2 * len(EXPERIMENTS) - 1


def test_pending_runs_filtre_avec_only(tmp_path: Path) -> None:
    runs = pending_runs(tmp_path, [42], only=[experiment_name("blur", "none")])
    assert runs == [("blur", "none", 42)]


def test_build_command_transmet_les_options(tmp_path: Path) -> None:
    command = build_command("glare", "clahe", 7, tmp_path, ["--device", "cuda"])
    assert command[1:3] == ["-m", "src.training.train_wheel"]
    assert command[command.index("--preset") + 1] == "glare"
    assert command[command.index("--prep") + 1] == "clahe"
    assert command[command.index("--seed") + 1] == "7"
    assert command[-2:] == ["--device", "cuda"]


def test_summarize_garde_le_meilleur_tour_et_moyenne_les_graines(tmp_path: Path) -> None:
    _write_run(tmp_path, "blur", "none", 42, 0.80)
    _write_run(tmp_path, "blur", "none", 43, 0.90)
    _write_run(tmp_path, "none", "none", 42, 0.70)
    (tmp_path / "blur__none__s42_test.json").write_text(json.dumps({"test_exact_match": 0.5}))
    results = tmp_path / "results"
    runs, summary = summarize(tmp_path, results)
    assert len(runs) == 3
    assert set(runs["best_round"]) == {1}
    blur = summary[summary["aug"] == "blur"].iloc[0]
    assert blur["n_seeds"] == 2
    assert abs(blur["val_exact_mean"] - 0.85) < 1e-9
    assert summary.iloc[0]["aug"] == "blur"  # trié par exactitude décroissante
    assert (results / "ablation_runs.csv").exists()
    assert (results / "ablation_summary.csv").exists()


def test_summarize_accepte_un_ancien_json_sans_preset(tmp_path: Path) -> None:
    _write_run(tmp_path, "current", "none", 42, 0.75, with_args=False)
    runs, _ = summarize(tmp_path, tmp_path / "results")
    assert runs.iloc[0]["aug"] == "current"
    assert runs.iloc[0]["prep"] == "none"


def test_summarize_sans_resultat(tmp_path: Path) -> None:
    runs, summary = summarize(tmp_path, tmp_path / "results")
    assert runs.empty
    assert summary.empty
