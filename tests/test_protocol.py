import json

import pytest

from src.evaluation.protocol import (
    EvalProtocol,
    OfficialTestAlreadyUsedError,
    assert_test_allowed,
    compute_config_hash,
    load_protocol,
    mark_test_completed,
)


# ---------- registre ----------
def test_second_call_after_completion_raises(tmp_path):
    ledger = tmp_path / "runs.json"
    assert_test_allowed("h1", ledger)
    mark_test_completed("h1", ledger)
    with pytest.raises(OfficialTestAlreadyUsedError):
        assert_test_allowed("h1", ledger)


def test_different_hash_is_allowed(tmp_path):
    ledger = tmp_path / "runs.json"
    assert_test_allowed("h1", ledger)
    mark_test_completed("h1", ledger)
    assert_test_allowed("h2", ledger)  # ne lève pas


def test_interrupted_run_can_retry_and_is_traced(tmp_path):
    ledger = tmp_path / "runs.json"
    assert_test_allowed("h1", ledger)
    assert_test_allowed("h1", ledger)  # run précédent jamais terminé
    assert json.loads(ledger.read_text())["h1"]["attempts"] == 2


def test_ledger_persists_on_disk(tmp_path):
    ledger = tmp_path / "sub" / "runs.json"
    assert_test_allowed("h1", ledger, model_name="vit")
    mark_test_completed("h1", ledger)
    entry = json.loads(ledger.read_text())["h1"]
    assert entry["status"] == "completed" and entry["model_name"] == "vit"


def test_complete_unknown_hash_raises(tmp_path):
    with pytest.raises(KeyError):
        mark_test_completed("inconnu", tmp_path / "runs.json")


def test_corrupt_ledger_raises(tmp_path):
    ledger = tmp_path / "runs.json"
    ledger.write_text("{pas du json", encoding="utf-8")
    with pytest.raises(ValueError):
        assert_test_allowed("h1", ledger)


# ---------- empreinte ----------
def test_hash_changes_with_weights_and_extra(tmp_path):
    cfg = tmp_path / "m.yaml"
    cfg.write_text("seed: 42", encoding="utf-8")
    w = tmp_path / "w.pt"
    w.write_bytes(b"poids-v1")

    h1 = compute_config_hash(cfg, w)
    assert h1 == compute_config_hash(cfg, w)  # déterministe

    w.write_bytes(b"poids-v2")
    h2 = compute_config_hash(cfg, w)
    assert h2 != h1

    assert compute_config_hash(cfg, w, extra={"tau": 0.9}) != h2


def test_hash_changes_with_config(tmp_path):
    cfg = tmp_path / "m.yaml"
    cfg.write_text("lr: 0.001", encoding="utf-8")
    h1 = compute_config_hash(cfg)
    cfg.write_text("lr: 0.0003", encoding="utf-8")
    assert compute_config_hash(cfg) != h1


# ---------- protocole ----------
def test_protocol_defaults_are_valid():
    p = EvalProtocol()
    assert p.n_seeds_models == 3 and p.alpha == 0.05


def test_protocol_rejects_unknown_metric():
    with pytest.raises(ValueError):
        EvalProtocol(metrics=("em", "magie"))


def test_protocol_rejects_bad_alpha():
    with pytest.raises(ValueError):
        EvalProtocol(alpha=1.5)


def test_load_protocol_from_yaml(tmp_path):
    pytest.importorskip("yaml")
    path = tmp_path / "evaluation.yaml"
    path.write_text("metrics: [em, cer]\nn_bootstrap: 500\n", encoding="utf-8")
    p = load_protocol(path)
    assert p.metrics == ("em", "cer") and p.n_bootstrap == 500