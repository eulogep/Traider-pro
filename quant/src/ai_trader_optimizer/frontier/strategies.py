"""Frontier lab — strategy families. Each one turns bars into INTENTS (see sim.py) and is a hypothesis to refute.

Clock. Sessions are measured in NEW YORK time, obtained by time-zone conversion from the server clock, so that the
weeks when the US and Europe change clocks on different days need no special case. A "session day" runs from the
18:00 New York reopening to the 17:00 close; `sess_min` counts minutes since 18:00:
    0 = 18:00 reopening      540 = 03:00 (London morning)     860 = 08:20 (COMEX)     930 = 09:30 (US equities)
    960 = 10:00              1170 = 13:30 (COMEX settlement)   1380 = 17:00 (daily break)

No look-ahead. A decision taken on the close of the M1 bar opened at t carries t_decision = t + 1 minute; the
simulator enters at the open of the first bar at or after it. Daily quantities (ATR, previous close, previous
session levels) only use session days that are over.
"""

from __future__ import annotations

from itertools import product

import numpy as np
import pandas as pd

from .sim import empty_intents

DAY_KEY = 2000  # more than the minutes of a session day
ONE_MIN = np.timedelta64(1, "m")


class Ctx:
    """Bars plus the session calendar and the per-day quantities every family needs. Built once per dataset role."""

    def __init__(self, bars: pd.DataFrame, tz: str, atr_days: int = 14, base_minutes: int = 1):
        self.bars = bars
        self.base = base_minutes
        idx = bars.index
        aware = idx.tz_localize(tz, ambiguous="NaT", nonexistent="NaT")
        if aware.isna().any():
            raise ValueError("horodatage serveur ambigu pendant une séance : conversion de fuseau impossible")
        shifted = aware.tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=6)
        self.ts = idx.to_numpy()
        day_label = shifted.normalize()
        # Minutes REALLY elapsed since the 18:00 New York reopening of the session day. On the two days a year when New
        # York changes its clock inside a 24/7 session, the wall clock repeats or skips an hour: elapsed time does not,
        # so a session minute never points before the bar that carries it (independent audit, finding 7).
        start = (day_label - pd.Timedelta(hours=6)).tz_localize("America/New_York").tz_convert("UTC")
        self.sess_min = ((aware.tz_convert("UTC") - start) // pd.Timedelta(minutes=1)).to_numpy(np.int64)
        day = day_label.to_numpy()
        self.day_start = np.flatnonzero(np.r_[True, day[1:] != day[:-1]])
        self.day_end = np.r_[self.day_start[1:], len(idx)]
        self.days = day[self.day_start]
        self.n_days = len(self.days)
        code = np.repeat(np.arange(self.n_days), self.day_end - self.day_start)
        self.key = code * DAY_KEY + self.sess_min
        if len(self.key) > 1 and not (np.diff(self.key) > 0).all():
            raise ValueError("minutes de séance non croissantes : le calendrier ne peut pas être construit sans risque de fuite")
        self.o, self.h, self.lo, self.c = (bars[k].to_numpy() for k in ("open", "high", "low", "close"))
        self.day_high = np.maximum.reduceat(self.h, self.day_start)
        self.day_low = np.minimum.reduceat(self.lo, self.day_start)
        self.day_close = self.c[self.day_end - 1]
        prev_close = np.r_[np.nan, self.day_close[:-1]]
        tr = np.fmax(self.day_high - self.day_low, np.fmax(np.abs(self.day_high - prev_close), np.abs(self.day_low - prev_close)))
        self.atr = pd.Series(tr).rolling(atr_days).mean().shift(1).to_numpy()  # known at the start of the day
        self.prev_close = prev_close
        self._cache: dict = {}

    # ---- positions in the session ----
    def idx_at(self, minute: int) -> np.ndarray:
        """Per day: index of the first bar at or after `minute`, or -1 when the day has none."""
        k = ("i", minute)
        if k not in self._cache:
            i = np.searchsorted(self.key, np.arange(self.n_days) * DAY_KEY + minute, side="left")
            self._cache[k] = np.where(i < self.day_end, i, -1)
        return self._cache[k]

    def price_before(self, minute: int) -> np.ndarray:
        """Per day: last close known strictly before `minute` (NaN when the day has not started)."""
        k = ("p", minute)
        if k not in self._cache:
            i = np.searchsorted(self.key, np.arange(self.n_days) * DAY_KEY + minute, side="left") - 1
            self._cache[k] = np.where(i >= self.day_start, self.c[np.maximum(i, 0)], np.nan)
        return self._cache[k]

    def time_at(self, d: int, minute: int) -> np.datetime64:
        """Server time of a session minute of day `d`, whether or not a bar exists there."""
        s = self.day_start[d]
        return self.ts[s] + (minute - int(self.sess_min[s])) * ONE_MIN

    def window_range(self, start: int, end: int) -> tuple[np.ndarray, np.ndarray]:
        """Per day: high and low of the bars in [start, end) session minutes (NaN when empty)."""
        k = ("w", start, end)
        if k not in self._cache:
            a = np.searchsorted(self.key, np.arange(self.n_days) * DAY_KEY + start, side="left")
            b = np.searchsorted(self.key, np.arange(self.n_days) * DAY_KEY + end, side="left")
            hi, lo = np.full(self.n_days, np.nan), np.full(self.n_days, np.nan)
            for d in np.flatnonzero(b > a):
                hi[d], lo[d] = self.h[a[d]:b[d]].max(), self.lo[a[d]:b[d]].min()
            self._cache[k] = (hi, lo)
        return self._cache[k]


def _frame(rows: list[tuple]) -> pd.DataFrame:
    if not rows:
        return empty_intents()
    out = pd.DataFrame(rows, columns=["t_decision", "side", "stop", "target", "t_expiry"])
    out["t_decision"], out["t_expiry"] = pd.to_datetime(out["t_decision"]), pd.to_datetime(out["t_expiry"])
    return out


def _blocks(ctx: Ctx, a: int, b: int, start_min: int, bar_min: int):
    """Bars [a, b) grouped in blocks of `bar_min` session minutes: (high, low, close, index of the last M1 bar)."""
    block = (ctx.sess_min[a:b] - start_min) // bar_min
    first = np.flatnonzero(np.r_[True, block[1:] != block[:-1]])
    last = np.r_[first[1:], b - a] - 1
    return np.maximum.reduceat(ctx.h[a:b], first), np.minimum.reduceat(ctx.lo[a:b], first), ctx.c[a:b][last], a + last


# ---------------------------------------------------------------- families
def orb(ctx: Ctx, *, open_min: int, range_min: int, bar_min: int, stop_mode: str, target_r: float, exit_min: int) -> pd.DataFrame:
    """Opening-range breakout: first `bar_min` close outside the range of the first `range_min` minutes of a session."""
    a_all, b_all, x_all = ctx.idx_at(open_min), ctx.idx_at(open_min + range_min), ctx.idx_at(exit_min - 30)
    hi_all, lo_all = ctx.window_range(open_min, open_min + range_min)
    rows = []
    for d in range(ctx.n_days):
        a, b, x, atr = a_all[d], b_all[d], x_all[d], ctx.atr[d]
        if a < 0 or b < 0 or x <= b or not np.isfinite(atr) or not hi_all[d] > lo_all[d]:
            continue
        hi, lo = hi_all[d], lo_all[d]
        _, _, close, last = _blocks(ctx, b, x, open_min + range_min, bar_min)
        full = (ctx.sess_min[last] - (open_min + range_min)) % bar_min == bar_min - ctx.base  # the block really closed on its last base bar
        out = np.flatnonzero(full & ((close > hi) | (close < lo)))
        if not len(out):
            continue
        q, px = last[out[0]], close[out[0]]
        side = 1 if px > hi else -1
        if stop_mode == "range":
            stop = px - lo if side > 0 else hi - px
        elif stop_mode == "half":
            stop = abs(px - (hi + lo) / 2.0)
        else:
            stop = float(stop_mode) * atr
        stop = max(stop, 0.05 * atr)
        rows.append((ctx.ts[q] + ctx.base * ONE_MIN, side, stop, target_r * stop if target_r > 0 else np.inf, ctx.time_at(d, exit_min)))
    return _frame(rows)


SWEEP_REFS = {"ny_late_2": (1260, 1380, -1), "ny_late_3": (1200, 1380, -1), "ny_late_4": (1140, 1380, -1), "prev_day": (0, 1380, -1),
              "asia": (0, 540, 0), "london": (540, 860, 0)}


def sweep(ctx: Ctx, *, ref: str, trig_start: int, trig_end: int, bar_min: int, mode: str, stop_k: float, target_r: float, exit_min: int) -> pd.DataFrame:
    """Fade the first sweep of a reference high or low: sell after the high is taken, buy after the low is taken.

    `mode` 'immediate' fades the first block that exceeds a level; 'confirm' needs that block to close back inside.
    A block that takes both levels, or a day whose first sweep is not tradable, gives no trade.
    """
    r0, r1, shift = SWEEP_REFS[ref]
    hi_all, lo_all = ctx.window_range(r0, r1)
    if shift:
        hi_all, lo_all = np.r_[np.nan, hi_all[:-1]], np.r_[np.nan, lo_all[:-1]]
    a_all, b_all = ctx.idx_at(trig_start), ctx.idx_at(trig_end)
    rows = []
    for d in range(ctx.n_days):
        a, b, atr, hi, lo = a_all[d], b_all[d], ctx.atr[d], hi_all[d], lo_all[d]
        if b < 0:
            b = ctx.day_end[d]
        if a < 0 or b <= a or not np.isfinite(atr) or not np.isfinite(hi) or not hi > lo:
            continue
        bh, bl, bc, last = _blocks(ctx, a, b, trig_start, bar_min)
        up, down = bh > hi, bl < lo
        touched = np.flatnonzero(up | down)
        if not len(touched):
            continue
        if mode == "immediate":
            k = touched[0]
            if up[k] and down[k]:
                continue
            side = -1 if up[k] else 1
        else:
            first_up = np.flatnonzero(up)[0] if up.any() else len(up)
            first_down = np.flatnonzero(down)[0] if down.any() else len(down)
            if first_up == first_down:
                continue
            side = -1 if first_up < first_down else 1
            other = first_down if side < 0 else first_up
            ok = (up & (bc < hi)) if side < 0 else (down & (bc > lo))
            ok[other:] = False  # the opposite level was taken first: the idea of the day is void
            pick = np.flatnonzero(ok)
            if not len(pick):
                continue
            k = pick[0]
        stop = stop_k * atr
        t_dec, t_exp = ctx.ts[last[k]] + ctx.base * ONE_MIN, ctx.time_at(d, exit_min)
        if t_exp > t_dec:
            rows.append((t_dec, side, stop, target_r * stop if target_r > 0 else np.inf, t_exp))
    return _frame(rows)


def imom(ctx: Ctx, *, ref_min: int, sig_min: int, entry_min: int, exit_min: int, direction: int, threshold: float, stop_k: float) -> pd.DataFrame:
    """Intraday momentum (direction=+1) or reversal (-1): the move from `ref_min` (-1 = previous close) to `sig_min`
    decides the side of a trade held from `entry_min` to `exit_min`, when it exceeds `threshold` daily ATRs."""
    start = ctx.prev_close if ref_min < 0 else ctx.price_before(ref_min + 1)
    move = ctx.price_before(sig_min) - start
    rows = []
    for d in range(ctx.n_days):
        atr = ctx.atr[d]
        if not np.isfinite(atr) or not np.isfinite(move[d]) or abs(move[d]) <= threshold * atr or move[d] == 0:
            continue
        side = int(np.sign(move[d])) * direction
        rows.append((ctx.time_at(d, entry_min), side, stop_k * atr, np.inf, ctx.time_at(d, exit_min)))
    return _frame(rows)


def tod(ctx: Ctx, *, window: list[int], side: int, stop_k: float, weekday: int = -1) -> pd.DataFrame:
    """Time-of-day drift: hold one side over a fixed session window [start, end), every day (or one weekday, 0 = Monday)."""
    start_min, end_min = window
    rows = []
    wd = (pd.DatetimeIndex(ctx.days).dayofweek).to_numpy()
    for d in range(ctx.n_days):
        if np.isfinite(ctx.atr[d]) and (weekday < 0 or wd[d] == weekday):
            rows.append((ctx.time_at(d, start_min), side, stop_k * ctx.atr[d], np.inf, ctx.time_at(d, end_min)))
    return _frame(rows)


def noise(ctx: Ctx, *, open_min: int, exit_min: int, step_min: int, lookback: int, band: float, stop_k: float) -> pd.DataFrame:
    """Noise-band intraday momentum (after Zarattini, Aziz & Barbon 2024, adapted to a fixed stop): trade the first
    `step_min` check where price leaves the band 'usual absolute move from the session open at this time of day',
    averaged over the `lookback` previous days and scaled by `band`. One trade per day, closed at `exit_min`."""
    anchor = ctx.price_before(open_min + 1)
    checks = list(range(open_min + step_min, exit_min - step_min + 1, step_min))
    rows_by_day: dict[int, tuple] = {}
    for m in checks:
        px = ctx.price_before(m)
        usual = pd.Series(np.abs(px / anchor - 1.0)).rolling(lookback).mean().shift(1).to_numpy()
        upper = np.fmax(anchor, ctx.prev_close) * (1.0 + band * usual)
        lower = np.fmin(anchor, ctx.prev_close) * (1.0 - band * usual)
        for d in np.flatnonzero((px > upper) | (px < lower)):
            if d not in rows_by_day and np.isfinite(ctx.atr[d]):
                rows_by_day[d] = (ctx.time_at(d, m), 1 if px[d] > upper[d] else -1, stop_k * ctx.atr[d], np.inf, ctx.time_at(d, exit_min))
    return _frame([rows_by_day[d] for d in sorted(rows_by_day)])


def noise2(ctx: Ctx, *, open_min: int, exit_min: int, step_min: int, lookback: int, band: float, stop_k: float) -> pd.DataFrame:
    """Noise-band intraday momentum, as close to Zarattini, Aziz & Barbon (2024) as this simulator allows.

    Every `step_min` after the session open, the position is: long when price is above BOTH the upper noise boundary
    and the session VWAP, short when below both the lower boundary and the VWAP, flat otherwise. The boundaries are
    max(open, previous close) x (1 + sigma) and min(open, previous close) x (1 - sigma), sigma being the average
    absolute move from the open at that time of day over the `lookback` previous days. A run of identical signals is
    one trade, left when the signal changes (the paper's trailing stop on the boundary and the VWAP) or at `exit_min`.

    Adaptations, stated in the hypothesis file: the "session" is a clock window on assets that have no opening
    auction; volume is the tick count; size is normalised by a catastrophic stop of `stop_k` daily ATRs instead of
    the paper's volatility target.
    """
    first = ctx.idx_at(open_min)
    anchor = np.where((first >= 0) & (ctx.sess_min[np.maximum(first, 0)] < open_min + step_min), ctx.o[np.maximum(first, 0)], np.nan)
    typical = (ctx.h + ctx.lo + ctx.c) / 3.0
    vol = ctx.bars["tickvol"].to_numpy(dtype=float)
    cum_pv, cum_v = np.r_[0.0, np.cumsum(typical * vol)], np.r_[0.0, np.cumsum(vol)]
    checks = list(range(open_min + step_min, exit_min - step_min + 1, step_min))
    signal = np.zeros((len(checks), ctx.n_days), dtype=np.int64)
    for k, m in enumerate(checks):
        px = ctx.price_before(m)
        usual = pd.Series(np.abs(px / anchor - 1.0)).rolling(lookback).mean().shift(1).to_numpy()
        upper = np.fmax(anchor, ctx.prev_close) * (1.0 + band * usual)
        lower = np.fmin(anchor, ctx.prev_close) * (1.0 - band * usual)
        upto = np.searchsorted(ctx.key, np.arange(ctx.n_days) * DAY_KEY + m, side="left")     # bars strictly before the check
        start = np.maximum(first, 0)
        volume = cum_v[upto] - cum_v[start]
        with np.errstate(invalid="ignore", divide="ignore"):
            vwap = np.where((first >= 0) & (volume > 0), (cum_pv[upto] - cum_pv[start]) / volume, np.nan)
            signal[k] = np.where((px > upper) & (px > vwap), 1, np.where((px < lower) & (px < vwap), -1, 0))
    rows = []
    for d in np.flatnonzero(np.isfinite(ctx.atr) & (signal != 0).any(axis=0)):
        col, k = signal[:, d], 0
        while k < len(checks):
            if col[k] == 0:
                k += 1
                continue
            j = k + 1
            while j < len(checks) and col[j] == col[k]:
                j += 1
            leave = checks[j] if j < len(checks) else exit_min
            rows.append((ctx.time_at(d, checks[k]), int(col[k]), stop_k * ctx.atr[d], np.inf, ctx.time_at(d, leave)))
            k = j
    return _frame(rows)


def _rsi(close: np.ndarray, n: int) -> np.ndarray:
    delta = np.diff(close, prepend=close[0])
    up = pd.Series(np.maximum(delta, 0.0)).ewm(alpha=1.0 / n, adjust=False).mean().to_numpy()
    down = pd.Series(np.maximum(-delta, 0.0)).ewm(alpha=1.0 / n, adjust=False).mean().to_numpy()
    return 100.0 - 100.0 / (1.0 + up / np.where(down == 0, 1e-12, down))


def meanrev(ctx: Ctx, *, bar_min: int, kind: str, level: float, trend: int, max_bars: int, stop_k: float) -> pd.DataFrame:
    """Short-term mean reversion on `bar_min` bars. kind='rsi2': buy RSI(2) < level, sell > 100-level, leave when it
    crosses 50. kind='boll': buy a close under the lower band (20, level), leave at the middle band.
    `trend` > 0 only trades in the direction of the SMA(`trend`) of the same bars."""
    b = ctx.bars.resample(f"{bar_min}min", label="left", closed="left").agg({"close": "last"}).dropna()
    close, t_close = b["close"].to_numpy(), (b.index + pd.Timedelta(minutes=bar_min)).to_numpy()
    if kind == "rsi2":
        x = _rsi(close, 2)
        buy, sell, exit_long, exit_short = x < level, x > 100.0 - level, x >= 50.0, x <= 50.0
    else:
        mid = pd.Series(close).rolling(20).mean().to_numpy()
        sd = pd.Series(close).rolling(20).std(ddof=0).to_numpy()
        buy, sell, exit_long, exit_short = close < mid - level * sd, close > mid + level * sd, close >= mid, close <= mid
    if trend > 0:
        sma = pd.Series(close).rolling(trend).mean().to_numpy()
        buy, sell = buy & (close > sma), sell & (close < sma)
    day_of = np.searchsorted(ctx.ts[ctx.day_start], t_close, side="right") - 1
    rows = []
    for i in np.flatnonzero(buy | sell):
        d = day_of[i]
        if d < 0 or not np.isfinite(ctx.atr[d]) or (buy[i] and sell[i]):
            continue
        ahead = (exit_long if buy[i] else exit_short)[i + 1:i + 1 + max_bars]
        j = i + 1 + (int(ahead.argmax()) if ahead.any() else len(ahead) - 1)
        if j <= i or j >= len(close):
            continue
        rows.append((t_close[i], 1 if buy[i] else -1, stop_k * ctx.atr[d], np.inf, t_close[j]))
    return _frame(rows)


FAMILIES = {"orb": orb, "sweep": sweep, "imom": imom, "tod": tod, "noise": noise, "noise2": noise2, "meanrev": meanrev}


def grid(spec: dict) -> list[dict]:
    """Every combination of a {parameter: [values]} grid, in a fixed order."""
    keys = list(spec)
    return [dict(zip(keys, combo, strict=True)) for combo in product(*(spec[k] for k in keys))]
