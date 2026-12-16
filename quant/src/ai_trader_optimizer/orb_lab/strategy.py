"""ORB Classic and its variants: bars → intents for the Frontier simulator. One entry at most per session day.

Sessions open at a LOCAL time (Tokyo 09:00, London 08:00, COMEX 08:20, US equities 09:30, crypto day 00:00 UTC), each in
its own time zone: daylight-saving weeks need no special case. Every entry has a stop; nothing is ever added to a position.

No look-ahead: a decision taken on a bar that opens at t is dated t + one bar, and fills at the next bar's open.
A "touch" entry is therefore up to one base bar later than a resting stop order would be: a prudent approximation.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from ..frontier.strategies import DAY_KEY, ONE_MIN, Ctx, _blocks, _frame

# session: (time zone, opening hour, minute, minutes from the opening to the forced exit)
SESSIONS = {
    "tokyo": ("Asia/Tokyo", 9, 0, 360),            # 15:00 Tokyo
    "london": ("Europe/London", 8, 0, 510),        # 16:30 London
    "comex": ("America/New_York", 8, 20, 310),     # 13:30 New York
    "us": ("America/New_York", 9, 30, 390),        # 16:00 New York
    "utc": ("UTC", 0, 0, 1200),                    # crypto day: 00:00 UTC → 20:00 UTC, inside one Frontier session day
}
LAST_ENTRY = 60            # no entry in the last hour before the forced exit
RETEST_WINDOW = 60         # minutes after the confirmed break during which the level may be retested
FLOOR_ATR = 0.05           # smallest stop, as in FH-01
RVOL_DAYS, TREND_DAYS, VOL_DAYS = 14, 20, 60


def session_minutes(ctx: Ctx, session: str) -> np.ndarray:
    """Per session day: elapsed minutes between the 18:00 New York reopening and the local opening of `session`."""
    tz, hour, minute, _ = SESSIONS[session]
    days = pd.DatetimeIndex(ctx.days)
    start = (days - pd.Timedelta(hours=6)).tz_localize("America/New_York").tz_convert("UTC")
    opening = (days + pd.Timedelta(hours=hour, minutes=minute)).tz_localize(tz).tz_convert("UTC")
    return ((opening - start) // pd.Timedelta(minutes=1)).to_numpy(np.int64)


def _index(ctx: Ctx, minutes: np.ndarray) -> np.ndarray:
    """Per day: index of the first bar at or after `minutes` (may equal the end of the day)."""
    i = np.searchsorted(ctx.key, np.arange(ctx.n_days) * DAY_KEY + minutes, side="left")
    return np.minimum(i, ctx.day_end)


def relative_volume(volume: np.ndarray, days: int = RVOL_DAYS) -> np.ndarray:
    """Opening-range tick volume divided by its mean over the `days` PREVIOUS sessions (Zarattini, Barbon & Aziz 2024)."""
    past = pd.Series(volume).rolling(days, min_periods=days).mean().shift(1).to_numpy()
    return np.where(past > 0, volume / np.where(past > 0, past, 1.0), np.nan)


def orb(ctx: Ctx, *, session: str, range_min: int, entry: str, direction: str, stop: str, target_r: float, rvol: float, trend: int, vwap: int, vol: int) -> pd.DataFrame:
    """entry: touch | close5 | retest — direction: both | candle — stop: range | ATR fraction — filters: 0 = off."""
    opening, hold = session_minutes(ctx, session), SESSIONS[session][3]
    a_all, b_all, x_all = _index(ctx, opening), _index(ctx, opening + range_min), _index(ctx, opening + hold - LAST_ENTRY)
    tick = ctx.bars["tickvol"].to_numpy(float)
    cum = np.r_[0.0, np.cumsum(tick)]
    relative = relative_volume(cum[b_all] - cum[a_all])
    ma = pd.Series(ctx.day_close).rolling(TREND_DAYS).mean().shift(1).to_numpy()
    atr_ref = pd.Series(ctx.atr).rolling(VOL_DAYS).median().to_numpy()             # ATR of day d is already known at its start
    typical = (ctx.h + ctx.lo + ctx.c) / 3.0
    rows = []
    for d in range(ctx.n_days):
        a, b, x, atr = int(a_all[d]), int(b_all[d]), int(x_all[d]), ctx.atr[d]
        expected = range_min / ctx.base
        if b - a < 0.5 * expected or x <= b or not np.isfinite(atr) or ctx.sess_min[a] - opening[d] >= range_min:
            continue                                                               # market closed or range mostly missing
        hi, lo = ctx.h[a:b].max(), ctx.lo[a:b].min()
        if not hi > lo:
            continue
        if rvol and not relative[d] >= rvol:
            continue
        if vol and not atr > atr_ref[d]:
            continue
        candle = int(np.sign(ctx.c[b - 1] - ctx.o[a]))
        q, side = _entry(ctx, b, x, int(opening[d]) + range_min, hi, lo, entry, candle if direction == "candle" else None)
        if q < 0:
            continue
        px = ctx.c[q]
        if trend and not (ctx.prev_close[d] - ma[d]) * side > 0:
            continue
        if vwap:
            w = tick[a:q + 1]
            if not (px - float(typical[a:q + 1] @ w) / max(w.sum(), 1e-9)) * side > 0:
                continue
        distance = (px - lo if side > 0 else hi - px) if stop == "range" else float(stop) * atr
        distance = max(distance, FLOOR_ATR * atr)
        rows.append((ctx.ts[q] + ctx.base * ONE_MIN, side, distance, target_r * distance if target_r > 0 else np.inf, ctx.time_at(d, int(opening[d]) + hold)))
    return _frame(rows)


def _entry(ctx: Ctx, b: int, x: int, start: int, hi: float, lo: float, mode: str, only: int | None) -> tuple[int, int]:
    """(index of the bar on whose close the decision is taken, side), or (-1, 0). `only`: the single side allowed."""
    if only == 0:
        return -1, 0
    if mode == "touch":
        up, down = ctx.h[b:x] > hi, ctx.lo[b:x] < lo
        up, down = (up, np.zeros_like(up)) if only == 1 else (np.zeros_like(down), down) if only == -1 else (up, down)
        hit = np.flatnonzero(up | down)
        if not len(hit) or (up[hit[0]] and down[hit[0]]):                          # both edges in one bar: the order is unknown, no trade
            return -1, 0
        return b + int(hit[0]), 1 if up[hit[0]] else -1
    high, low, close, last = _blocks(ctx, b, x, start, 5)
    full = (ctx.sess_min[last] - start) % 5 == 5 - ctx.base
    up, down = full & (close > hi), full & (close < lo)
    out = np.flatnonzero(up if only == 1 else down if only == -1 else up | down)
    if not len(out):
        return -1, 0
    k = int(out[0])
    side = 1 if close[k] > hi else -1
    if mode == "close5":
        return int(last[k]), side
    level = hi if side > 0 else lo
    for j in range(k + 1, len(close)):
        if ctx.sess_min[last[j]] - ctx.sess_min[last[k]] > RETEST_WINDOW:
            break
        touched = low[j] <= level if side > 0 else high[j] >= level
        if full[j] and touched and (close[j] - level) * side > 0:
            return int(last[j]), side
    return -1, 0


# ---------------------------------------------------------------- scheduled news
def releases(calendar: dict, server_tz: str, shift_days: int = 0) -> np.ndarray:
    """Server-clock times of the scheduled releases; `shift_days` builds the placebo calendar (real dates removed)."""
    real = pd.DatetimeIndex([pd.Timestamp(f"{e['date']} {e['time']}") for e in calendar["events"]])
    when = real + pd.Timedelta(days=shift_days)
    if shift_days:
        when = when[~when.normalize().isin(real.normalize())]
    return np.sort(when.tz_localize(calendar["timezone"]).tz_convert(server_tz).tz_localize(None).to_numpy("datetime64[ns]"))


def exposed_to_release(intents: pd.DataFrame, when: np.ndarray, quiet_min: int = 60) -> np.ndarray:
    """True when a release falls between `quiet_min` minutes before the decision and the forced exit of the trade."""
    lo = intents["t_decision"].to_numpy("datetime64[ns]") - np.timedelta64(quiet_min, "m")
    hi = intents["t_expiry"].to_numpy("datetime64[ns]")
    return np.searchsorted(when, hi, side="right") > np.searchsorted(when, lo, side="left")
