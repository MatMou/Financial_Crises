"""Business-cycle dating, event paths and local projections for annual panels.

References: Bry and Boschan (1971) for turning points; Jorda (2005) for local
projections; Jorda, Schularick and Taylor (2013) for the comparison of normal
and financial recessions.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm


def annual_peaks(x: pd.Series) -> pd.Series:
    """Business-cycle peaks in an annual series: years in which the level exceeds both neighbours.

    This is the annual-data rule used by Jorda, Schularick and Taylor (2013):
    a peak at t means x_t > x_{t-1} and x_t > x_{t+1}.
    """
    up = x > x.shift(1)
    down = x > x.shift(-1)
    return (up & down).astype(int)


def classify_recessions(df: pd.DataFrame, unit: str, time: str, peak_col: str, crisis_start_col: str,
                        window: int = 2) -> pd.Series:
    """Label each peak 'financial' if a crisis starts within +/- ``window`` years of it, else 'normal'."""
    lab = pd.Series(np.nan, index=df.index, dtype=object)
    for _, g in df.sort_values(time).groupby(unit):
        years = g.loc[g[crisis_start_col] == 1, time].to_numpy()
        for i, row in g[g[peak_col] == 1].iterrows():
            near = np.any(np.abs(years - row[time]) <= window) if len(years) else False
            lab.loc[i] = "financial" if near else "normal"
    return lab


def event_paths(df: pd.DataFrame, unit: str, time: str, var: str, event_col: str,
                horizons=range(0, 6), log: bool = True, scale: float = 100.0) -> pd.DataFrame:
    """Cumulative change of ``var`` from each event date (h = 0) to h periods later.

    Returns one row per event and one column per horizon; with ``log=True``
    the change is 100 x the log difference.
    """
    rows = {}
    for u, g in df.sort_values(time).groupby(unit):
        s = g.set_index(time)[var].astype(float)
        if log:
            s = np.log(s)
        for t in g.loc[g[event_col] == 1, time]:
            rows[(u, t)] = {h: scale * (s.get(t + h, np.nan) - s.get(t, np.nan)) for h in horizons}
    out = pd.DataFrame.from_dict(rows, orient="index")
    out.index.names = [unit, time]
    return out


def local_projections(df: pd.DataFrame, y: str, shock: str, unit: str, time: str,
                      horizons=range(0, 6), controls: list[str] | None = None,
                      unit_fe: bool = True, cumulative: bool = True, cluster: str | None = None,
                      sample: str | None = None) -> pd.DataFrame:
    """Panel local projections of Jorda (2005).

    For each horizon h, regress y_{t+h} - y_{t-1} (``cumulative=True``) or
    y_{t+h} on the shock at t, the controls at t, and unit fixed effects.
    ``sample`` optionally names a 0/1 column that restricts the estimation
    sample (for example, recession peaks only). Standard errors are clustered
    by ``cluster`` (default: the unit).
    """
    controls = controls or []
    d = df.sort_values([unit, time]).copy()
    g = d.groupby(unit)[y]
    out = []
    for h in horizons:
        lead = g.shift(-h)
        dep = lead - g.shift(1) if cumulative else lead
        X = d[[shock] + controls].copy()
        if unit_fe:
            X = pd.concat([X, pd.get_dummies(d[unit], prefix="fe", drop_first=True, dtype=float)], axis=1)
        X = sm.add_constant(X)
        m = dep.notna() & X.notna().all(axis=1)
        if sample is not None:
            m &= d[sample] == 1
        groups = pd.factorize(d.loc[m, cluster or unit])[0]
        res = sm.OLS(dep[m], X[m]).fit(cov_type="cluster", cov_kwds={"groups": groups})
        b, se = res.params[shock], res.bse[shock]
        out.append(dict(h=h, coef=b, se=se, lo=b - 1.96 * se, hi=b + 1.96 * se, n=int(m.sum())))
    return pd.DataFrame(out).set_index("h")
