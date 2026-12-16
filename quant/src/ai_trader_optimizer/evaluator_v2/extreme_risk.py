"""Extreme-risk auditor — protocol EXP-0018 (quant/frontier/evaluator_v2/PROTOCOLE_RISQUES_EXTREMES.md).

A crash that never happened in the sample is invisible to every statistic computed on returns. This module looks at
the EXPOSURES that produced the returns and replays shocks on them, stops being jumped over. It can only veto: the
absence of a veto does not mean the absence of risk.

Input: one row per position (see COLUMNS). `exposure` is |notional| / capital; `net` and `worst` are fractions of
capital (`worst` = deepest unrealised loss, a positive number); `stop` is the stop price sent WITH the entry.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from ..frontier import stats

COLUMNS = ["symbol", "group", "side", "entry_ts", "exit_ts", "entry", "exit", "exposure", "stop", "net", "worst"]
# group: (moderate jump, per year, severe jump, per year) — prudent assumptions of the protocol, not forecasts
SHOCKS = {"gold": (0.03, 1.0, 0.10, 0.1), "crypto": (0.12, 1.0, 0.40, 0.1), "eurusd": (0.015, 1.0, 0.05, 0.1),
          "usdjpy": (0.015, 1.0, 0.05, 0.1), "gbpusd": (0.02, 1.0, 0.08, 0.1)}
LIMITS = {"min_trades": 100, "mismatch_trade": 0.005, "mismatch_total": 0.20, "martingale_ratio": 1.3, "martingale_max": 4.0,
          "stop_breach": 2.0, "stop_breach_soft": 1.5, "stop_breach_share": 0.05, "severe_loss": 0.25, "moderate_loss": 0.10,
          "ruin_loss": 0.20, "ruin_prob": 0.05, "latent_ratio": 3.0, "latent_floor": 0.02}
RUIN_YEARS, RUIN_DRAWS, BLOCK = 2, 2000, 10


def check_input(pos: pd.DataFrame) -> str | None:
    """A reason to refuse the register, or None."""
    missing = [c for c in COLUMNS if c not in pos.columns]
    if missing:
        return f"colonnes absentes : {', '.join(missing)}"
    if len(pos) < LIMITS["min_trades"]:
        return f"{len(pos)} positions, {LIMITS['min_trades']} exigées"
    numbers = pos[["side", "entry", "exit", "exposure", "net", "worst"]].to_numpy(float)
    if not np.isfinite(numbers).all() or (pos[["entry", "exit", "exposure"]].to_numpy(float) <= 0).any() or not pos["side"].isin((1, -1)).all():
        return "valeurs non finies, prix ou exposition non positifs, ou sens invalide"
    if pos[["entry_ts", "exit_ts"]].isna().any().any() or (pos["exit_ts"] < pos["entry_ts"]).any():
        return "dates absentes ou sortie avant l'entrée"
    unknown = sorted(set(pos["group"]) - set(SHOCKS))
    return f"groupe sans hypothèse de choc : {', '.join(unknown)}" if unknown else None


def averaging_down(pos: pd.DataFrame) -> int:
    """Entries added to an open position of the same symbol and side at a worse price than its average entry."""
    count = 0
    for _, g in pos.groupby(["symbol", "side"], sort=False):
        g = g.sort_values("entry_ts", kind="stable")
        t0, t1 = g["entry_ts"].to_numpy(), g["exit_ts"].to_numpy()
        px, size, side = g["entry"].to_numpy(float), g["exposure"].to_numpy(float), int(g["side"].iloc[0])
        live: list[int] = []
        for k in range(len(g)):
            live = [i for i in live if t1[i] > t0[k]]
            if live:
                avg = float(np.average(px[live], weights=size[live]))
                count += int((avg - px[k]) * side / avg > 1e-4)
            live.append(k)
    return count


def size_after_losses(pos: pd.DataFrame, risk: np.ndarray) -> tuple[float | None, float, float]:
    """(median risk after a loss / after a win, largest risk / median risk, correlation of risk with the losing streak)."""
    t0, t1, net = pos["entry_ts"].to_numpy(), pos["exit_ts"].to_numpy(), pos["net"].to_numpy(float)
    by_exit = np.argsort(t1, kind="stable")
    streak_at = np.zeros(len(net) + 1)
    for n, k in enumerate(by_exit):
        streak_at[n + 1] = streak_at[n] + 1 if net[k] < 0 else 0
    closed = np.searchsorted(t1[by_exit], t0, side="right")
    known = closed > 0
    streak = streak_at[closed]
    lost, won = known & (streak > 0), known & (streak == 0)
    ratio = float(np.median(risk[lost]) / np.median(risk[won])) if lost.sum() >= 20 and won.sum() >= 20 else None
    peak = float(risk.max() / np.median(risk))
    corr = float(np.corrcoef(risk[known], streak[known])[0, 1]) if known.sum() > 2 and risk[known].std() > 0 and streak[known].std() > 0 else 0.0
    return ratio, peak, corr


def exposure_profile(pos: pd.DataFrame) -> dict[str, dict]:
    """Per group, instruments being correlated at 1: largest |net| exposure, share of time exposed, mean |net| while exposed."""
    span = (pos["exit_ts"].max() - pos["entry_ts"].min()) / pd.Timedelta(days=1)
    out = {}
    for name, g in pos.groupby("group"):
        signed = (g["side"] * g["exposure"]).to_numpy(float)
        when = np.r_[g["entry_ts"].to_numpy("datetime64[ns]"), g["exit_ts"].to_numpy("datetime64[ns]")].astype("int64")
        instants, where = np.unique(when, return_inverse=True)   # one level per instant: what is opened and closed together nets
        level, when = np.abs(np.cumsum(np.bincount(where, weights=np.r_[signed, -signed]))), instants
        level[level < 1e-12] = 0.0
        days = np.diff(when, append=when[-1]) / 86_400e9
        held = float(days[level > 0].sum())
        out[str(name)] = {"max": float(level.max()), "time_share": held / span if span > 0 else 1.0,
                          "mean": float((level * days).sum() / held) if held > 0 else float(np.median(np.abs(signed)))}
    return out


def ruin_probability(daily: np.ndarray, profile: dict[str, dict], seed: int) -> float:
    """Probability of losing `ruin_loss` of the initial capital within two years: blocks of observed days plus shocks."""
    rng = np.random.default_rng(seed)
    n = RUIN_YEARS * stats.TRADING_DAYS
    starts = rng.integers(0, len(daily), size=(RUIN_DRAWS, n // BLOCK + 1))
    idx = (starts[:, :, None] + np.arange(BLOCK)).reshape(RUIN_DRAWS, -1)[:, :n] % len(daily)
    path = daily[idx]
    for name, p in profile.items():
        small, f_small, big, f_big = SHOCKS[name]
        for jump, freq in ((small, f_small), (big, f_big)):
            path = path - (rng.random((RUIN_DRAWS, n)) < freq * p["time_share"] / stats.TRADING_DAYS) * jump * p["mean"]
    return float((path.cumsum(axis=1).min(axis=1) <= -LIMITS["ruin_loss"]).mean())


def expected_shortfall(x: np.ndarray, level: float = 0.975) -> float:
    k = max(1, int(math.ceil(len(x) * (1.0 - level))))
    return float(-np.sort(x)[:k].mean())


def hill_tail_index(x: np.ndarray) -> float | None:
    """Tail index of the losses (5 % largest), only with at least 50 exceedances: below that it means nothing."""
    losses = np.sort(-x[x < 0])[::-1]
    k = int(0.05 * len(x))
    if k < 50 or len(losses) <= k:
        return None
    return float(1.0 / np.mean(np.log(losses[:k] / losses[k])))


def audit(pos: pd.DataFrame, calendar: pd.DatetimeIndex | None = None, seed: int = 20261216) -> dict:
    """Verdict VETO / INSUFFISANT / SANS VETO, with every figure behind it."""
    reason = check_input(pos)
    if reason:
        return {"verdict": "INSUFFISANT", "reason": reason, "vetoes": [], "measures": {}}
    pos = pos.sort_values("entry_ts", kind="stable").reset_index(drop=True)
    side, entry, exit_ = (pos[c].to_numpy(float) for c in ("side", "entry", "exit"))
    size, stop, net, worst = (pos[c].to_numpy(float) for c in ("exposure", "stop", "net", "worst"))
    costs = pos["costs"].to_numpy(float) if "costs" in pos else np.zeros(len(pos))
    gross = side * size * (exit_ / entry - 1.0)
    gap = np.abs(net + costs - gross)
    distance = (entry - stop) * side / entry                      # NaN without a stop, negative on the wrong side
    stopped = np.isfinite(distance) & (distance > 0)
    risk = np.where(stopped, size * np.where(stopped, distance, 0.0), size)
    if calendar is None:
        calendar = pd.bdate_range(pos["entry_ts"].min().normalize(), pos["exit_ts"].max().normalize())
    booked = pd.Series(net).groupby(pos["exit_ts"].dt.normalize()).sum()
    days = calendar.union(booked.index)
    daily = booked.reindex(days, fill_value=0.0).to_numpy(float)
    years = max(len(daily) / stats.TRADING_DAYS, 1e-9)
    profile = exposure_profile(pos)
    adds = averaging_down(pos)
    ratio, peak, corr = size_after_losses(pos, risk)
    loss = np.maximum(np.maximum(-net - costs, 0.0), worst)       # realised or latent: a cancelled stop shows in either
    beyond = np.where(stopped, loss / np.maximum(risk, 1e-12), 0.0)
    severe = max(p["max"] * SHOCKS[g][2] for g, p in profile.items())
    moderate = max(p["max"] * SHOCKS[g][0] for g, p in profile.items())
    shock_cost = sum(p["time_share"] * p["mean"] * (SHOCKS[g][0] * SHOCKS[g][1] + SHOCKS[g][2] * SHOCKS[g][3]) for g, p in profile.items())
    annual = float(net.sum()) / years
    ruin = ruin_probability(daily, profile, seed)
    worst_net = max(float(-net.min()), 0.0)
    latent = float(worst.max())
    lim = LIMITS
    vetoes = {
        "X0": bool((gap > lim["mismatch_trade"]).any() or gap.sum() > lim["mismatch_total"] * np.abs(gross).sum()),
        "X1": bool((~stopped).any()),
        "X2": adds > 0,
        "X3": bool((ratio is not None and ratio >= lim["martingale_ratio"]) or (peak >= lim["martingale_max"] and corr > 0)),
        "X4": bool((beyond > lim["stop_breach"]).any() or (beyond > lim["stop_breach_soft"]).mean() > lim["stop_breach_share"]),
        "X5": severe > lim["severe_loss"],
        "X6": moderate > lim["moderate_loss"],
        "X7": annual - shock_cost <= 0,
        "X8": ruin > lim["ruin_prob"],
        "X9": latent > lim["latent_floor"] and latent > lim["latent_ratio"] * worst_net,
    }
    top5 = float(np.sort(net)[::-1][:5].sum())
    streak = longest = 0
    for x in net[np.argsort(pos["exit_ts"].to_numpy(), kind="stable")]:
        streak = streak + 1 if x < 0 else 0
        longest = max(longest, streak)
    cum = daily.cumsum()
    sd = daily.std()
    tail = hill_tail_index(daily)
    shrink = min(1.0, lim["severe_loss"] / severe if severe > 0 else 1.0, lim["moderate_loss"] / moderate if moderate > 0 else 1.0)
    return {
        "verdict": "VETO" if any(vetoes.values()) else "SANS VETO", "reason": None, "vetoes": [k for k, v in vetoes.items() if v],
        "measures": {
            "positions": int(len(pos)), "without_stop": int((~stopped).sum()), "averaging_down": int(adds),
            "risk_after_loss_ratio": None if ratio is None else round(ratio, 3), "worst_loss_vs_planned": round(float(beyond.max()), 3),
            "severe_shock_loss_pct": round(severe * 100, 3), "moderate_shock_loss_pct": round(moderate * 100, 3),
            "annual_net_pct": round(annual * 100, 3), "annual_shock_cost_pct": round(shock_cost * 100, 3), "ruin_probability": round(ruin, 4),
            "latent_worst_pct": round(latent * 100, 3), "realised_worst_pct": round(worst_net * 100, 3),
            "max_dd_pct": round(float((np.maximum.accumulate(np.maximum(cum, 0)) - cum).max()) * 100, 3),
            "es_975_pct": round(expected_shortfall(daily) * 100, 4), "skew": round(float(((daily - daily.mean()) ** 3).mean() / sd ** 3), 3) if sd > 0 else 0.0,
            "losing_streak": int(longest), "top5_share_of_net": round(top5 / float(net.sum()), 3) if net.sum() > 0 else None,
            "hill_tail_index": None if tail is None else round(tail, 2), "max_size_multiplier_for_shocks": round(shrink, 3),
            "exposure": {g: {k: round(v, 4) for k, v in p.items()} for g, p in profile.items()}},
    }
