"""Tests for the crisislab toolkit. Run with: pytest -q

Tests that need downloads are marked ``network`` and skipped when offline.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from crisislab import bubbles, ews, filters, lp, models, systemic  # noqa: E402
from crisislab import data  # noqa: E402


# --- filters ---------------------------------------------------------------

def test_hp_matches_statsmodels():
    from statsmodels.tsa.filters.hp_filter import hpfilter
    x = np.random.default_rng(1).normal(size=150).cumsum()
    assert np.allclose(hpfilter(x, 1600)[1], filters.hp_filter(x, 1600))


def test_one_sided_uses_only_past_data():
    x = pd.Series(np.random.default_rng(2).normal(size=80).cumsum())
    full = filters.one_sided_hp(x, 1600, min_obs=10)
    cut = filters.one_sided_hp(x.iloc[:50], 1600, min_obs=10)
    assert np.allclose(full.iloc[:50].dropna(), cut.dropna())


def test_basel_buffer_guide():
    g = pd.Series([0.0, 2.0, 6.0, 10.0, 15.0])
    assert np.allclose(filters.basel_ccyb(g), [0, 0, 1.25, 2.5, 2.5])


@pytest.mark.network
def test_credit_gap_replicates_bis():
    try:
        g = data.bis_credit_gap("US")
    except Exception:
        pytest.skip("BIS not reachable")
    mine = filters.credit_gap(g[("US", "ratio")].dropna())
    d = (mine["gap"] - g[("US", "gap")]).dropna()
    assert len(d) > 200 and d.abs().max() < 1e-4
    # The first published gap is the first date with 41 observations.
    assert mine["gap"].first_valid_index() == g[("US", "gap")].first_valid_index()


# --- early warning ---------------------------------------------------------

def test_auroc_equals_mann_whitney():
    from scipy.stats import mannwhitneyu
    rng = np.random.default_rng(3)
    y = rng.integers(0, 2, 300)
    s = rng.normal(size=300) + 0.8 * y
    u = mannwhitneyu(s[y == 1], s[y == 0]).statistic
    assert np.isclose(ews.auroc(s, y)["auroc"], u / ((y == 1).sum() * (y == 0).sum()))


def test_auroc_matches_sklearn_and_roc_curve_area():
    from sklearn.metrics import roc_auc_score
    rng = np.random.default_rng(4)
    y = rng.integers(0, 2, 200)
    s = np.round(rng.normal(size=200) + y, 1)  # ties
    a = ews.auroc(s, y)["auroc"]
    assert np.isclose(a, roc_auc_score(y, s))
    r = ews.roc_curve(s, y)
    assert np.isclose(np.trapezoid(r.tpr, r.fpr), a)


def test_signal_table_noise_to_signal_is_ratio_of_rates():
    x = [1, 1, 1, 0, 0, 0, 1, 0]
    y = [1, 1, 0, 1, 0, 0, 0, 0]
    t = ews.signal_table(x, y, 0.5)
    assert (t["A"], t["B"], t["C"], t["D"]) == (2, 2, 1, 3)
    assert np.isclose(t["noise_to_signal"], (2 / 5) / (2 / 3))


def test_ews_target_and_post_crisis_exclusion():
    df = pd.DataFrame({"c": ["a"] * 10, "t": range(10), "s": [0, 0, 0, 0, 1, 0, 0, 0, 0, 0]})
    y = ews.ews_target(df, "s", "c", "t", horizon=(1, 2), drop_after=2)
    assert list(y.iloc[:4]) == [0, 0, 1, 1]
    assert y.iloc[4:7].isna().all() and y.iloc[7] == 0
    assert y.iloc[8:].isna().all()  # unknown future


def test_delong_compare_identical_scores():
    rng = np.random.default_rng(5)
    y = rng.integers(0, 2, 150)
    s = rng.normal(size=150) + y
    r = ews.auroc_compare(s, s + rng.normal(scale=0.05, size=150), y)
    assert abs(r["diff"]) < 0.02 and r["p"] > 0.05


# --- local projections -----------------------------------------------------

def test_annual_peaks():
    x = pd.Series([1, 2, 3, 2, 3, 4, 5, 4])
    assert list(lp.annual_peaks(x)) == [0, 0, 1, 0, 0, 0, 1, 0]


def test_local_projection_recovers_dynamic_effect():
    rng = np.random.default_rng(6)
    rows = []
    for c in range(30):
        y, shocks = 0.0, rng.normal(size=60)
        for t in range(60):
            y += 0.5 * shocks[t] + (0.3 * shocks[t - 1] if t > 0 else 0) + rng.normal(scale=0.1)
            rows.append(dict(c=c, t=t, y=y, s=shocks[t]))
    df = pd.DataFrame(rows)
    res = lp.local_projections(df, "y", "s", "c", "t", horizons=[0, 1, 2])
    assert (np.abs(res.coef.values - [0.5, 0.8, 0.8]) < 3 * res.se.values).all()


# --- models ----------------------------------------------------------------

def test_dd_contract_properties():
    c = models.dd_contract(pi=0.25, R=1.5, gamma=2)
    assert 1 < c["c1"] < c["c2"] < 1.5
    assert np.isclose(0.25 * c["c1"] + 0.75 * c["c2"] / 1.5, 1)
    # No run: payoff of waiting at f = pi equals c2.
    assert np.isclose(models.dd_patient_payoff(0.25, c["c1"], 0.25, 1.5), c["c2"])
    f = models.dd_run_threshold(c["c1"], 0.25, 1.5, liquidation=0.5)
    assert 0.25 < f < 1
    assert np.isclose(models.dd_patient_payoff(f, c["c1"], 0.25, 1.5, 0.5), c["c1"], atol=1e-6)


def test_global_game_limit():
    r = models.global_game_threshold(lam=0.3, mu=0.5, alpha=1.0, beta=1e6)
    assert abs(r["theta_star"] - 0.3) < 1e-2


def test_flood_garber_timing():
    r = models.flood_garber(R0=50, mu=2, alpha=10, beta=2, S_bar=100)
    assert np.isclose(r["T"], 25 - 5)
    p = r["path"]
    after = p[p.t > r["T"]].iloc[0]
    assert np.isclose(after.exchange_rate, after.shadow_rate)


def test_debt_dynamics():
    b = models.debt_path(1.0, 0.03, 0.03, 0.0, 10)
    assert np.isclose(b.iloc[-1], 1.0)
    pb = models.stabilizing_primary_balance(1.2, 0.05, 0.02)
    assert np.isclose(models.debt_path(1.2, 0.05, 0.02, pb, 5).iloc[-1], 1.2)


def test_eisenberg_noe_two_banks():
    # Bank 0 owes 10 to bank 1 and has 4 of external assets: it pays 4.
    r = models.eisenberg_noe([[0, 10], [0, 0]], [4, 1])
    assert np.allclose(r["payments"], [4, 0]) and r["default"][0] and not r["default"][1]


def test_eisenberg_noe_cascade():
    L = np.array([[0, 10, 0], [0, 0, 10], [0, 0, 0]])
    r = models.eisenberg_noe(L, [2, 5, 0])
    assert np.allclose(r["payments"], [2, 7, 0])


# --- bubbles ---------------------------------------------------------------

def test_bsadf_matches_brute_force_adf():
    import statsmodels.api as sm
    rng = np.random.default_rng(7)
    y = np.cumsum(rng.normal(size=60))
    b = bubbles.bsadf(y, r0=0.3, k=1)
    # Brute force for the last date.
    dy = np.diff(y)
    best = -np.inf
    n = len(dy) - 1
    Y = dy[1:]
    X = np.column_stack([np.ones(n), y[1:-1], dy[:-1]])
    w = max(int(np.floor(0.3 * 60)), 6)
    for a in range(0, n - w + 1):
        res = sm.OLS(Y[a:], X[a:]).fit()
        best = max(best, res.tvalues[1])
    assert np.isclose(b.iloc[-1], best)


def test_gsadf_detects_explosive_segment():
    rng = np.random.default_rng(8)
    e = rng.normal(size=200)
    y = np.cumsum(e)
    for t in range(120, 150):
        y[t] = 1.06 * y[t - 1] + e[t]
    assert bubbles.gsadf(y) > 2.5


# --- systemic risk ---------------------------------------------------------

def test_mes_and_covar_signs():
    rng = np.random.default_rng(9)
    m = pd.Series(rng.normal(size=2000))
    f = 1.2 * m + pd.Series(rng.normal(size=2000))
    assert systemic.mes(f, m) < 0
    assert systemic.delta_covar(f, m)["delta_covar"] < 0
    assert systemic.srisk(100, 10, 0.5) > 0


def test_vasicek_tranches_add_up():
    # Expected losses of tranches weighted by thickness add up to the pool's expected loss.
    pd_, rho, lgd = 0.05, 0.2, 0.5
    cuts = [0, 0.03, 0.07, 0.15, 1.0]
    total = sum(models.tranche_stats(pd_, rho, a, d, lgd)["expected_loss"] * (d - a) for a, d in zip(cuts[:-1], cuts[1:]))
    assert np.isclose(total, pd_ * lgd, rtol=1e-3)
    s = models.tranche_stats(pd_, rho, 0.15, 1.0, lgd)
    z = np.random.default_rng(0).standard_normal(400_000)
    assert np.isclose(s["p_hit"], np.mean(models.vasicek_pool_loss(z, pd_, rho, lgd) > 0.15), atol=2e-3)
