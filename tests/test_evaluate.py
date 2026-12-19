import json

import pandas as pd
import pytest

from src.evaluation.evaluate import (
    aggregate_seeds,
    evaluate_predictions,
    load_predictions_csv,
    run_evaluation,
    save_predictions_csv,
)
from src.evaluation.protocol import EvalProtocol, OfficialTestAlreadyUsedError

REFS = ["00427", "00428", "00100", "00001", "000427"]
PREDS = ["00427", "00000", "427", None, "000427"]
FAST = EvalProtocol(n_bootstrap=200)


def test_report_content_and_json_serializable():
    rep = evaluate_predictions(REFS, PREDS, FAST, model_name="m", split="val")
    assert rep["n"] == 5
    assert rep["metrics"]["em"] == pytest.approx(0.4)
    assert rep["metrics"]["invalid_rate"] == pytest.approx(0.4)
    assert "acc_mean" in rep["metrics"]
    assert rep["em_ci"]["low"] <= 0.4 <= rep["em_ci"]["high"]
    json.dumps(rep)


def test_report_by_length():
    rep = evaluate_predictions(REFS, PREDS, FAST)

    assert "by_length" in rep
    assert "5" in rep["by_length"]
    assert "6" in rep["by_length"]

    assert rep["by_length"]["5"]["n"] == 4
    assert rep["by_length"]["6"]["n"] == 1

def test_report_respects_protocol_metrics():
    rep = evaluate_predictions(REFS, PREDS, EvalProtocol(metrics=("em",), n_bootstrap=50))
    assert list(rep["metrics"]) == ["em"]


def test_report_by_tag():
    tags = pd.DataFrame({
        "image_path": list("abcde"),
        "blur": [1, 1, "", 0, 1],
    })
    rep = evaluate_predictions(REFS, PREDS, FAST, tags=tags)
    assert rep["by_tag"]["blur"]["n"] == 3
    assert rep["by_tag"]["blur"]["em"] == pytest.approx(2 / 3)
    assert "image_path" not in rep["by_tag"]


def test_invalid_split_raises():
    with pytest.raises(ValueError):
        evaluate_predictions(REFS, PREDS, split="train")


def test_predictions_csv_roundtrip_keeps_zeros_and_none(tmp_path):
    p = tmp_path / "preds.csv"
    save_predictions_csv(p, ["a", "b", "c"], ["00427", None, "00000"])
    ids, preds = load_predictions_csv(p)
    assert ids == ["a", "b", "c"]
    assert preds == ["00427", None, "00000"]


def test_aggregate_seeds():
    r1 = evaluate_predictions(
        REFS,
        ["00427", "00428", "00100", "00001", "000427"],
        FAST,
    )

    r2 = evaluate_predictions(
        REFS,
        ["00427", "00428", "00000", "00001", "000000"],
        FAST,
    )

    agg = aggregate_seeds([r1, r2])

    assert agg["n_seeds"] == 2
    assert agg["em"]["mean"] == pytest.approx(0.8)
    assert agg["em"]["std"] == pytest.approx(0.2828427, abs=1e-6)


def test_aggregate_rejects_mixed_splits():
    r1 = evaluate_predictions(REFS, PREDS, FAST, split="val")
    r2 = evaluate_predictions(REFS, PREDS, FAST, split="test")
    with pytest.raises(ValueError):
        aggregate_seeds([r1, r2])


def test_run_evaluation_val_writes_json(tmp_path):
    rep, path = run_evaluation(
        REFS, PREDS, "cnn", "val", FAST, out_dir=tmp_path / "exp"
    )
    assert path.exists()
    assert path.name.endswith("_cnn_val.json")
    assert json.loads(path.read_text(encoding="utf-8"))["n"] == 5


def test_run_evaluation_test_requires_config(tmp_path):
    with pytest.raises(ValueError):
        run_evaluation(REFS, PREDS, "cnn", "test", FAST, out_dir=tmp_path)


def test_run_evaluation_test_only_once(tmp_path):
    cfg = tmp_path / "m.yaml"
    cfg.write_text("seed: 42", encoding="utf-8")
    kwargs = dict(
        refs=REFS, preds=PREDS, model_name="vit", split="test",
        protocol=FAST, out_dir=tmp_path / "exp",
        config_path=cfg, ledger=tmp_path / "runs.json",
    )
    rep, path = run_evaluation(**kwargs)
    assert "config_hash" in rep and path.exists()
    with pytest.raises(OfficialTestAlreadyUsedError):
        run_evaluation(**kwargs)


def test_crash_before_write_does_not_lock(tmp_path):
    cfg = tmp_path / "m.yaml"
    cfg.write_text("seed: 42", encoding="utf-8")
    kwargs = dict(
        model_name="vit", split="test", protocol=FAST,
        out_dir=tmp_path / "exp", config_path=cfg, ledger=tmp_path / "runs.json",
    )
    with pytest.raises(ValueError):  # réf invalide -> plantage avant écriture
        run_evaluation(refs=["427"], preds=["00427"], **kwargs)
    run_evaluation(refs=REFS, preds=PREDS, **kwargs)  # nouvelle tentative autorisée