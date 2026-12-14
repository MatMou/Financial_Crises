"""Market-based measures of systemic risk.

References: Acharya, Pedersen, Philippon and Richardson (2017) for marginal
expected shortfall (MES); Brownlees and Engle (2017) and Acharya, Engle and
Richardson (2012) for SRISK; Adrian and Brunnermeier (2016) for CoVaR.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.regression.quantile_regression import QuantReg


def mes(r_firm: pd.Series, r_mkt: pd.Series, q: float = 0.05) -> float:
    """Marginal expected shortfall: mean firm return on the days the market is in its worst ``q`` tail."""
    d = pd.concat([r_firm, r_mkt], axis=1).dropna()
    cut = d.iloc[:, 1].quantile(q)
    return float(d.loc[d.iloc[:, 1] <= cut].iloc[:, 0].mean())


def rolling_mes(r_firm: pd.Series, r_mkt: pd.Series, window: int = 250, q: float = 0.05) -> pd.Series:
    """MES over a rolling window of ``window`` observations."""
    d = pd.concat([r_firm, r_mkt], axis=1).dropna()
    vals = [mes(d.iloc[i - window:i, 0], d.iloc[i - window:i, 1], q) if i >= window else np.nan
            for i in range(1, len(d) + 1)]
    return pd.Series(vals, index=d.index, name="mes")


def lrmes_from_mes(mes_daily, crash: float = 0.40) -> float:
    """Approximate long-run MES (six-month loss given a 40% market fall) from daily MES.

    Acharya, Engle and Richardson (2012) use LRMES ~ 1 - exp(-18 x MES), where
    MES is the expected daily loss (positive number) in a 2% market decline.
    """
    m = -np.asarray(mes_daily, float) if np.mean(mes_daily) < 0 else np.asarray(mes_daily, float)
    return 1 - np.exp(-18 * m)


def srisk(debt, equity, lrmes, k: float = 0.08):
    """Capital shortfall in a crisis: SRISK = k D - (1 - k)(1 - LRMES) W (Brownlees and Engle, 2017).

    ``debt`` is the book value of liabilities, ``equity`` the market value of
    equity, ``k`` the prudential capital ratio. Positive values are shortfalls.
    """
    return k * np.asarray(debt, float) - (1 - k) * (1 - np.asarray(lrmes, float)) * np.asarray(equity, float)


def delta_covar(r_inst: pd.Series, r_sys: pd.Series, q: float = 0.05) -> dict:
    """Unconditional Delta-CoVaR of Adrian and Brunnermeier (2016).

    Quantile regression of the system return on the institution's return at
    quantile q: X_sys = a + b X_inst. CoVaR at the institution's distress
    (its q-quantile) minus CoVaR at its median gives
    Delta-CoVaR = b [VaR_inst(q) - VaR_inst(0.5)].
    """
    d = pd.concat([r_inst, r_sys], axis=1).dropna()
    x, y = d.iloc[:, 0], d.iloc[:, 1]
    res = QuantReg(y, sm.add_constant(x)).fit(q=q, max_iter=5000)
    b = float(res.params.iloc[1])
    var_q, var_med = float(x.quantile(q)), float(x.quantile(0.5))
    return dict(beta=b, var_q=var_q, var_median=var_med, delta_covar=b * (var_q - var_med))
