"""Frontier — tick-by-tick replay of ATO_Frontier_EA's reference run, and its comparison with the Strategy Tester.

The MQL5 robot and this replay receive EXACTLY the same quote stream (mt5/frontier_tester.py `quotes`): every
difference found is therefore an implementation difference, not a data difference. The replay uses the Python
specification of the risk engine (`risk.RiskEngine`) and reproduces the robot's order of operations:

    on each quote: the broker executes the stops resting at it (gaps included), then the robot
      1. notes positions that disappeared (consecutive losses),
      2. marks the equity (daily loss, drawdown; a new server day resets the day's starting equity),
      3. closes everything if a limit says so,
      4. on the first quote of a new H1 bar, evaluates the reference strategy on the CLOSED bars and submits.

The server day starts at its FIRST QUOTE, in the robot (since 0.2.0) and here: the day's starting equity is the equity
at that quote. Before the fix of 2026-11-19 the robot could start the day on its timer; the tester fires no timer while
the market is closed, a live terminal does. `timer_day_start=True` reproduces the old rule, for the record.

This is a technical check of the plumbing. The reference strategy has no demonstrated edge (EXP-0007 rejected).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

import numpy as np

from .risk import Account, Position, Proposal, Quote, RiskEngine, RiskLimits, SymbolSpec

EPOCH = datetime(1970, 1, 1)


def _dt(ms: int) -> datetime:
    return EPOCH + timedelta(milliseconds=int(ms))


@dataclass
class Trade:
    signal: str
    side: int
    lots: float
    open_time: datetime
    open_price: float
    stop: float
    close_time: datetime | None = None
    close_price: float | None = None
    reason: str = ""
    pnl: float | None = None


@dataclass
class Replay:
    trades: list[Trade] = field(default_factory=list)
    refusals: list[tuple[datetime, str, str]] = field(default_factory=list)
    halts: list[tuple[datetime, str]] = field(default_factory=list)
    flattens: list[tuple[datetime, str]] = field(default_factory=list)
    final_balance: float = 0.0


def mt5_atr(high: np.ndarray, low: np.ndarray, close: np.ndarray, n: int) -> float:
    """ATR of the LAST bar as MetaTrader's iATR computes it: simple mean of the true range over n bars."""
    tr = np.maximum(high[1:], close[:-1]) - np.minimum(low[1:], close[:-1])
    return float(np.mean(tr[-n:]))


def replay(t_ms: np.ndarray, bid: np.ndarray, ask: np.ndarray, spec: SymbolSpec, limits: RiskLimits, deposit: float = 10_000.0,
           donchian: int = 20, atr_n: int = 14, stop_atr: float = 2.0, digits: int = 2, max_spread_points: float = 60.0,
           point: float = 0.01, start_ms: int | None = None, max_signal_age_s: int = 300,
           timer_day_start: bool = False) -> Replay:
    """`start_ms`: when the robot starts (OnInit). Earlier quotes only build bars, as the tester's history does."""
    eng = RiskEngine(limits, {spec.symbol: spec})
    out = Replay()
    balance = deposit
    pos: Trade | None = None
    start_ms = int(t_ms[0]) if start_ms is None else int(start_ms)
    first_day = (start_ms // 1000) // 86400
    acct = Account(deposit, deposit, _dt(first_day * 86_400_000).date(), deposit)
    bars_o: list[float] = []
    bars_h: list[float] = []
    bars_l: list[float] = []
    bars_c: list[float] = []
    bars_t: list[int] = []
    cur_hour = None
    seen_first_bar = False
    prev_bid = prev_ask = None

    def equity(b: float, a: float) -> float:
        if pos is None:
            return balance
        px = b if pos.side > 0 else a
        return balance + (px - pos.open_price) * pos.side * pos.lots * spec.contract_size

    def close(now: datetime, price: float, reason: str) -> None:
        nonlocal balance, pos
        pnl = round((price - pos.open_price) * pos.side * pos.lots * spec.contract_size, 2)
        balance = round(balance + pnl, 2)
        pos.close_time, pos.close_price, pos.reason, pos.pnl = now, price, reason, pnl
        out.trades.append(pos)
        eng.record_close(acct, pnl)
        pos = None

    for i in range(len(t_ms)):
        ms, b, a = int(t_ms[i]), float(bid[i]), float(ask[i])
        now = _dt(ms)
        if ms < start_ms:                     # history only: bars, no robot
            hour = ms // 3_600_000
            if hour != cur_hour:
                if cur_hour is not None:
                    bars_t.append(cur_hour)
                cur_hour = hour
                bars_o.append(b)
                bars_h.append(b)
                bars_l.append(b)
                bars_c.append(b)
            else:
                bars_h[-1] = max(bars_h[-1], b)
                bars_l[-1] = min(bars_l[-1], b)
                bars_c[-1] = b
            continue
        # --- the timer: a new server day started since the previous quote
        if timer_day_start and prev_bid is not None and now.date() != acct.day:
            eng.mark(acct, equity(prev_bid, prev_ask), datetime.combine(now.date(), datetime.min.time()))
        # --- broker side: stop resting at the broker, executed at the quote that reaches it
        if pos is not None:
            out_px = b if pos.side > 0 else a
            if (out_px - pos.stop) * pos.side <= 0:
                close(now, out_px, "stop")
        # --- bar building (bid), new bar detection
        hour = ms // 3_600_000
        new_bar = hour != cur_hour
        if new_bar and not seen_first_bar:
            # the robot's first look at the chart: the bar in progress is remembered, no decision on it
            pass
        if new_bar:
            if cur_hour is not None:
                bars_t.append(cur_hour)
            cur_hour = hour
            bars_o.append(b)
            bars_h.append(b)
            bars_l.append(b)
            bars_c.append(b)
        else:
            bars_h[-1] = max(bars_h[-1], b)
            bars_l[-1] = min(bars_l[-1], b)
            bars_c[-1] = b
        # --- robot: mark, limits
        before = acct.halted
        actions = eng.mark(acct, equity(b, a), now)
        if acct.halted and not before:
            out.halts.append((now, acct.halted))
        if ("flatten" in actions or acct.halted) and pos is not None:
            close(now, b if pos.side > 0 else a, "flatten")
            out.flattens.append((now, acct.halted or "limite journalière"))
        prev_bid, prev_ask = b, a
        if not new_bar:
            continue
        if not seen_first_bar:
            seen_first_bar = True
            continue
        # --- strategy on CLOSED bars (all but the one just started)
        n_closed = len(bars_c) - 1
        if n_closed + 1 < donchian + 3:
            continue
        h, lo, c = np.array(bars_h[:-1]), np.array(bars_l[:-1]), np.array(bars_c[:-1])
        atr = mt5_atr(h, lo, c, atr_n)
        if atr <= 0:
            continue
        hi_ch, lo_ch = h[-donchian - 1:-1].max(), lo[-donchian - 1:-1].min()
        side = 1 if c[-1] > hi_ch else -1 if c[-1] < lo_ch else 0
        if side == 0:
            continue
        stop = round(c[-1] - side * stop_atr * atr, digits)
        sid = f"D:{spec.symbol}:{bars_t[-1] * 3600}"
        if ms - hour * 3_600_000 > max_signal_age_s * 1000:
            out.refusals.append((now, sid, "signal trop ancien"))
            continue
        positions = [Position("P", spec.symbol, pos.side, pos.lots, pos.open_price, pos.stop, pos.signal)] if pos else []
        acct.positions = positions
        d = eng.check(Proposal(sid, "ref-donchian", spec.symbol, side, stop, None, now), acct, Quote(spec.symbol, b, a, now), now)
        if (a - b) / point > max_spread_points and d.allowed:
            d = type(d)(False, 0.0, ("spread anormal",))
        if not d.allowed:
            out.refusals.append((now, sid, "; ".join(d.reasons)))
            continue
        acct.orders_today += 1
        pos = Trade(sid, side, d.lots, now, a if side > 0 else b, stop)
    if pos is not None:
        out.trades.append(pos)            # still open at the end: the tester closes it at the last quote
    out.final_balance = balance
    return out


def mt5_deals_to_trades(deals: list) -> list[dict]:
    """Pairs the in/out deals of a Strategy Tester report into trades (one position at a time per symbol)."""
    trades, open_ = [], None
    for d in deals:
        if d.direction == "in":
            open_ = {"open_time": d.time, "side": 1 if d.kind == "buy" else -1, "lots": d.volume, "open_price": d.price, "comment": d.comment}
        elif d.direction == "out" and open_ is not None:
            trades.append({**open_, "close_time": d.time, "close_price": d.price, "pnl": d.profit + d.commission + d.swap, "close_comment": d.comment})
            open_ = None
    return trades


def compare(py: Replay, mt: list[dict]) -> dict:
    """Trade-by-trade differences, matched on the opening time."""
    by_open = {t.open_time.replace(tzinfo=None): t for t in py.trades}
    rows, only_mt = [], []
    for m in mt:
        ot = m["open_time"].replace(tzinfo=None) if hasattr(m["open_time"], "replace") else m["open_time"]
        p = by_open.pop(ot, None)
        if p is None:
            only_mt.append(m)
            continue
        rows.append({
            "open_time": ot, "side_equal": p.side == m["side"], "lots_py": p.lots, "lots_mt5": m["lots"],
            "open_py": p.open_price, "open_mt5": m["open_price"], "close_time_py": p.close_time, "close_time_mt5": m["close_time"],
            "close_py": p.close_price, "close_mt5": m["close_price"], "pnl_py": p.pnl, "pnl_mt5": round(m["pnl"], 2), "reason_py": p.reason,
            "close_comment_mt5": m.get("close_comment", ""),
        })
    return {"matched": rows, "only_mt5": only_mt, "only_python": list(by_open.values())}


def utc(ts) -> datetime:
    return ts if ts.tzinfo is None else ts.astimezone(timezone.utc).replace(tzinfo=None)


__all__ = ["Replay", "Trade", "compare", "mt5_atr", "mt5_deals_to_trades", "replay", "utc", "math"]
