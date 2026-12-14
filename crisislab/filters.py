"""Trend filters used for credit gaps and output gaps."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import sparse
from scipy.sparse.linalg import spsolve


def hp_filter(x, lam: float = 1600.0) -> np.ndarray:
    """Two-sided Hodrick-Prescott trend of a series without missing values.

    Solves (I + lam * D'D) tau = x, where D is the second-difference matrix.
    """
    y = np.asarray(x, dtype=float)
    n = len(y)
    if n < 3:
        return y.copy()
    d = sparse.diags([np.ones(n - 2), -2 * np.ones(n - 2), np.ones(n - 2)], [0, 1, 2], shape=(n - 2, n))
    a = sparse.eye(n) + lam * (d.T @ d)
    return spsolve(a.tocsc(), y)


def one_sided_hp(x: pd.Series, lam: float = 400_000.0, min_obs: int = 41) -> pd.Series:
    """Real-time (one-sided) HP trend.

    The trend at date t is the end point of a two-sided HP filter applied to
    the data available up to t. This mimics what a policymaker could have
    computed at the time and is the construction behind the Basel III credit
    gap, which uses quarterly data and lambda = 400,000 (Drehmann and
    Tsatsaronis, 2014). Dates with fewer than ``min_obs`` observations up to
    and including t get NaN; the default of 41 quarters reproduces the BIS
    convention of publishing the gap once ten years of data are available.
    """
    s = x.dropna()
    out = pd.Series(np.nan, index=s.index)
    v = s.to_numpy(dtype=float)
    for t in range(min_obs - 1, len(v)):
        out.iloc[t] = hp_filter(v[: t + 1], lam)[-1]
    return out.reindex(x.index)


def credit_gap(ratio: pd.Series, lam: float = 400_000.0, min_obs: int = 41) -> pd.DataFrame:
    """Credit-to-GDP gap: deviation of the ratio from its one-sided HP trend (percentage points)."""
    trend = one_sided_hp(ratio, lam, min_obs)
    return pd.DataFrame({"ratio": ratio, "trend": trend, "gap": ratio - trend})


def basel_ccyb(gap, low: float = 2.0, high: float = 10.0, max_buffer: float = 2.5):
    """Buffer guide of the Basel Committee (2010): 0 below ``low``, linear up to ``max_buffer`` at ``high``."""
    g = np.asarray(gap, dtype=float)
    b = np.clip((g - low) / (high - low), 0, 1) * max_buffer
    return pd.Series(b, index=gap.index) if isinstance(gap, pd.Series) else b
