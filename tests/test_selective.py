import numpy as np
import pytest

from src.evaluation.selective import (
    accepted_errors_over_n,
    brier_score,
    coverage,
    deep_review_rate,
    em_among_proposed,
    expected_calibration_error,
    reliability_report,
    risk_coverage_curve,
    select_threshold,
    selective_risk,
)

# flags d'exactitude : T F T F
REFS = ["00427", "00428", "00100", "00001"]
PREDS = ["00427", "00000", "00100", "427"]
STATUSES = ["proposed", "proposed", "review_required", "invalid"]


def test_coverage_and_deep_review():
    assert coverage(STATUSES) == 0.5
    assert deep_review_rate(STATUSES) == 0.5


def test_selective_metrics_mixed_case():
    assert selective_risk(REFS, PREDS, STATUSES) == 0.5   # 1 erreur / 2 proposed
    assert em_among_proposed(REFS, PREDS, STATUSES) == 0.5
    assert accepted_errors_over_n(REFS, PREDS, STATUSES) == 0.25  # 1 / 4


def test_zero_coverage_gives_undefined_risk():
    st = ["review_required"] * 4
    assert coverage(st) == 0.0
    assert selective_risk(REFS, PREDS, st) is None
    assert em_among_proposed(REFS, PREDS, st) is None
    assert accepted_errors_over_n(REFS, PREDS, st) == 0.0


def test_proposed_with_invalid_format_counts_as_error():
    assert selective_risk(["00427"], ["427"], ["proposed"]) == 1.0


def test_unknown_status_and_length_errors():
    with pytest.raises(ValueError):
        coverage(["proposed", "peut-etre"])
    with pytest.raises(ValueError):
        selective_risk(REFS, PREDS, ["proposed"])
    with pytest.raises(ValueError):
        coverage([])


# ---------- courbe risque-couverture ----------
def test_risk_coverage_curve_values():
    refs = ["00001"] * 4
    preds = ["00001", "00001", "99999", "00001"]  # T T F T
    cov, risk = risk_coverage_curve(refs, preds, [0.9, 0.8, 0.7, 0.6])
    assert cov == pytest.approx([0.25, 0.5, 0.75, 1.0])
    assert risk == pytest.approx([0, 0, 1 / 3, 1 / 4])


def test_ties_are_grouped_not_split():
    refs = ["00001"] * 3
    preds = ["00001", "99999", "00001"]  # T F T
    cov, risk = risk_coverage_curve(refs, preds, [0.9, 0.9, 0.5])
    assert cov == pytest.approx([2 / 3, 1.0])
    assert risk == pytest.approx([0.5, 1 / 3])


def test_select_threshold_max_coverage_under_target():
    refs = ["00001"] * 4
    preds = ["00001", "00001", "99999", "00001"]
    scores = [0.9, 0.8, 0.7, 0.6]
    assert select_threshold(refs, preds, scores, 0.0) == {
        "tau": 0.8, "coverage": 0.5, "risk": 0.0,
    }
    res = select_threshold(refs, preds, scores, 0.25)
    assert res["tau"] == 0.6 and res["coverage"] == 1.0


def test_select_threshold_unreachable_returns_none():
    assert select_threshold(["00001"], ["99999"], [0.9], 0.0) is None


def test_scores_must_be_complete():
    with pytest.raises(ValueError):
        risk_coverage_curve(["00001"], ["00001"], [None])
    with pytest.raises(ValueError):
        select_threshold(["00001"], ["00001"], [0.5], 1.5)


# ---------- calibration ----------
def test_ece_and_brier_by_hand():
    refs = ["00001"] * 4
    preds = ["00001", "99999", "99999", "99999"]  # T F F F
    conf = [1.0, 1.0, 0.0, 0.0]
    # classe 9 : exactitude 0.5 vs confiance 1 -> 0.5 * 2/4 ; classe 0 : 0
    assert expected_calibration_error(refs, preds, conf) == pytest.approx(0.25)
    assert brier_score(refs, preds, conf) == pytest.approx(0.25)


def test_perfectly_calibrated_has_zero_ece():
    refs = ["00001"] * 2
    assert expected_calibration_error(refs, ["00001", "00001"], [1.0, 1.0]) == 0.0


def test_confidence_out_of_range_raises():
    with pytest.raises(ValueError):
        brier_score(["00001"], ["00001"], [1.2])


# ---------- rapport groupé ----------
def test_reliability_report_keys_and_values():
    rep = reliability_report(REFS, PREDS, STATUSES, [0.9, 0.6, 0.8, 0.1])
    assert rep["em_global"] == 0.5
    assert rep["coverage"] == 0.5
    assert rep["selective_risk"] == 0.5
    assert {"ece", "brier"} <= rep.keys()
    assert np.isfinite(rep["ece"])