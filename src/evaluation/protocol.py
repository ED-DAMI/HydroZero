from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_LEDGER = "experiments/test_runs.json"
KNOWN_METRICS = frozenset(
    {"em", "acc_per_position", "cer", "invalid_rate", "off_by_one"}
)


class OfficialTestAlreadyUsedError(RuntimeError):
    """Le test officiel a déjà été évalué pour cette configuration figée."""

# Protocole
@dataclass(frozen=True)
class EvalProtocol:
    """Paramètres d'évaluation communs à tous les modèles."""

    metrics: tuple[str, ...] = ("em", "acc_per_position", "cer", "invalid_rate")
    digit_lengths: tuple[int, ...] = (5, 6)  
    n_bootstrap: int = 10_000
    alpha: float = 0.05
    seed: int = 42
    n_seeds_models: int = 3
    mcnemar_exact_threshold: int = 25

    def __post_init__(self) -> None:
        unknown = set(self.metrics) - KNOWN_METRICS
        if unknown:
            raise ValueError(f"Métriques inconnues : {sorted(unknown)}")
        if self.n_bootstrap < 1:
            raise ValueError("n_bootstrap doit être >= 1.")
        if not 0 < self.alpha < 1:
            raise ValueError("alpha doit être dans ]0, 1[.")
        if self.n_seeds_models < 1:
            raise ValueError("n_seeds_models doit être >= 1.")


def load_protocol(path: str | Path = "configs/evaluation.yaml") -> EvalProtocol:
    """Charge le protocole depuis un YAML (clés absentes = valeurs par défaut)."""
    import yaml  # import local : dépendance optionnelle

    with open(path, encoding="utf-8") as f:
        raw: dict[str, Any] = yaml.safe_load(f) or {}
    if "metrics" in raw:
        raw["metrics"] = tuple(raw["metrics"])
    if "digit_lengths" in raw:
        raw["digit_lengths"] = tuple(
            int(length) for length in raw["digit_lengths"]
        )
    return EvalProtocol(**raw)


# Empreinte d'une configuration figée
def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def compute_config_hash(
    config_path: str | Path,
    weights_path: str | Path | None = None,
    extra: dict[str, Any] | None = None,
) -> str:

    parts = {"config": _file_sha256(Path(config_path))}
    if weights_path is not None:
        parts["weights"] = _file_sha256(Path(weights_path))
    if extra:
        parts["extra"] = json.dumps(extra, sort_keys=True, default=str)
    payload = json.dumps(parts, sort_keys=True).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


# Registre des évaluations test
def _read_ledger(path: Path) -> dict[str, dict[str, Any]]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Registre illisible ({path}) : {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"Registre invalide ({path}) : un objet JSON est attendu.")
    return data


def _write_ledger(path: Path, data: dict[str, dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")
    os.replace(tmp, path)  # écriture atomique


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def assert_test_allowed(
    config_hash: str,
    ledger: str | Path = DEFAULT_LEDGER,
    model_name: str | None = None,
) -> None:

    path = Path(ledger)
    data = _read_ledger(path)
    entry = data.get(config_hash)

    if entry is not None and entry.get("status") == "completed":
        raise OfficialTestAlreadyUsedError(
            f"Le test officiel a déjà été évalué pour cette configuration "
            f"(le {entry.get('completed_at')}, modèle {entry.get('model_name')}). "
            f"Une nouvelle évaluation exige une nouvelle configuration gelée."
        )

    if entry is None:
        data[config_hash] = {
            "model_name": model_name,
            "status": "started",
            "started_at": _now(),
            "attempts": 1,
        }
    else:
        entry["attempts"] = int(entry.get("attempts", 1)) + 1
        entry["last_attempt_at"] = _now()
    _write_ledger(path, data)


def mark_test_completed(
    config_hash: str, ledger: str | Path = DEFAULT_LEDGER
) -> None:
    """À appeler une fois les résultats du test écrits sur disque."""
    path = Path(ledger)
    data = _read_ledger(path)
    if config_hash not in data:
        raise KeyError("Configuration absente du registre : appeler assert_test_allowed d'abord.")
    data[config_hash]["status"] = "completed"
    data[config_hash]["completed_at"] = _now()
    _write_ledger(path, data)