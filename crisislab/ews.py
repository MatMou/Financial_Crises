"""Early warning systems: targets, the signals approach, ROC analysis and logit models.

References: Kaminsky and Reinhart (1999) for the signals approach;
Bussiere and Fratzscher (2006) for the post-crisis bias; Schularick and
Taylor (2012) and Drehmann and Juselius (2014) for ROC-based evaluation;
DeLong, DeLong and Clarke-Pearson (1988) for the AUROC variance.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats


# ---------------------------------------------------------------------------
# Targets
# ---------------------------------------------------------------------------

def crisis_starts(flag: pd.Series) -> pd.Series:
    """First period of each run of ones in a 0/1 crisis indicator (within one unit)."""
    f = flag.fillna(0).astype(int)
    return ((f == 1) & (f.shift(1, fill_value=0) == 0)).astype(int)


def ews_target(df: pd.DataFrame, start_col: str, unit: str, time: str,
               horizon: tuple[int, int] = (1, 2), drop_after: int = 4) -> pd.Series:
    """Pre-crisis indicator for early-warning models.

    The target equals 1 at date t if a crisis starts in t + h for some h in
    [horizon[0], horizon[1]], and 0 otherwise. Observations in the crisis
    start period and in the ``drop_after`` periods after it are set to NaN, so
    that crisis and recovery years are not counted as tranquil periods (the
    post-crisis bias of Bussiere and Fratzscher, 2006).
    """
    out = pd.Series(np.nan, index=df.index, dtype=float)
    for _, g in df.sort_values(time).groupby(unit):
        s = g[start_col].fillna(0).astype(int).to_numpy()
        n = len(s)
        y = np.zeros(n)
        for t in range(n):
            lo, hi = t + horizon[0], min(n - 1, t + horizon[1])
            if lo <= hi and s[lo:hi + 1].any():
                y[t] = 1
        y = y.astype(float)
        for t in np.flatnonzero(s):
            y[t:min(n, t + drop_after + 1)] = np.nan
        # The last horizon[1] periods have an unobserved future: unknown target.
        y[max(0, n - horizon[1]):] = np.where(y[max(0, n - horizon[1]):] == 1, 1, np.nan)
        out.loc[g.index] = y
    return out


# ---------------------------------------------------------------------------
# The signals approach
# ---------------------------------------------------------------------------

def signal_table(indicator, target, threshold: float) -> dict:
    """Confusion matrix and the Kaminsky-Reinhart statistics for one threshold.

    A signal is issued when the indicator exceeds the threshold.
    A = signal and crisis follows, B = signal and no crisis (false alarm),
    C = no signal and crisis follows (missed crisis), D = no signal and no crisis.
    The noise-to-signal ratio is the false-alarm *rate* divided by the hit *rate*:
    [B / (B + D)] / [A / (A + C)].
    """
    x = pd.Series(indicator, dtype=float)
    y = pd.Series(target, dtype=float)
    m = x.notna() & y.notna()
    s, y = (x[m] > threshold).to_numpy(), y[m].astype(int).to_numpy()
    A = int(np.sum(s & (y == 1)))
    B = int(np.sum(s & (y == 0)))
    C = int(np.sum(~s & (y == 1)))
    D = int(np.sum(~s & (y == 0)))
    tpr = A / (A + C) if A + C else np.nan
    fpr = B / (B + D) if B + D else np.nan
    return dict(threshold=threshold, A=A, B=B, C=C, D=D, hit_rate=tpr, false_alarm_rate=fpr,
                type1=1 - tpr, type2=fpr,
                noise_to_signal=fpr / tpr if tpr and tpr > 0 else np.inf,
                p_crisis_given_signal=A / (A + B) if A + B else np.nan)


def usefulness(table: dict, mu: float = 0.5) -> float:
    """Relative usefulness of Alessi and Detken (2011) with preference weight ``mu`` on missed crises.

    Loss L = mu * T1 * P1 + (1 - mu) * T2 * (1 - P1), with P1 the unconditional
    crisis frequency. Usefulness = min(mu P1, (1 - mu)(1 - P1)) - L, reported
    relative to the first term (1 = perfect, 0 = no better than ignoring the indicator).
    """
    n = table["A"] + table["B"] + table["C"] + table["D"]
    p1 = (table["A"] + table["C"]) / n
    loss = mu * table["type1"] * p1 + (1 - mu) * table["type2"] * (1 - p1)
    benchmark = min(mu * p1, (1 - mu) * (1 - p1))
    return (benchmark - loss) / benchmark


# ---------------------------------------------------------------------------
# ROC analysis
# ---------------------------------------------------------------------------

def _clean(score, target):
    s = pd.Series(score, dtype=float).reset_index(drop=True)
    y = pd.Series(target, dtype=float).reset_index(drop=True)
    m = s.notna() & y.notna()
    return s[m].to_numpy(), y[m].astype(int).to_numpy()


def roc_curve(score, target) -> pd.DataFrame:
    """False-positive and true-positive rates for every threshold (signal when score >= threshold)."""
    s, y = _clean(score, target)
    thr = np.r_[np.inf, np.unique(s)[::-1]]
    p, n = y.sum(), (1 - y).sum()
    tpr = np.array([np.sum((s >= t) & (y == 1)) / p for t in thr])
    fpr = np.array([np.sum((s >= t) & (y == 0)) / n for t in thr])
    return pd.DataFrame({"threshold": thr, "fpr": fpr, "tpr": tpr})


def _placements(s, y):
    pos, neg = s[y == 1], s[y == 0]
    # psi(x, z) = 1 if x > z, 0.5 if tie, 0 otherwise
    cmp = (pos[:, None] > neg[None, :]).astype(float) + 0.5 * (pos[:, None] == neg[None, :])
    return cmp.mean(axis=1), cmp.mean(axis=0), cmp.mean()


def auroc(score, target) -> dict:
    """Area under the ROC curve with its DeLong standard error and 95% interval.

    The AUROC equals the probability that a randomly drawn pre-crisis
    observation has a higher score than a randomly drawn tranquil one; 0.5 is
    an uninformative indicator, 1 a perfect one.
    """
    s, y = _clean(score, target)
    v10, v01, auc = _placements(s, y)
    m, n = len(v10), len(v01)
    var = np.var(v10, ddof=1) / m + np.var(v01, ddof=1) / n
    se = float(np.sqrt(var))
    return dict(auroc=float(auc), se=se, lo=float(auc - 1.96 * se), hi=float(auc + 1.96 * se),
                n_pos=int(m), n_neg=int(n))


def auroc_compare(score_a, score_b, target) -> dict:
    """DeLong test of equal AUROC for two scores evaluated on the same observations."""
    a = pd.Series(score_a, dtype=float).reset_index(drop=True)
    b = pd.Series(score_b, dtype=float).reset_index(drop=True)
    y = pd.Series(target, dtype=float).reset_index(drop=True)
    m = a.notna() & b.notna() & y.notna()
    a, b, y = a[m].to_numpy(), b[m].to_numpy(), y[m].astype(int).to_numpy()
    va10, va01, A = _placements(a, y)
    vb10, vb01, B = _placements(b, y)
    s10 = np.cov(np.vstack([va10, vb10]))
    s01 = np.cov(np.vstack([va01, vb01]))
    S = s10 / len(va10) + s01 / len(va01)
    se = float(np.sqrt(S[0, 0] + S[1, 1] - 2 * S[0, 1]))
    z = (A - B) / se
    return dict(auroc_a=float(A), auroc_b=float(B), diff=float(A - B), se=se, z=float(z),
                p=float(2 * stats.norm.sf(abs(z))))


# ---------------------------------------------------------------------------
# Logit models
# ---------------------------------------------------------------------------

def logit(df: pd.DataFrame, formula: str, cluster: str | None = None):
    """Estimate a logit model with statsmodels; standard errors clustered by ``cluster`` if given.

    Country fixed effects can be added in the formula with ``C(country)``.
    Observations with missing values are dropped.
    """
    model = smf.logit(formula, data=df)
    if cluster is None:
        return model.fit(disp=False)
    used = model.data.row_labels
    groups = pd.factorize(df.loc[used, cluster])[0]
    return model.fit(disp=False, cov_type="cluster", cov_kwds={"groups": groups})


def recursive_forecasts(df: pd.DataFrame, formula: str, time: str, first_forecast: int,
                        min_events: int = 5, gap: int = 0) -> pd.Series:
    """Out-of-sample predicted probabilities from an expanding estimation window.

    For each period T >= first_forecast, the model is estimated on periods
    strictly before T - gap and used to predict period T. Because the target
    at date t looks up to h periods ahead, set ``gap = h`` so that every target
    used in estimation was observable at T (no look-ahead).
    """
    preds = pd.Series(np.nan, index=df.index)
    ycol = formula.split("~")[0].strip()
    for T in sorted(df[time].unique()):
        if T < first_forecast:
            continue
        train, test = df[df[time] < T - gap], df[df[time] == T]
        if train[ycol].sum() < min_events:
            continue
        try:
            res = smf.logit(formula, data=train).fit(disp=False)
            preds.loc[test.index] = res.predict(test)
        except Exception:
            continue
    return preds
