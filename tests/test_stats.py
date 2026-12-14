import pytest

from src.evaluation.stats import bootstrap_ci, mcnemar_test


# ---------- bootstrap ----------
def test_bootstrap_same_seed_same_ci():
    flags = [True] * 80 + [False] * 20
    assert bootstrap_ci(flags, seed=1) == bootstrap_ci(flags, seed=1)


def test_bootstrap_all_correct_is_degenerate():
    assert bootstrap_ci([True] * 50) == (1.0, 1.0)


def test_bootstrap_all_wrong_is_degenerate():
    assert bootstrap_ci([False] * 50) == (0.0, 0.0)


def test_bootstrap_contains_estimate_and_is_ordered():
    flags = [True] * 50 + [False] * 50
    low, high = bootstrap_ci(flags)
    assert low < 0.5 < high
    assert 0.38 < low < 0.45 and 0.55 < high < 0.62


def test_bootstrap_narrows_with_more_data():
    small = bootstrap_ci([True] * 40 + [False] * 10)
    large = bootstrap_ci([True] * 800 + [False] * 200)
    assert (large[1] - large[0]) < (small[1] - small[0])


def test_bootstrap_errors():
    with pytest.raises(ValueError):
        bootstrap_ci([])
    with pytest.raises(ValueError):
        bootstrap_ci([True], alpha=1.5)


# ---------- McNemar ----------
def test_mcnemar_exact_known_value():
    # b = 10, c = 0 : p = 2 * (1 / 2**10) = 2/1024
    a = [True] * 10 + [True] * 5
    b = [False] * 10 + [True] * 5
    res = mcnemar_test(a, b)
    assert (res["b"], res["c"]) == (10, 0)
    assert res["method"] == "exact"
    assert res["p_value"] == pytest.approx(2 / 1024)


def test_mcnemar_balanced_discordance_p_is_one():
    a = [True] * 5 + [False] * 5
    b = [False] * 5 + [True] * 5
    res = mcnemar_test(a, b)
    assert (res["b"], res["c"]) == (5, 5)
    assert res["p_value"] == 1.0


def test_mcnemar_no_discordance():
    res = mcnemar_test([True, False], [True, False])
    assert res["p_value"] == 1.0 and res["method"] == "none"


def test_mcnemar_chi2_branch():
    # b = 30, c = 10 : chi2 = (20 - 1)^2 / 40 = 9.025 -> p ≈ 0.00266
    a = [True] * 30 + [False] * 10
    b = [False] * 30 + [True] * 10
    res = mcnemar_test(a, b)
    assert res["method"] == "chi2"
    assert res["p_value"] == pytest.approx(0.00266, abs=2e-4)


def test_mcnemar_is_symmetric():
    a = [True] * 12 + [False] * 3
    b = [False] * 12 + [True] * 3
    assert mcnemar_test(a, b)["p_value"] == pytest.approx(
        mcnemar_test(b, a)["p_value"]
    )


def test_mcnemar_length_mismatch_raises():
    with pytest.raises(ValueError):
        mcnemar_test([True], [True, False])


def test_mcnemar_ids_mismatch_raises():
    with pytest.raises(ValueError):
        mcnemar_test([True, False], [True, False], ids_a=["a", "b"], ids_b=["a", "c"])


def test_mcnemar_ids_must_come_together():
    with pytest.raises(ValueError):
        mcnemar_test([True], [True], ids_a=["a"])