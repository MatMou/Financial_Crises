"""Real-time bubble detection: the BSADF and GSADF tests of Phillips, Shi and Yu (2015).

The test runs right-tailed augmented Dickey-Fuller (ADF) regressions

    dy_t = a + rho * y_{t-1} + sum_{j=1..k} phi_j dy_{t-j} + e_t

over many sub-samples. Explosive behaviour (rho > 0) signals a bubble. The
backward sup ADF statistic at date e is the largest ADF t-statistic over all
windows ending at e with at least ``w`` observations; GSADF is the supremum of
BSADF over e. A date belongs to a bubble episode when BSADF exceeds its
critical value.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def _design(y: np.ndarray, k: int):
    dy = np.diff(y)
    n = len(dy) - k
    Y = dy[k:]
    cols = [np.ones(n), y[k:-1]] + [dy[k - j:len(dy) - j] for j in range(1, k + 1)]
    return Y, np.column_stack(cols)


def bsadf(y, r0: float | None = None, k: int = 0) -> pd.Series:
    """Backward sup ADF sequence. ``r0`` is the minimum window as a share of the sample
    (default 0.01 + 1.8 / sqrt(T), as recommended by Phillips, Shi and Yu, 2015)."""
    s = pd.Series(y).dropna()
    v = s.to_numpy(float)
    Y, X = _design(v, k)
    n, p = X.shape
    r0 = r0 if r0 is not None else 0.01 + 1.8 / np.sqrt(len(v))
    w = max(int(np.floor(r0 * len(v))), p + 3)
    # Cumulative cross-products allow O(1) sums over any window [a, b).
    XX = np.concatenate([np.zeros((1, p, p)), np.cumsum(X[:, :, None] * X[:, None, :], axis=0)])
    XY = np.concatenate([np.zeros((1, p)), np.cumsum(X * Y[:, None], axis=0)])
    YY = np.concatenate([[0.0], np.cumsum(Y * Y)])
    out = np.full(n, np.nan)
    for b in range(w, n + 1):
        a = np.arange(0, b - w + 1)
        sxx = XX[b] - XX[a]
        sxy = XY[b] - XY[a]
        syy = YY[b] - YY[a]
        beta = np.linalg.solve(sxx, sxy[:, :, None])[:, :, 0]
        rss = syy - np.einsum("ij,ij->i", beta, sxy)
        dof = (b - a) - p
        sig2 = rss / dof
        inv11 = np.linalg.inv(sxx)[:, 1, 1]
        t = beta[:, 1] / np.sqrt(sig2 * inv11)
        out[b - 1] = np.max(t)
    idx = s.index[k + 1:]
    return pd.Series(out, index=idx, name="bsadf")


def gsadf(y, r0: float | None = None, k: int = 0) -> float:
    """Generalised sup ADF statistic: the maximum of the BSADF sequence."""
    return float(np.nanmax(bsadf(y, r0, k).to_numpy()))


def critical_values(n: int, r0: float | None = None, k: int = 0, reps: int = 499,
                    quantiles=(0.90, 0.95, 0.99), seed: int = 0) -> dict:
    """Monte Carlo critical values under a random walk with asymptotically negligible drift.

    The null data-generating process is y_t = n^(-1) + y_{t-1} + e_t, e_t ~ N(0, 1),
    following Phillips, Shi and Yu (2015). Returns the GSADF quantiles and,
    for date-stamping, the quantiles of the BSADF statistic pooled over dates
    (a conservative constant critical value).
    """
    rng = np.random.default_rng(seed)
    seqs = []
    for _ in range(reps):
        e = rng.standard_normal(n)
        y = np.cumsum(1.0 / n + e)
        seqs.append(bsadf(y, r0, k).to_numpy())
    seqs = np.vstack(seqs)
    g = np.nanmax(seqs, axis=1)
    return dict(gsadf={q: float(np.quantile(g, q)) for q in quantiles},
                bsadf={q: np.nanquantile(seqs, q, axis=0) for q in quantiles})


def episodes(flag: pd.Series, min_length: int = 1) -> list[tuple]:
    """Start and end dates of runs of True in a boolean series, keeping runs of at least ``min_length``."""
    f = flag.fillna(False).astype(bool)
    runs, start, prev, count = [], None, None, 0
    for d, v in f.items():
        if v and start is None:
            start, count = d, 1
        elif v:
            count += 1
        if not v and start is not None:
            if count >= min_length:
                runs.append((start, prev))
            start, count = None, 0
        prev = d
    if start is not None and count >= min_length:
        runs.append((start, prev))
    return runs
