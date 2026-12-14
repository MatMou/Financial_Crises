"""Small theoretical models used in the sessions, written as plain functions.

Each function documents the model it implements and the paper it comes from.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import optimize, stats


# ---------------------------------------------------------------------------
# Diamond and Dybvig (1983)
# ---------------------------------------------------------------------------

def dd_contract(pi: float, R: float, gamma: float) -> dict:
    """Optimal deposit contract in Diamond and Dybvig (1983) with CRRA utility.

    A fraction ``pi`` of depositors is impatient (consumes at date 1), the rest
    is patient (date 2). The long asset returns ``R`` > 1 at date 2 per unit
    invested at date 0; storage returns 1. The planner maximises
    pi u(c1) + (1 - pi) u(c2) subject to pi c1 + (1 - pi) c2 / R = 1, with
    u(c) = c^(1 - gamma) / (1 - gamma). The first-order condition
    u'(c1) = R u'(c2) gives c2 = R^(1/gamma) c1 and
    c1 = 1 / (pi + (1 - pi) R^((1 - gamma) / gamma)).
    With gamma > 1, 1 < c1 < c2 < R: the bank insures depositors against
    liquidity shocks, which is the source of its fragility.
    """
    c1 = 1.0 / (pi + (1 - pi) * R ** ((1 - gamma) / gamma))
    c2 = R ** (1 / gamma) * c1
    return dict(c1=c1, c2=c2, liquid_share=pi * c1, autarky_c1=1.0, autarky_c2=R)


def dd_patient_payoff(f: float, c1: float, pi: float, R: float, liquidation: float = 1.0) -> float:
    """Date-2 payoff of a patient depositor who waits when a fraction ``f`` of all depositors withdraws at date 1.

    The bank holds liquid assets pi * c1 and long assets 1 - pi * c1. Date-1
    withdrawals beyond the liquid holdings are met by liquidating long assets
    at ``liquidation`` per unit (sequential service). If the bank fails at
    date 1, those who wait receive 0.
    """
    liquid = pi * c1
    long_assets = 1 - liquid
    need = f * c1 - liquid
    if need <= 0:
        remaining_long = long_assets
        remaining_cash = -need
    else:
        sold = need / liquidation
        if sold >= long_assets:
            return 0.0
        remaining_long = long_assets - sold
        remaining_cash = 0.0
    if f >= 1:
        return 0.0
    return (R * remaining_long + remaining_cash) / (1 - f)


def dd_run_threshold(c1: float, pi: float, R: float, liquidation: float = 1.0) -> float:
    """Smallest withdrawal share f at which waiting pays less than withdrawing (payoff(f) = c1)."""
    g = lambda f: dd_patient_payoff(f, c1, pi, R, liquidation) - c1
    if g(pi) < 0:
        return pi
    lo, hi = pi, 1 - 1e-9
    if g(hi) > 0:
        return 1.0
    return optimize.brentq(g, lo, hi)


# ---------------------------------------------------------------------------
# Global games (Morris and Shin, 1998, 2003)
# ---------------------------------------------------------------------------

def global_game_threshold(lam: float, mu: float, alpha: float, beta: float) -> dict:
    """Unique run threshold in a global game of debt rollover with a normal prior.

    Fundamentals theta ~ N(mu, 1/alpha); creditor i observes x_i = theta + e_i,
    e_i ~ N(0, 1/beta). The borrower survives iff the share of creditors who
    withdraw is below theta. Rolling over pays 1 if the borrower survives and 0
    otherwise; withdrawing pays ``lam`` in (0, 1). In the threshold equilibrium
    creditors withdraw when x < x*, and the borrower fails when theta < theta*:

        theta* = Phi( sqrt(beta) (x* - theta*) )                       (critical mass)
        lam    = 1 - Phi( sqrt(alpha + beta) (theta* - (alpha mu + beta x*) / (alpha + beta)) )   (indifference)

    The solution is unique when beta is large relative to alpha^2
    (sqrt(beta) >= alpha^2 / sqrt(2 pi) is sufficient in this formulation).
    As beta -> infinity, theta* -> lam: the run threshold is pinned down by the
    payoffs alone.
    """
    def eqs(v):
        th, x = v
        e1 = th - stats.norm.cdf(np.sqrt(beta) * (x - th))
        post_mean = (alpha * mu + beta * x) / (alpha + beta)
        e2 = lam - (1 - stats.norm.cdf(np.sqrt(alpha + beta) * (th - post_mean)))
        return [e1, e2]
    th, x = optimize.fsolve(eqs, [lam, lam])
    return dict(theta_star=float(th), x_star=float(x),
                unique=bool(np.sqrt(beta) >= alpha ** 2 / np.sqrt(2 * np.pi)))


# ---------------------------------------------------------------------------
# Currency crises: Flood and Garber (1984)
# ---------------------------------------------------------------------------

def flood_garber(R0: float, mu: float, alpha: float, beta: float, S_bar: float, T_max: float | None = None,
                 n: int = 400) -> dict:
    """Timing of a speculative attack on a fixed exchange rate (Krugman, 1979; Flood and Garber, 1984).

    Money supply M = D + R (domestic credit plus reserves); domestic credit grows
    linearly, D_t = D_0 + mu t. Money demand is M_t = beta S_t - alpha dS_t/dt
    (prices follow the exchange rate, the foreign interest rate is zero). Under
    the peg, R_t = beta S_bar - D_t. The shadow floating rate with zero reserves
    is S~_t = (D_t + alpha mu / beta) / beta. The attack occurs when S~_T = S_bar:

        T = R0 / mu - alpha / beta,

    that is alpha / beta periods before reserves would have run out gradually.
    At T the remaining reserves, alpha mu / beta, are lost in one discrete jump.
    """
    D0 = beta * S_bar - R0
    T = R0 / mu - alpha / beta
    T_max = T_max or 1.5 * R0 / mu
    t = np.linspace(0, T_max, n)
    D = D0 + mu * t
    shadow = (D + alpha * mu / beta) / beta
    reserves = np.where(t < T, beta * S_bar - D, 0.0)
    rate = np.where(t < T, S_bar, shadow)
    return dict(T=T, jump=alpha * mu / beta,
                path=pd.DataFrame({"t": t, "domestic_credit": D, "reserves": reserves,
                                   "shadow_rate": shadow, "exchange_rate": rate}))


# ---------------------------------------------------------------------------
# Public debt dynamics
# ---------------------------------------------------------------------------

def debt_path(b0: float, r, g, pb, years: int) -> pd.Series:
    """Debt-to-GDP path b_{t+1} = b_t (1 + r) / (1 + g) - pb_{t+1}.

    ``r`` is the effective nominal interest rate, ``g`` nominal GDP growth and
    ``pb`` the primary balance (surplus positive), all as decimals; each may be
    a scalar or a sequence of length ``years``.
    """
    r, g, pb = (np.broadcast_to(np.asarray(v, float), (years,)) for v in (r, g, pb))
    b = [b0]
    for t in range(years):
        b.append(b[-1] * (1 + r[t]) / (1 + g[t]) - pb[t])
    return pd.Series(b, index=range(years + 1), name="debt")


def stabilizing_primary_balance(b: float, r: float, g: float) -> float:
    """Primary balance (share of GDP) that keeps the debt ratio constant: b (r - g) / (1 + g)."""
    return b * (r - g) / (1 + g)


# ---------------------------------------------------------------------------
# Interbank contagion: Eisenberg and Noe (2001)
# ---------------------------------------------------------------------------

def eisenberg_noe(L, e, tol: float = 1e-12, max_iter: int = 10_000) -> dict:
    """Clearing payment vector of Eisenberg and Noe (2001).

    ``L[i, j]`` is the nominal amount bank i owes bank j; ``e`` holds external
    (non-interbank) assets. Each bank pays p_i = min(pbar_i, e_i + sum_j Pi_ji p_j),
    where pbar_i is its total interbank obligation and Pi the relative-liability
    matrix. The greatest clearing vector is found by iterating from p = pbar
    (which, by Tarski's theorem, converges monotonically; this is equivalent to
    the fictitious default algorithm).
    """
    L = np.asarray(L, float)
    e = np.asarray(e, float)
    pbar = L.sum(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        Pi = np.where(pbar[:, None] > 0, L / pbar[:, None], 0.0)
    p = pbar.copy()
    for _ in range(max_iter):
        new = np.minimum(pbar, np.maximum(0.0, e + Pi.T @ p))
        if np.max(np.abs(new - p)) < tol:
            p = new
            break
        p = new
    equity = e + Pi.T @ p - p
    return dict(payments=p, default=p < pbar - 1e-9, recovery=np.divide(p, pbar, out=np.ones_like(p), where=pbar > 0),
                equity=equity)


# ---------------------------------------------------------------------------
# Algorithmic stablecoin: a stylised Terra/Luna death spiral
# ---------------------------------------------------------------------------

def stablecoin_spiral(supply0: float, cap0: float, shock: float, days: int = 20,
                      run_sensitivity: float = 0.25, price_impact: float = 0.6,
                      base_redemption: float = 0.0) -> pd.DataFrame:
    """Stylised dynamics of an algorithmic stablecoin redeemable for a volatile governance token.

    Each day a share q_t of the stablecoin supply S_t is redeemed for newly minted
    governance tokens worth $1 per coin, which the redeemers sell. Redemptions
    increase as the coverage ratio K_t = V_t / S_t (market value of the
    governance token over stablecoin supply) falls:
        q_t = base + run_sensitivity * max(0, 1 - K_t).
    Selling minted tokens depresses their value with elasticity ``price_impact``
    per dollar sold relative to market value:
        V_{t+1} = V_t * (1 - price_impact * q_t S_t / V_t)_+ .
    ``shock`` is the initial fall in V (a share). The model is a teaching device,
    not a calibration: it shows that the feedback between redemptions and the
    token's value produces a threshold, below which coverage collapses.
    """
    S, V = supply0, cap0 * (1 - shock)
    rows = []
    for t in range(days + 1):
        K = V / S if S > 0 else np.inf
        q = min(1.0, base_redemption + run_sensitivity * max(0.0, 1 - K))
        rows.append(dict(day=t, supply=S, token_value=V, coverage=K, redemption_share=q))
        redeemed = q * S
        V = V * max(0.0, 1 - price_impact * redeemed / V) if V > 0 else 0.0
        S = S - redeemed
    return pd.DataFrame(rows).set_index("day")


# ---------------------------------------------------------------------------
# Structured credit: the Vasicek one-factor model and tranches
# ---------------------------------------------------------------------------

_GH_X, _GH_W = np.polynomial.hermite_e.hermegauss(201)
_GH_W = _GH_W / _GH_W.sum()          # weights of a standard normal expectation


def vasicek_pool_loss(z, pd_: float, rho: float, lgd: float = 0.5):
    """Loss rate of a large homogeneous loan pool given the common factor z (Vasicek, 2002).

    Each loan defaults when sqrt(rho) z + sqrt(1 - rho) e < Phi^-1(pd_); in a large
    pool the default rate given z is Phi((Phi^-1(pd_) - sqrt(rho) z) / sqrt(1 - rho)).
    """
    k = stats.norm.ppf(pd_)
    return lgd * stats.norm.cdf((k - np.sqrt(rho) * np.asarray(z)) / np.sqrt(1 - rho))


def tranche_loss(pool_loss, attach: float, detach: float):
    """Loss of a tranche [attach, detach] as a share of its notional, given the pool loss rate."""
    return np.clip((np.asarray(pool_loss) - attach) / (detach - attach), 0.0, 1.0)


def tranche_stats(pd_: float, rho: float, attach: float, detach: float, lgd: float = 0.5) -> dict:
    """Expected loss and probability of any loss of a tranche in the large-pool Vasicek model."""
    L = vasicek_pool_loss(_GH_X, pd_, rho, lgd)
    tl = tranche_loss(L, attach, detach)
    # P(L > attach) in closed form: L > a  <=>  z < z*(a)
    if attach >= lgd:
        p_hit = 0.0
    elif attach <= 0:
        p_hit = 1.0
    else:
        zstar = (stats.norm.ppf(pd_) - np.sqrt(1 - rho) * stats.norm.ppf(attach / lgd)) / np.sqrt(rho)
        p_hit = float(stats.norm.cdf(zstar))
    return dict(expected_loss=float(np.sum(_GH_W * tl)), p_hit=p_hit)
