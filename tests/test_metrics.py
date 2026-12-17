import pandas as pd
import pytest

from src.evaluation.metrics import (
    cer,
    compute_metrics,
    em_by_tag,
    exact_match,
    exact_match_flags,
    invalid_format_rate,
    is_valid_format,
    levenshtein,
    off_by_one_rate,
    per_position_accuracy,
    em_by_length,
    mean_position_accuracy,
)


#  format 
@pytest.mark.parametrize("pred", ["4271", "0000000", "00A27", "", None, " 00427"])
def test_invalid_formats(pred):
    assert not is_valid_format(pred)


@pytest.mark.parametrize("pred", ["00427", "000427"])
def test_valid_formats_keep_leading_zeros(pred):
    assert is_valid_format(pred)

# ---------- longueurs mixtes ----------
def test_em_length_is_part_of_the_answer():
    assert exact_match(["00427", "000427"], ["00427", "000427"]) == 1.0
    assert exact_match(["00427"], ["000427"]) == 0.0   # valide mais faux
    assert exact_match(["000427"], ["00427"]) == 0.0


#  exact match 
def test_em_perfect():
    assert exact_match(["00427"], ["00427"]) == 1.0


def test_em_missing_zeros_is_error():
    assert exact_match(["00427"], ["427"]) == 0.0


def test_em_none_is_error():
    assert exact_match_flags(["00427"], [None]) == [False]


def test_em_mixed():
    assert exact_match(["00427", "00100"], ["00427", "00101"]) == 0.5


#  accuracy par position 
def test_position_accuracy_last_digit_wrong():
    result = per_position_accuracy(["00427"], ["00428"])
    assert result[5] == pytest.approx((1, 1, 1, 1, 0))

def test_position_accuracy_invalid_wrong_everywhere():
    result = per_position_accuracy(["00427"], ["427"])
    assert result[5] == pytest.approx((0, 0, 0, 0, 0))

def test_position_accuracy_two_images():
    accs = per_position_accuracy(
        ["00427", "00427"],
        ["00428", "00427"]
    )
    assert accs[5] == pytest.approx((1, 1, 1, 1, 0.5))

def test_position_accuracy_per_length():
    refs = ["00427", "000427"]
    preds = ["00428", "000427"]
    res = per_position_accuracy(refs, preds)
    assert res[5] == (1, 1, 1, 1, 0)
    assert res[6] == (1, 1, 1, 1, 1, 1)

def test_position_accuracy_wrong_length_is_wrong_everywhere():
    assert per_position_accuracy(["00427"], ["000427"]) == {5: (0, 0, 0, 0, 0)}


def test_mean_position_accuracy_micro():
    # 5 chiffres (4/5 justes) + 6 chiffres (6/6) = 10 / 11
    assert mean_position_accuracy(
        ["00427", "000427"], ["00428", "000427"]
    ) == pytest.approx(10 / 11)

#  CER 
def test_levenshtein_basic():
    assert levenshtein("kitten", "sitting") == 3


def test_cer_zero():
    assert cer(["00427"], ["00427"]) == 0.0


def test_cer_none_is_full_error():
    assert cer(["00427"], [None]) == 1.0


def test_cer_one_insertion():
    assert cer(["00427"], ["000427"]) == pytest.approx(0.2)


def test_cer_can_exceed_one():
    # 1 zéro apparié, 4 substitutions, 5 insertions = 9 ; 9 / 5 = 1.8
    assert cer(["00000"], ["1234567890"]) == pytest.approx(1.8)


#  format invalide 
def test_invalid_rate():
    assert invalid_format_rate(["00427", "427", None, "00A27"]) == 0.75


#  écart ±1 
def test_off_by_one():
    assert off_by_one_rate(["00427"], ["00428"]) == 1.0
    assert off_by_one_rate(["00427"], ["00426"]) == 1.0
    assert off_by_one_rate(["00427"], ["00429"]) == 0.0
    assert off_by_one_rate(["00427"], ["427"]) == 0.0  # invalide : ignoré


def test_off_by_one_requires_same_length():
    assert off_by_one_rate(["00427"], ["000428"]) == 0.0
    assert off_by_one_rate(["000427"], ["000428"]) == 1.0


def test_em_by_length():
    res = em_by_length(["00427", "00100", "000427"], ["00427", "00101", "000427"])
    assert res[5] == {"em": 0.5, "n": 2}
    assert res[6] == {"em": 1.0, "n": 1}

#  erreurs d'entrée 
def test_empty_raises():
    with pytest.raises(ValueError):
        exact_match([], [])


def test_length_mismatch_raises():
    with pytest.raises(ValueError):
        exact_match(["00427"], [])


def test_invalid_reference_raises():
    with pytest.raises(ValueError):
        exact_match(["427"], ["00427"])


#  rapport global 
def test_compute_metrics_global():
    rep = compute_metrics(["00427", "00427", "00100"], ["00427", "427", None])
    assert rep.n == 3
    assert rep.em == pytest.approx(1 / 3)
    assert rep.invalid_rate == pytest.approx(2 / 3)
    assert rep.acc_per_position[5] == pytest.approx((1 / 3,) * 5)
    assert rep.cer == pytest.approx(7 / 15)  # (0 + 2 + 5) / 15


#  tags 
def test_em_by_tag_overlap_and_unknown():
    refs = ["00427", "00428", "00100", "00001"]
    preds = ["00427", "00000", "00100", "99999"]  # flags : T F T F
    tags = pd.DataFrame(
        {
            "blur": [1, 1, "", 1],   # groupe = images 0, 1, 3
            "glare": [0, 1, 1, ""],  # groupe = images 1, 2
        }
    )
    res = em_by_tag(refs, preds, tags, ["blur", "glare"])
    assert res["blur"]["n"] == 3
    assert res["blur"]["em"] == pytest.approx(1 / 3)
    assert res["glare"]["n"] == 2
    assert res["glare"]["em"] == pytest.approx(0.5)


#  zéros initiaux de bout en bout 
def test_csv_roundtrip_keeps_leading_zeros(tmp_path):
    path = tmp_path / "labels.csv"
    pd.DataFrame({"label": ["00427", "00000"]}).to_csv(path, index=False)
    df = pd.read_csv(path, dtype={"label": str}, keep_default_na=False)
    assert df["label"].tolist() == ["00427", "00000"]