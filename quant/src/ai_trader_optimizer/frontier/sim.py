"""Frontier lab — two deterministic simulators. No order is ever sent anywhere: this is arithmetic on stored bars.

Trade simulator (intraday). An intent says: from `t_decision`, go `side` with a stop and a target at fixed distances
and leave at `t_expiry` at the latest. Bars are BID bars; the ask is bid + spread.
  - entry: open of the first base bar at or after `t_decision` (buy at ask, sell at bid), refused if the market
    gives no bar within `max_entry_delay` (closed market) or if a position is already open;
  - every following bar, entry bar included: the STOP is checked before the target (worst case when both are
    touched); a bar that opens beyond the stop fills at its open (gap); the target is a limit and fills at its price;
  - at `t_expiry`: exit at the open of the first bar at or after it.
Costs: spread x multiplier on every ask price, slippage on every market order (entry, stop, time exit),
commission per side, swap for every server midnight held (tripled on the Wednesday night).

Position simulator (daily and slower): the position decided at a close applies to the next bar.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

INTENT_COLUMNS = ["t_decision", "side", "stop", "target", "t_expiry"]
MAX_ENTRY_DELAY = pd.Timedelta(minutes=5)  # beyond it the market is closed: the intent is dropped
TRADE_COLUMNS = ["intent", "entry_ts", "exit_ts", "side", "entry", "exit", "stop", "r", "reason", "nights", "bars"]


@dataclass(frozen=True)
class Costs:
    spread_mult: float = 1.0
    slippage: float = 0.0      # price units, per market order
    commission: float = 0.0    # price units, per side
    swap_long: float = 0.0     # fraction of price per night, a cost when positive
    swap_short: float = 0.0
    swap_mult: float = 1.0

    @classmethod
    def from_spec(cls, spec: dict, scenario: str) -> Costs:
        c, s = spec["costs"][scenario], spec.get("swap_rate_per_night", {})
        return cls(c["spread_mult"], c["slippage"], c["commission"], s.get("long", 0.0), s.get("short", 0.0), c.get("swap_mult", 1.0))


def empty_intents() -> pd.DataFrame:
    return pd.DataFrame({"t_decision": pd.Series(dtype="datetime64[ns]"), "side": pd.Series(dtype="int64"), "stop": pd.Series(dtype="float64"),
                         "target": pd.Series(dtype="float64"), "t_expiry": pd.Series(dtype="datetime64[ns]")})


def _nights(entry: np.datetime64, exit_: np.datetime64) -> int:
    """Server midnights crossed, the Wednesday→Thursday one counting three times."""
    d0, d1 = entry.astype("datetime64[D]"), exit_.astype("datetime64[D]")
    n = int((d1 - d0) / np.timedelta64(1, "D"))
    if n <= 0:
        return 0
    days = d0 + np.arange(1, n + 1)          # each midnight reached
    weekday = (days.astype("int64") + 3) % 7  # 0 = Monday; the midnight opening Thursday (3) closes Wednesday
    return int(n + 2 * (weekday == 3).sum())


def simulate_trades(bars: pd.DataFrame, intents: pd.DataFrame, costs: Costs, *, one_at_a_time: bool = True,
                    max_entry_delay: pd.Timedelta = MAX_ENTRY_DELAY) -> pd.DataFrame:
    """Trades (R multiples, net of every cost of the scenario) of a list of intents. Deterministic."""
    ts = bars.index.to_numpy()
    o, h, lo = bars["open"].to_numpy(), bars["high"].to_numpy(), bars["low"].to_numpy()
    sp = bars["spread"].to_numpy() * costs.spread_mult
    n = len(ts)
    it = intents.sort_values("t_decision", kind="stable")
    labels = it.index.to_numpy()
    t_dec, t_exp = it["t_decision"].to_numpy("datetime64[ns]"), it["t_expiry"].to_numpy("datetime64[ns]")
    sides, stops, targets = it["side"].to_numpy(), it["stop"].to_numpy(float), it["target"].to_numpy(float)
    first, last = np.searchsorted(ts, t_dec, side="left"), np.searchsorted(ts, t_exp, side="left")
    delay = np.timedelta64(int(max_entry_delay.value), "ns")
    rows, free_from = [], 0
    for k in range(len(it)):
        i, j, side, stop = int(first[k]), int(last[k]), int(sides[k]), float(stops[k])
        if i >= n or j <= i or ts[i] - t_dec[k] > delay or not stop > 0 or side not in (1, -1):
            continue
        open_ended = j >= n          # the expiry lies beyond the data: only a stop or a target can still close the trade
        j = min(j, n)
        if one_at_a_time and i < free_from:
            continue
        target = float(targets[k]) if np.isfinite(targets[k]) and targets[k] > 0 else np.inf
        if side > 0:
            entry = o[i] + sp[i] + costs.slippage
            stop_px, target_px = entry - stop, entry + target
            hit_stop, hit_target = lo[i:j] <= stop_px, h[i:j] >= target_px
        else:
            entry = o[i] - costs.slippage
            stop_px, target_px = entry + stop, entry - target
            hit_stop, hit_target = h[i:j] + sp[i:j] >= stop_px, lo[i:j] + sp[i:j] <= target_px
        ks = int(hit_stop.argmax()) if hit_stop.any() else j - i
        kt = int(hit_target.argmax()) if hit_target.any() else j - i
        if ks <= kt and ks < j - i:
            x = i + ks
            price = min(stop_px, o[x]) - costs.slippage if side > 0 else max(stop_px, o[x] + sp[x]) + costs.slippage
            reason = "stop"
        elif kt < j - i:
            x, price, reason = i + kt, target_px, "target"
        elif open_ended:
            continue                 # unresolved at the end of the data: not a trade
        else:
            x = j
            price = o[x] - costs.slippage if side > 0 else o[x] + sp[x] + costs.slippage
            reason = "time"
        nights = _nights(ts[i], ts[x])
        swap = nights * entry * (costs.swap_long if side > 0 else costs.swap_short) * costs.swap_mult
        pnl = side * (price - entry) - 2.0 * costs.commission - swap
        rows.append((labels[k], ts[i], ts[x], side, entry, price, stop, pnl / stop, reason, nights, x - i))
        free_from = x + 1  # the next entry can come at the open of the bar after the exit, never inside the exit bar
    out = pd.DataFrame(rows, columns=TRADE_COLUMNS)
    if len(out):
        out["entry_ts"], out["exit_ts"] = pd.to_datetime(out["entry_ts"]), pd.to_datetime(out["exit_ts"])
    else:
        out = out.astype({"entry_ts": "datetime64[ns]", "exit_ts": "datetime64[ns]", "r": "float64"})
    return out


def simulate_positions(close: pd.Series, position: pd.Series, *, cost_per_turn: float, hold_cost_long: float = 0.0,
                       hold_cost_short: float = 0.0) -> pd.Series:
    """Return per bar of holding `position` (fraction of capital, signed, decided at each close, applied to the next bar).

    `cost_per_turn` is the fraction of traded notional lost per unit of position change (half-spread + slippage +
    commission); the holding costs are fractions of notional per bar.
    """
    pos = position.reindex(close.index).fillna(0.0)
    held = pos.shift(1).fillna(0.0)
    ret = close.pct_change().fillna(0.0)
    turn = pos.diff().abs().fillna(pos.abs())
    hold = held.clip(lower=0.0) * hold_cost_long + (-held.clip(upper=0.0)) * hold_cost_short
    return held * ret - turn.shift(1).fillna(0.0) * cost_per_turn - hold
