"""Frontier lab — statistics (numpy only, no new dependency).

Metrics of a trade list, HAC t-statistic, probabilistic and deflated Sharpe ratio (Bailey & López de Prado 2014),
stationary bootstrap (Politis & Romano 1994) and White's Reality Check (2000). Everything here measures a
SIMULATION: none of these numbers is a promise of return.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

EULER_GAMMA = 0.5772156649015329
TRADING_DAYS = 252


def norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def norm_ppf(p: float) -> float:
    """Inverse normal CDF (Acklam's rational approximation, |error| < 1.2e-9)."""
    if not 0.0 < p < 1.0:
        raise ValueError("p must be in (0, 1)")
    a = (-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02, 1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00)
    b = (-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02, 6.680131188771972e+01, -1.328068155288572e+01)
    c = (-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00, -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00)
    d = (7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00, 3.754408661907416e+00)
    lo, hi = 0.02425, 1 - 0.02425
    if p < lo:
        q = math.sqrt(-2 * math.log(p))
        return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1)
    if p > hi:
        q = math.sqrt(-2 * math.log(1 - p))
        return -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1)
    q = p - 0.5
    r = q * q
    return (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1)


def nw_tstat(x, lags: int | None = None) -> float:
    """t-statistic of the mean with a Newey-West (Bartlett) long-run variance. 0.0 when it cannot be computed."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    if n < 20:
        return 0.0
    e = x - x.mean()
    if lags is None:
        lags = int(math.floor(4.0 * (n / 100.0) ** (2.0 / 9.0)))
    v = float(e @ e) / n
    for k in range(1, min(lags, n - 1) + 1):
        v += 2.0 * (1.0 - k / (lags + 1.0)) * float(e[k:] @ e[:-k]) / n
    return float(x.mean() / math.sqrt(v / n)) if v > 0 else 0.0


def sharpe(x) -> float:
    """Per-observation Sharpe ratio (not annualised)."""
    x = np.asarray(x, dtype=float)
    s = x.std(ddof=1) if len(x) > 1 else 0.0
    return float(x.mean() / s) if s > 0 else 0.0


def psr(sr: float, n: int, skew: float, kurt: float, sr_star: float = 0.0) -> float:
    """Probabilistic Sharpe ratio: P(true SR > sr_star). `kurt` is the plain (non-excess) kurtosis."""
    den = 1.0 - skew * sr + (kurt - 1.0) / 4.0 * sr * sr
    if n < 3 or den <= 0:
        return 0.0
    return norm_cdf((sr - sr_star) * math.sqrt(n - 1.0) / math.sqrt(den))


def expected_max_sharpe(var_sr: float, n_trials: int) -> float:
    """Expected maximum per-observation Sharpe among `n_trials` unskilled trials (False Strategy Theorem)."""
    if n_trials < 2 or var_sr <= 0:
        return 0.0
    return math.sqrt(var_sr) * ((1.0 - EULER_GAMMA) * norm_ppf(1.0 - 1.0 / n_trials) + EULER_GAMMA * norm_ppf(1.0 - 1.0 / (n_trials * math.e)))


def deflated_sharpe(x, var_sr_trials: float, n_trials: int) -> float:
    """DSR = PSR against the Sharpe an unskilled researcher would reach after `n_trials` attempts."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    if n < 20 or x.std(ddof=1) == 0:
        return 0.0
    z = (x - x.mean()) / x.std(ddof=0)
    return psr(sharpe(x), n, float((z ** 3).mean()), float((z ** 4).mean()), expected_max_sharpe(var_sr_trials, n_trials))


def stationary_bootstrap_indices(n: int, n_boot: int, mean_block: float, rng: np.random.Generator) -> np.ndarray:
    """(n_boot, n) index matrix of the stationary bootstrap: blocks of geometric length, wrapped around."""
    restart = rng.random((n_boot, n)) < 1.0 / mean_block
    restart[:, 0] = True
    starts = rng.integers(0, n, size=(n_boot, n))
    idx = np.empty((n_boot, n), dtype=np.int64)
    cur = starts[:, 0].copy()
    for t in range(n):
        cur = np.where(restart[:, t], starts[:, t], (cur + 1) % n)
        idx[:, t] = cur
    return idx


def reality_check(returns: np.ndarray, n_boot: int = 1000, mean_block: float = 10.0, seed: int = 20261112) -> float:
    """White's Reality Check p-value for 'the best of K strategies has no positive mean'. `returns` is (T, K)."""
    r = np.asarray(returns, dtype=float)
    if r.ndim != 2 or r.shape[0] < 20 or r.shape[1] < 1:
        return 1.0
    t = r.shape[0]
    mu = r.mean(axis=0)
    stat = math.sqrt(t) * float(mu.max())
    centred = r - mu
    idx = stationary_bootstrap_indices(t, n_boot, mean_block, np.random.default_rng(seed))
    worst = np.empty(n_boot)
    for b in range(n_boot):
        worst[b] = math.sqrt(t) * float(centred[idx[b]].mean(axis=0).max())
    return float((worst >= stat).mean())


def daily_returns(trades: pd.DataFrame, calendar: pd.DatetimeIndex, risk_frac: float) -> pd.Series:
    """Return on (non-compounded) capital per calendar day, booked at the exit of each trade."""
    out = pd.Series(0.0, index=calendar)
    if len(trades):
        by_day = (trades["r"] * risk_frac).groupby(trades["exit_ts"].dt.normalize()).sum()
        out = out.add(by_day.reindex(calendar, fill_value=0.0), fill_value=0.0)
    return out


def max_drawdown(daily: pd.Series) -> float:
    cum = daily.cumsum().to_numpy()
    if len(cum) == 0:
        return 0.0
    return float((np.maximum.accumulate(np.maximum(cum, 0.0)) - cum).max())


def metrics(daily: pd.Series, trades: pd.DataFrame | None = None, periods: int = TRADING_DAYS) -> dict:
    """Summary of a daily return series (fractions of capital) and, when given, of its trades (R multiples)."""
    x = daily.to_numpy(dtype=float)
    years = daily.groupby(daily.index.year).sum()
    half = len(x) // 2
    down = x[x < 0]
    out = {
        "days": int(len(x)),
        "net_pct": round(float(x.sum()) * 100.0, 4),
        "t_nw": round(nw_tstat(x), 3),
        "sharpe_ann": round(sharpe(x) * math.sqrt(periods), 3),
        "sortino_ann": round(float(x.mean() / down.std(ddof=1) * math.sqrt(periods)), 3) if len(down) > 1 and down.std(ddof=1) > 0 else 0.0,
        "max_dd_pct": round(max_drawdown(daily) * 100.0, 4),
        "worst_day_pct": round(float(x.min()) * 100.0, 4) if len(x) else 0.0,
        "years_positive": int((years > 0).sum()),
        "years": int(len(years)),
        "by_year_pct": {str(k): round(float(v) * 100.0, 3) for k, v in years.items()},
        "first_half_pct": round(float(x[:half].sum()) * 100.0, 4),
        "second_half_pct": round(float(x[half:].sum()) * 100.0, 4),
    }
    if trades is not None:
        r = trades["r"].to_numpy(dtype=float) if len(trades) else np.array([])
        gains, losses = r[r > 0].sum(), -r[r < 0].sum()
        out.update({
            "trades": int(len(r)),
            "mean_r": round(float(r.mean()), 5) if len(r) else 0.0,
            "win_rate": round(float((r > 0).mean()), 4) if len(r) else 0.0,
            "profit_factor": round(float(gains / losses), 4) if losses > 0 else None,
            "exits": {str(k): int(v) for k, v in trades["reason"].value_counts().items()} if len(trades) else {},
        })
    return out
