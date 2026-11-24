"""High-fidelity multi-asset perpetual futures portfolio backtester for ATO Armand V5.2.

Models all 10 required microstructure dimensions synchronously across the 8 Armand symbols:
  1. Maker & taker commissions
  2. Spread (per-instrument, stressable)
  3. Slippage (market entries, SL exits, liquidations)
  4. Real historical 8h perpetual futures funding rates
  5. Isolated margin per position + free-margin gating
  6. Isolated margin liquidation (with liquidation clearance fee)
  7. Simultaneous multi-asset exposure (8 instruments on synchronized 10m cadence)
  8. Cross-asset return correlation & simultaneous drawdown analysis
  9. Partial limit executions (bar volume participation cap) & 50% partial TP
 10. Price tick_size, quantity step_size, min_qty, min_notional

And produces full horizon analytics across:
  1d, 2d, 1w, 2w, 1m, 3m, 6m, 1y (both trailing windows and rolling window distributions).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any

import numpy as np
import pandas as pd

from .data import SymbolDataset
from .signals import (
    OrderAction,
    evaluate_resting_order_from_decision,
    evaluate_symbol_arrays,
    floor_to_step,
    round_to_tick,
)
from .spec import ARMAND_ENGINE_VERSION, ArmandConfig, InstrumentSpec, default_instruments
from .state_machine import ArmandStateMachine, iso_utc, make_deterministic_id

HORIZONS: tuple[tuple[str, int], ...] = (
    ("1_jour", 1),
    ("2_jours", 2),
    ("1_semaine", 7),
    ("2_semaines", 14),
    ("1_mois", 30),
    ("3_mois", 90),
    ("6_mois", 180),
    ("1_an", 365),
)


@dataclass
class BacktestReport:
    variant_id: str
    config_hash: str
    engine_version: str
    initial_capital: float
    start_time: str
    end_time: str
    symbols: tuple[str, ...]
    summary: dict[str, Any]
    horizons_trailing: dict[str, dict[str, Any]]
    horizons_rolling: dict[str, dict[str, Any]]
    by_symbol: dict[str, dict[str, Any]]
    correlation_matrix: dict[str, dict[str, float]]
    trades: list[dict[str, Any]] = field(default_factory=list)
    equity_daily: list[dict[str, Any]] = field(default_factory=list)


def _precompute_resampled(bars_5m: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Precompute closed H4 and M15 OHLCV DataFrames indexed by bar CLOSE time (UTC) for O(log N) causal lookup."""
    agg = {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}
    h4 = bars_5m.resample("4h", label="right", closed="left").agg(agg).dropna()
    m15 = bars_5m.resample("15min", label="right", closed="left").agg(agg).dropna()
    return h4, m15


def _apply_slippage_and_spread(price: float, direction: int, is_entry: bool, spec: InstrumentSpec, stress: float) -> tuple[float, float, float]:
    """Return (exec_price, spread_bps_applied, slip_bps_applied) for market/SL execution."""
    half_spread = 0.5 * spec.spread_bps * stress
    slip = spec.slippage_bps * stress
    adverse = (half_spread + slip) / 1e4
    sign = direction if is_entry else -direction
    exec_px = round_to_tick(price * (1.0 + sign * adverse), spec.tick_size)
    return exec_px, half_spread, slip


def _compute_metrics_slice(
    trades_df: pd.DataFrame,
    eq_series: pd.Series,
    initial_cap: float,
    days_span: float,
) -> dict[str, Any]:
    if eq_series.empty:
        return {"available": False, "reason": "fenêtre sans données"}
    start_eq = float(eq_series.iloc[0])
    end_eq = float(eq_series.iloc[-1])
    net_pnl = end_eq - start_eq
    ret_pct = (net_pnl / start_eq * 100.0) if start_eq > 0 else 0.0

    # Peak-to-trough drawdown on equity curve
    running_max = eq_series.cummax()
    dd_series = (eq_series - running_max) / running_max.replace(0, np.nan)
    max_dd_pct = float(dd_series.min() * 100.0) if len(dd_series) else 0.0

    n_trades = int(len(trades_df))
    if n_trades == 0:
        return {
            "available": True,
            "days": round(days_span, 2),
            "start_equity": round(start_eq, 2),
            "end_equity": round(end_eq, 2),
            "net_pnl": round(net_pnl, 2),
            "return_pct": round(ret_pct, 2),
            "max_drawdown_pct": round(max_dd_pct, 2),
            "trades": 0,
            "trades_per_day": 0.0,
            "win_rate_pct": None,
            "profit_factor": None,
            "gross_profit": 0.0,
            "gross_loss": 0.0,
            "total_fees": 0.0,
            "total_funding": 0.0,
            "total_spread_cost": 0.0,
            "total_slippage_cost": 0.0,
            "liquidations": 0,
            "expectancy_usd": None,
            "avg_win": None,
            "avg_loss": None,
            "max_consecutive_losses": 0,
        }

    pnls = trades_df["net_pnl"].to_numpy(dtype=float)
    wins = pnls[pnls > 0]
    losses = pnls[pnls < 0]
    gross_profit = float(wins.sum()) if len(wins) else 0.0
    gross_loss = float(losses.sum()) if len(losses) else 0.0
    win_rate = float(len(wins) / n_trades * 100.0)
    pf = float(gross_profit / abs(gross_loss)) if gross_loss < 0 else None

    # Max consecutive losses
    max_cl = cur_cl = 0
    for v in pnls:
        if v < 0:
            cur_cl += 1
            if cur_cl > max_cl:
                max_cl = cur_cl
        else:
            cur_cl = 0

    return {
        "available": True,
        "days": round(days_span, 2),
        "start_equity": round(start_eq, 2),
        "end_equity": round(end_eq, 2),
        "net_pnl": round(net_pnl, 2),
        "return_pct": round(ret_pct, 2),
        "max_drawdown_pct": round(max_dd_pct, 2),
        "trades": n_trades,
        "trades_per_day": round(n_trades / max(days_span, 1e-6), 2),
        "win_rate_pct": round(win_rate, 2),
        "profit_factor": round(pf, 3) if pf is not None else None,
        "gross_profit": round(gross_profit, 2),
        "gross_loss": round(gross_loss, 2),
        "total_fees": round(float(trades_df["fees_paid"].sum()), 2),
        "total_funding": round(float(trades_df["funding_pnl"].sum()), 2),
        "total_spread_cost": round(float(trades_df["spread_cost"].sum()), 2),
        "total_slippage_cost": round(float(trades_df["slippage_cost"].sum()), 2),
        "liquidations": int(trades_df["is_liquidation"].sum()),
        "expectancy_usd": round(float(np.mean(pnls)), 4),
        "avg_win": round(float(np.mean(wins)), 2) if len(wins) else None,
        "avg_loss": round(float(np.mean(losses)), 2) if len(losses) else None,
        "max_consecutive_losses": int(max_cl),
    }


def run_armand_backtest(
    datasets: dict[str, SymbolDataset],
    cfg: ArmandConfig,
    *,
    start: str | pd.Timestamp | None = None,
    end: str | pd.Timestamp | None = None,
    initial_capital: float = 10_000.0,
    instruments: dict[str, InstrumentSpec] | None = None,
) -> BacktestReport:
    """Run synchronized multi-asset perpetual futures simulation on 5m bars + 8h funding."""
    specs = instruments or default_instruments()
    active_symbols = tuple(s for s in cfg.symbols if s in datasets)
    if not active_symbols:
        raise ValueError("aucun instrument disponible dans les jeux de données")

    # Build common 5m UTC bar grid over [start, end]
    first_common = max(datasets[s].bars_5m.index[0] for s in active_symbols)
    last_common = min(datasets[s].bars_5m.index[-1] for s in active_symbols)
    sim_start = pd.Timestamp(start, tz="UTC") if start is not None and pd.Timestamp(start).tzinfo is None else (pd.Timestamp(start) if start is not None else first_common + pd.Timedelta(hours=36))
    sim_end = pd.Timestamp(end, tz="UTC") if end is not None and pd.Timestamp(end).tzinfo is None else (pd.Timestamp(end) if end is not None else last_common)
    sim_start = max(sim_start, first_common + pd.Timedelta(hours=32))
    sim_end = min(sim_end, last_common)

    # Precompute closed H4 & M15 series per symbol and numpy arrays for fast stepping
    h4_arr_map: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]] = {}
    m15_arr_map: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]] = {}
    h4_idx_ns: dict[str, np.ndarray] = {}
    m15_idx_ns: dict[str, np.ndarray] = {}
    bars_aligned: dict[str, pd.DataFrame] = {}
    funding_lookup: dict[str, dict[int, float]] = {}

    timeline = pd.date_range(sim_start, sim_end, freq="5min", tz="UTC")
    for s in active_symbols:
        raw_bars = datasets[s].bars_5m
        h4_df, m15_df = _precompute_resampled(raw_bars)
        h4_arr_map[s] = tuple(h4_df[k].to_numpy(dtype=float) for k in ("open", "high", "low", "close"))  # type: ignore[assignment]
        m15_arr_map[s] = tuple(m15_df[k].to_numpy(dtype=float) for k in ("open", "high", "low", "close"))  # type: ignore[assignment]
        h4_idx_ns[s] = h4_df.index.asi8
        m15_idx_ns[s] = m15_df.index.asi8
        bars_aligned[s] = raw_bars.reindex(timeline)
        fdf = datasets[s].funding
        funding_lookup[s] = {int(ts.value): float(rate) for ts, rate in zip(fdf.index, fdf["funding_rate"], strict=False)} if not fdf.empty else {}

    # Convert aligned OHLCV to numpy arrays for tight simulation loop
    arr: dict[str, dict[str, np.ndarray]] = {}
    for s in active_symbols:
        df = bars_aligned[s]
        arr[s] = {k: df[k].to_numpy(dtype=float) for k in ("open", "high", "low", "close", "volume", "quote_volume")}

    sm = ArmandStateMachine(cfg, specs, initial_balance=initial_capital)
    stress = cfg.cost_stress_mult
    five_min = timedelta(minutes=5)
    t_ns_arr = timeline.asi8

    # Tracking series (hourly equity for drawdown & horizon calculations, plus max simultaneous exposure)
    eq_times: list[pd.Timestamp] = []
    eq_values: list[float] = []
    daily_records: list[dict[str, Any]] = []
    max_concurrent_positions_seen = 0
    max_gross_leverage_seen = 0.0
    max_margin_used_pct_seen = 0.0
    partial_fill_events = 0
    ambiguous_bars = 0          # bars touching both the active stop and the break-even / TP1 / TP2 level
    reprice_events = 0
    cancel_events = 0
    market_entries = 0
    limit_entries = 0

    last_prices: dict[str, float] = {}
    prev_day: Any = None

    for i in range(len(timeline)):
        ts = timeline[i]
        bar_open_dt = ts.to_pydatetime()
        bar_close_dt = bar_open_dt + five_min
        bar_close_ns = int(t_ns_arr[i] + 300_000_000_000)
        bar_open_ns = int(t_ns_arr[i])

        # Refresh open prices for symbols trading on this bar
        open_prices: dict[str, float] = {}
        close_prices: dict[str, float] = {}
        for s in active_symbols:
            o_val = arr[s]["open"][i]
            c_val = arr[s]["close"][i]
            if math.isfinite(o_val) and o_val > 0:
                open_prices[s] = o_val
                last_prices[s] = o_val
            if math.isfinite(c_val) and c_val > 0:
                close_prices[s] = c_val

        # --- 1. Funding settlement at exact bar open (00:00, 08:00, 16:00 UTC) ---
        if cfg.enable_funding:
            for s in list(sm.positions):
                rate = funding_lookup[s].get(bar_open_ns)
                if rate is not None and s in open_prices:
                    sm.apply_funding(s, rate, open_prices[s])

        # --- 2. Intrabar limit order fill simulation (with partial fill volume participation) ---
        filled_this_bar: set[str] = set()
        for s in list(sm.orders):
            if s not in open_prices:
                continue
            order = sm.orders[s]
            spec = specs[s]
            o_px = arr[s]["open"][i]
            h_px = arr[s]["high"][i]
            lo_px = arr[s]["low"][i]
            qvol = arr[s]["quote_volume"][i]
            # Limit fills iff price trades THROUGH or touches limit (conservative: require strict touch)
            touched = (order.direction > 0 and lo_px <= order.limit_price) or (order.direction < 0 and h_px >= order.limit_price)
            if not touched:
                continue
            # Fill price: if bar gapped through limit on open, fill at open (better price) or limit
            fill_px = min(o_px, order.limit_price) if order.direction > 0 else max(o_px, order.limit_price)
            rem_qty = order.qty - order.filled_qty
            fill_qty = rem_qty
            if cfg.enable_partial_fills and math.isfinite(qvol) and qvol > 0:
                max_notional_bar = qvol * spec.max_bar_participation
                max_qty_bar = floor_to_step(max_notional_bar / fill_px, spec.step_size)
                if max_qty_bar < rem_qty:
                    fill_qty = max_qty_bar
                    partial_fill_events += 1
            if fill_qty < spec.min_qty:
                continue
            # Consume resting order and open isolated position (no pyramiding: single fill converts order -> position)
            sm.orders.pop(s)
            sm.open_position(
                s,
                order.direction,
                fill_px,
                fill_qty,
                bar_open_dt,
                signal_id=order.signal_id,
                is_maker=True,
                spread_cost=0.0,
                slippage_cost=0.0,
            )
            limit_entries += 1
            filled_this_bar.add(s)

        # --- 3. Intrabar position management (engine 5.2.1, gap-aware precedence) ---
        # A price path is continuous inside a bar: a resting stop is always reached BEFORE a liquidation price that
        # lies beyond it. A liquidation can therefore only come from a GAP, i.e. a bar that OPENS beyond the
        # liquidation price; a bar that opens beyond the stop fills the stop at that open. (5.2.0 tested the
        # liquidation first on the bar's low/high, which counted a liquidation whenever a wick passed both levels,
        # and filled gapped stops at the stop price: corrected on 2026-11-24, results of 5.2.0 kept as published.)
        for s in list(sm.positions):
            if s not in open_prices:
                continue
            pos = sm.positions[s]
            spec = specs[s]
            o_px = arr[s]["open"][i]
            h_px = arr[s]["high"][i]
            lo_px = arr[s]["low"][i]
            worst_px = lo_px if pos.direction > 0 else h_px
            best_px = h_px if pos.direction > 0 else lo_px
            fresh = s in filled_this_bar   # filled by a limit inside this bar: what came before the fill is unknown

            # 3a. Isolated liquidation: on a gap at the open, or inside the bar when the liquidation price is NEARER
            # to the entry than the stop (a stop placed beyond the liquidation can never be reached)
            liq_first = (pos.liquidation_price - pos.sl_price) * pos.direction > 0
            if cfg.enable_liquidation and (
                (not fresh and (o_px - pos.liquidation_price) * pos.direction <= 0)
                or (liq_first and (worst_px - pos.liquidation_price) * pos.direction <= 0)
            ):
                sm.close_position(s, pos.liquidation_price, bar_close_dt, "liquidation", is_maker=False, is_liquidation=True)
                continue

            # 3b. Stop: at the open if the bar gapped through it, else at the stop price; then spread and slippage
            gapped = not fresh and (o_px - pos.sl_price) * pos.direction <= 0
            stop_touched = (worst_px - pos.sl_price) * pos.direction <= 0
            target_touched = (best_px - (pos.tp1_price if not pos.tp1_executed else pos.tp2_price)) * pos.direction >= 0 or (
                cfg.break_even_enabled and not pos.be_activated and (best_px - pos.be_trigger_price) * pos.direction >= 0)
            if stop_touched and target_touched and not gapped and not fresh:
                ambiguous_bars += 1
                if cfg.intrabar_policy == "optimistic":
                    stop_touched = False   # bound only: the targets are taken first, the stop is then re-checked below
            if gapped or stop_touched:
                trigger_px = o_px if gapped else pos.sl_price
                exit_px, sp_bps, sl_bps = _apply_slippage_and_spread(trigger_px, pos.direction, False, spec, stress)
                notional = pos.remaining_qty * trigger_px
                sm.close_position(
                    s,
                    exit_px,
                    bar_close_dt,
                    "be_stop" if pos.be_activated else "stop_loss",
                    is_maker=False,
                    spread_cost=notional * (sp_bps / 1e4),
                    slippage_cost=notional * (sl_bps / 1e4),
                )
                continue
            if fresh:
                continue   # no break-even nor take-profit on the fill bar: its high/low may predate the fill

            # 3c. Break-even activation (+35 % ROI)
            if cfg.break_even_enabled and not pos.be_activated and (best_px - pos.be_trigger_price) * pos.direction >= 0:
                sm.move_sl_to_break_even(s, bar_close_dt)

            # 3d. Partial TP (+50 % ROI -> close 50 %)
            if not pos.tp1_executed and (best_px - pos.tp1_price) * pos.direction >= 0:
                if cfg.close_all_at_tp1:
                    sm.close_position(s, pos.tp1_price, bar_close_dt, "tp2", is_maker=cfg.tp_is_maker)
                    continue
                sm.apply_partial_tp(s, pos.tp1_price, bar_close_dt)

            # 3e. Final TP (+100 % / +150 % ROI -> close remainder)
            if s in sm.positions and (best_px - pos.tp2_price) * pos.direction >= 0:
                sm.close_position(s, pos.tp2_price, bar_close_dt, "tp2", is_maker=cfg.tp_is_maker)
            # optimistic bound: a stop also touched in this bar is executed after the targets (at the stop moved to BE)
            elif s in sm.positions and cfg.intrabar_policy == "optimistic" and (worst_px - sm.positions[s].sl_price) * pos.direction <= 0:
                p2 = sm.positions[s]
                exit_px, sp_bps, sl_bps = _apply_slippage_and_spread(p2.sl_price, p2.direction, False, spec, stress)
                notional = p2.remaining_qty * p2.sl_price
                sm.close_position(s, exit_px, bar_close_dt, "be_stop" if p2.be_activated else "stop_loss", is_maker=False,
                                  spread_cost=notional * (sp_bps / 1e4), slippage_cost=notional * (sl_bps / 1e4))

        # Update close marks for end-of-bar accounting
        for s, c_val in close_prices.items():
            last_prices[s] = c_val

        # Track exposure & equity
        eq_now = sm.equity(last_prices)
        if len(sm.positions) > max_concurrent_positions_seen:
            max_concurrent_positions_seen = len(sm.positions)
        if eq_now > 0:
            gross_lev = sm.gross_exposure(last_prices) / eq_now
            margin_pct = sm.locked_margin() / eq_now * 100.0
            if gross_lev > max_gross_leverage_seen:
                max_gross_leverage_seen = gross_lev
            if margin_pct > max_margin_used_pct_seen:
                max_margin_used_pct_seen = margin_pct

        # Sample equity hourly (and at first/last bar) for fast accurate drawdown/horizon math
        if i == 0 or i == len(timeline) - 1 or bar_close_dt.minute == 0:
            eq_times.append(pd.Timestamp(bar_close_dt))
            eq_values.append(eq_now)
        cur_day = bar_close_dt.date()
        if prev_day is not None and cur_day != prev_day:
            daily_records.append(
                {
                    "date": prev_day.isoformat(),
                    "equity": round(eq_now, 2),
                    "balance": round(sm.balance, 2),
                    "open_positions": len(sm.positions),
                    "open_orders": len(sm.orders),
                }
            )
        prev_day = cur_day

        # Stop early if account wiped out or halted
        if eq_now <= 1.0:
            sm.emergency_stop(bar_close_dt, "capital épuisé (solde <= 1 $)", last_prices)
            break

        sm.mark_account(bar_close_dt, last_prices)
        if sm.halted_reason:
            break

        # --- 4. 10-minute cadence evaluation at bar close (strictly causal: bar_close_dt.minute % 10 == 0) ---
        if bar_close_dt.minute % cfg.cadence_minutes != 0 or i + 1 >= len(timeline):
            continue

        for s in active_symbols:
            if s not in close_prices or s in sm.positions:
                continue
            spec = specs[s]
            # Strictly causal slicing via searchsorted on bar CLOSE timestamps <= bar_close_ns
            h4_end = int(np.searchsorted(h4_idx_ns[s], bar_close_ns, side="right"))
            m15_end = int(np.searchsorted(m15_idx_ns[s], bar_close_ns, side="right"))
            if h4_end < cfg.h4_bars or m15_end < cfg.m15_bars:
                continue
            h4_o, h4_h, h4_l, h4_c = h4_arr_map[s]
            m15_o, m15_h, m15_l, m15_c = m15_arr_map[s]
            h4_slice = (h4_o[h4_end - cfg.h4_bars : h4_end], h4_h[h4_end - cfg.h4_bars : h4_end], h4_l[h4_end - cfg.h4_bars : h4_end], h4_c[h4_end - cfg.h4_bars : h4_end])
            m15_slice = (m15_o[m15_end - cfg.m15_bars : m15_end], m15_h[m15_end - cfg.m15_bars : m15_end], m15_l[m15_end - cfg.m15_bars : m15_end], m15_c[m15_end - cfg.m15_bars : m15_end])
            px = close_prices[s]

            action_to_exec: OrderAction | None = None
            dec = evaluate_symbol_arrays(s, bar_close_dt, px, h4_slice, m15_slice, cfg, spec)

            if s in sm.orders:
                ev_res = evaluate_resting_order_from_decision(sm.orders[s].to_snapshot(), px, dec, cfg)
                if ev_res.action == OrderAction.KEEP_ORDER:
                    continue
                if ev_res.action == OrderAction.CANCEL_ORDER:
                    sm.cancel_order(s, bar_close_dt, "; ".join(ev_res.reasons))
                    cancel_events += 1
                    continue
                if ev_res.action == OrderAction.REPLACE_ORDER:
                    sm.replace_limit_order(dec, bar_close_dt, "; ".join(ev_res.reasons), last_prices)
                    reprice_events += 1
                    continue
                if ev_res.action == OrderAction.OPEN_MARKET:
                    sm.cancel_order(s, bar_close_dt, "; ".join(ev_res.reasons))
                    cancel_events += 1
                    action_to_exec = OrderAction.OPEN_MARKET
            else:
                action_to_exec = dec.action

            if dec is None:
                continue
            if action_to_exec == OrderAction.PLACE_LIMIT:
                sm.place_limit_order(dec, bar_close_dt, last_prices)
            elif action_to_exec == OrderAction.OPEN_MARKET:
                # Execute market order at NEXT bar open (i + 1) with spread + slippage (zero look-ahead)
                next_open = arr[s]["open"][i + 1]
                if not math.isfinite(next_open) or next_open <= 0:
                    continue
                exec_px, sp_bps, sl_bps = _apply_slippage_and_spread(next_open, dec.direction, True, spec, stress)
                qty, margin, err = sm.compute_order_sizing(s, exec_px)
                if err:
                    continue
                ok, _ = sm.can_open_new_exposure(s, bar_close_dt, margin, qty * exec_px, last_prices)
                if not ok:
                    continue
                notional = qty * exec_px
                sid = make_deterministic_id("SIG", cfg.variant_id, s, dec.direction, iso_utc(bar_close_dt))
                sm.open_position(
                    s,
                    dec.direction,
                    exec_px,
                    qty,
                    timeline[i + 1].to_pydatetime(),
                    signal_id=sid,
                    is_maker=False,
                    spread_cost=notional * (sp_bps / 1e4),
                    slippage_cost=notional * (sl_bps / 1e4),
                )
                market_entries += 1

    # Close any remaining open positions at final mark price for clean end-of-sample accounting
    end_dt = timeline[-1].to_pydatetime() + five_min
    for s in list(sm.positions):
        px = last_prices.get(s, sm.positions[s].entry_price)
        sm.close_position(s, px, end_dt, "end_of_sample", is_maker=False)
    for s in list(sm.orders):
        sm.cancel_order(s, end_dt, "end_of_sample")

    eq_times.append(pd.Timestamp(end_dt))
    eq_values.append(sm.balance)
    eq_series = pd.Series(eq_values, index=pd.DatetimeIndex(eq_times)).sort_index()
    eq_series = eq_series[~eq_series.index.duplicated(keep="last")]

    trades_df = pd.DataFrame(sm.closed_trades)
    if not trades_df.empty:
        trades_df["closed_ts"] = pd.to_datetime(trades_df["closed_at"], utc=True)

    total_days = max(1e-6, (eq_series.index[-1] - eq_series.index[0]).total_seconds() / 86400.0)
    full_metrics = _compute_metrics_slice(trades_df, eq_series, initial_capital, total_days)

    # Compute daily Sharpe & Sortino on daily equity returns
    daily_eq = eq_series.resample("1D").last().dropna()
    daily_ret = daily_eq.pct_change().dropna()
    sharpe = float(daily_ret.mean() / daily_ret.std(ddof=1) * math.sqrt(365.0)) if len(daily_ret) >= 5 and daily_ret.std(ddof=1) > 0 else None
    down = daily_ret[daily_ret < 0]
    sortino = float(daily_ret.mean() / down.std(ddof=1) * math.sqrt(365.0)) if len(down) >= 5 and down.std(ddof=1) > 0 else None

    full_metrics.update(
        {
            "sharpe_annualized": round(sharpe, 3) if sharpe is not None else None,
            "sortino_annualized": round(sortino, 3) if sortino is not None else None,
            "halted_reason": sm.halted_reason,
            "market_entries": market_entries,
            "limit_entries": limit_entries,
            "reprice_events": reprice_events,
            "cancel_events": cancel_events,
            "partial_fill_events": partial_fill_events,
            "ambiguous_stop_and_target_bars": ambiguous_bars,
            "intrabar_policy": cfg.intrabar_policy,
            "max_concurrent_positions": max_concurrent_positions_seen,
            "max_gross_leverage": round(max_gross_leverage_seen, 2),
            "max_margin_used_pct": round(max_margin_used_pct_seen, 2),
        }
    )

    # Multi-horizon breakdown (1d, 2d, 1w, 2w, 1m, 3m, 6m, 1y):
    # (a) Trailing windows ending at sim_end
    # (b) Rolling non-overlapping / sliding window stats across the full sample
    horizons_trailing: dict[str, dict[str, Any]] = {}
    horizons_rolling: dict[str, dict[str, Any]] = {}
    end_ts = eq_series.index[-1]
    for label, days in HORIZONS:
        if total_days + 0.5 < days:
            horizons_trailing[label] = {"available": False, "reason": f"historique insuffisant ({total_days:.1f} j < {days} j)"}
            horizons_rolling[label] = {"available": False, "reason": f"historique insuffisant ({total_days:.1f} j < {days} j)"}
            continue
        win_start = end_ts - pd.Timedelta(days=days)
        eq_win = eq_series[eq_series.index >= win_start]
        tr_win = trades_df[trades_df["closed_ts"] >= win_start] if not trades_df.empty else trades_df
        horizons_trailing[label] = _compute_metrics_slice(tr_win, eq_win, float(eq_win.iloc[0]), float(days))

        # Rolling non-overlapping windows across daily_eq
        if len(daily_eq) >= days + 1:
            step = max(1, days)
            rets: list[float] = []
            dds: list[float] = []
            for start_i in range(0, len(daily_eq) - days, step):
                sub = daily_eq.iloc[start_i : start_i + days + 1]
                s0 = float(sub.iloc[0])
                if s0 > 0:
                    rets.append((float(sub.iloc[-1]) - s0) / s0 * 100.0)
                    rmax = sub.cummax()
                    dds.append(float(((sub - rmax) / rmax).min() * 100.0))
            if rets:
                arr_r = np.array(rets, dtype=float)
                horizons_rolling[label] = {
                    "available": True,
                    "windows": int(len(arr_r)),
                    "positive_windows_pct": round(float((arr_r > 0).mean() * 100.0), 1),
                    "median_return_pct": round(float(np.median(arr_r)), 2),
                    "mean_return_pct": round(float(np.mean(arr_r)), 2),
                    "min_return_pct": round(float(np.min(arr_r)), 2),
                    "max_return_pct": round(float(np.max(arr_r)), 2),
                    "worst_window_dd_pct": round(float(np.min(dds)), 2),
                }
            else:
                horizons_rolling[label] = {"available": False, "reason": "une seule fenêtre complète"}
        else:
            horizons_rolling[label] = {"available": False, "reason": "données journalières insuffisantes"}

    # Per-symbol attribution
    by_symbol: dict[str, dict[str, Any]] = {}
    for s in active_symbols:
        sub = trades_df[trades_df["symbol"] == s] if not trades_df.empty else trades_df
        n = int(len(sub))
        if n == 0:
            by_symbol[s] = {"trades": 0, "net_pnl": 0.0, "win_rate_pct": None, "fees": 0.0, "funding": 0.0, "liquidations": 0}
        else:
            pnls = sub["net_pnl"].to_numpy(dtype=float)
            by_symbol[s] = {
                "trades": n,
                "net_pnl": round(float(pnls.sum()), 2),
                "win_rate_pct": round(float((pnls > 0).mean() * 100.0), 2),
                "fees": round(float(sub["fees_paid"].sum()), 2),
                "funding": round(float(sub["funding_pnl"].sum()), 2),
                "spread_cost": round(float(sub["spread_cost"].sum()), 2),
                "slippage_cost": round(float(sub["slippage_cost"].sum()), 2),
                "liquidations": int(sub["is_liquidation"].sum()),
                "tp1_rate_pct": round(float(sub["tp1_executed"].mean() * 100.0), 1),
                "be_rate_pct": round(float(sub["be_activated"].mean() * 100.0), 1),
            }

    # Cross-asset hourly log-return correlation matrix
    close_df = pd.DataFrame({s: bars_aligned[s]["close"] for s in active_symbols}).resample("1h").last().dropna()
    corr_df = np.log(close_df / close_df.shift(1)).dropna().corr() if len(close_df) >= 10 else pd.DataFrame()
    corr_dict = {
        s1: {s2: round(float(corr_df.loc[s1, s2]), 3) for s2 in corr_df.columns}
        for s1 in corr_df.index
    }

    return BacktestReport(
        variant_id=cfg.variant_id,
        config_hash=cfg.config_hash(),
        engine_version=ARMAND_ENGINE_VERSION,
        initial_capital=initial_capital,
        start_time=timeline[0].isoformat(),
        end_time=end_dt.isoformat(),
        symbols=active_symbols,
        summary=full_metrics,
        horizons_trailing=horizons_trailing,
        horizons_rolling=horizons_rolling,
        by_symbol=by_symbol,
        correlation_matrix=corr_dict,
        trades=sm.closed_trades,
        equity_daily=daily_records,
    )
