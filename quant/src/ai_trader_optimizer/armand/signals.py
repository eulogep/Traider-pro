"""Strictly causal signal evaluation for Armand V5.2 Cash Machine.

Zero look-ahead invariant:
Every function receives ONLY bars whose close time is <= evaluation time `now`.
Perturbing any bar after `now` must leave every output bit-for-bit identical.
"""

from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

import numpy as np
import pandas as pd

from .spec import ArmandConfig, InstrumentSpec


class OrderAction(StrEnum):
    SKIP = "skip"
    OPEN_MARKET = "open_market"
    PLACE_LIMIT = "place_limit"
    KEEP_ORDER = "keep_order"
    REPLACE_ORDER = "replace_order"
    CANCEL_ORDER = "cancel_order"


@dataclass(frozen=True)
class H4BiasResult:
    net: float
    range_val: float
    ratio: float
    bias: int       # +1 bullish, -1 bearish, 0 neutral
    bars_used: int


@dataclass(frozen=True)
class M15WindowResult:
    win_hi: float
    win_lo: float
    idx_hi: int
    idx_lo: int
    range_pct: float
    momentum_ratio: float
    momentum_sign: int
    active: bool
    bars_used: int


@dataclass(frozen=True)
class SignalDecision:
    symbol: str
    at: datetime
    action: OrderAction
    direction: int                  # +1 long, -1 short, 0 none
    price: float
    poi: float | None
    entry_price: float | None       # target market ref or limit price
    sl_price: float | None
    be_trigger_price: float | None
    tp1_price: float | None
    tp2_price: float | None
    h4: H4BiasResult | None
    m15: M15WindowResult | None
    after_extreme: float | None
    structural_rr: float | None
    net_rr: float | None
    reasons: tuple[str, ...] = ()


@dataclass(frozen=True)
class RestingOrderSnapshot:
    order_id: str
    symbol: str
    direction: int
    limit_price: float
    poi: float
    qty: float
    created_at: datetime


@dataclass(frozen=True)
class OrderEvalResult:
    action: OrderAction             # KEEP_ORDER | REPLACE_ORDER | CANCEL_ORDER | OPEN_MARKET
    decision: SignalDecision
    reasons: tuple[str, ...] = ()


def round_to_tick(price: float, tick_size: float) -> float:
    if tick_size <= 0 or not math.isfinite(price):
        return price
    decimals = max(0, int(round(-math.log10(tick_size)))) if tick_size < 1 else 0
    return round(round(price / tick_size) * tick_size, decimals + 2)


def floor_to_step(qty: float, step_size: float) -> float:
    if step_size <= 0 or qty <= 0 or not math.isfinite(qty):
        return 0.0
    decimals = max(0, int(round(-math.log10(step_size)))) if step_size < 1 else 0
    return round(math.floor(qty / step_size + 1e-12) * step_size, decimals + 2)


def resample_closed_bars(bars_5m: pd.DataFrame, freq: str, now: pd.Timestamp) -> pd.DataFrame:
    """Resample 5m bars (indexed by bar OPEN time UTC) into strictly CLOSED bars at `now`.

    A resampled bar `[bucket_start, bucket_start + delta)` is closed iff `bucket_start + delta <= now`.
    """
    delta = pd.Timedelta(freq)
    five_m = pd.Timedelta(minutes=5)
    # Keep only 5m bars whose close time (open + 5m) <= now
    closed_5m = bars_5m[bars_5m.index + five_m <= now]
    if closed_5m.empty:
        return pd.DataFrame(columns=["open", "high", "low", "close", "volume"])
    agg = {"open": "first", "high": "max", "low": "min", "close": "last"}
    if "volume" in closed_5m.columns:
        agg["volume"] = "sum"
    resampled = closed_5m.resample(freq, label="left", closed="left").agg(agg).dropna(subset=["open", "high", "low", "close"])
    # Strict closure check: bucket end <= now
    return resampled[resampled.index + delta <= now]


def compute_h4_bias_arrays(o: np.ndarray, h: np.ndarray, lo: np.ndarray, c: np.ndarray, cfg: ArmandConfig) -> H4BiasResult | None:
    if len(c) < cfg.h4_bars:
        return None
    if len(c) > cfg.h4_bars:
        o, h, lo, c = o[-cfg.h4_bars:], h[-cfg.h4_bars:], lo[-cfg.h4_bars:], c[-cfg.h4_bars:]
    if cfg.h4_method == "close_only":
        net = float(c[-1] - c[0])
        rng = float(np.max(c) - np.min(c))
    else:
        net = float(c[-1] - o[0])
        rng = float(np.max(h) - np.min(lo))
    ratio = (net / rng) if rng > 0.0 else 0.0
    if ratio > cfg.h4_bias_threshold:
        bias = 1
    elif ratio < -cfg.h4_bias_threshold:
        bias = -1
    else:
        bias = 0
    return H4BiasResult(net=net, range_val=rng, ratio=ratio, bias=bias, bars_used=len(c))


def compute_h4_bias(h4_closed: pd.DataFrame, cfg: ArmandConfig) -> H4BiasResult | None:
    if len(h4_closed) < cfg.h4_bars:
        return None
    win = h4_closed.iloc[-cfg.h4_bars:]
    return compute_h4_bias_arrays(
        win["open"].to_numpy(dtype=float),
        win["high"].to_numpy(dtype=float),
        win["low"].to_numpy(dtype=float),
        win["close"].to_numpy(dtype=float),
        cfg,
    )


def compute_m15_window_arrays(
    o: np.ndarray, h: np.ndarray, lo: np.ndarray, c: np.ndarray, current_price: float, cfg: ArmandConfig
) -> M15WindowResult | None:
    if len(c) < cfg.m15_bars or current_price <= 0.0 or not math.isfinite(current_price):
        return None
    if len(c) > cfg.m15_bars:
        o, h, lo, c = o[-cfg.m15_bars:], h[-cfg.m15_bars:], lo[-cfg.m15_bars:], c[-cfg.m15_bars:]
    idx_hi = int(np.argmax(h))
    idx_lo = int(np.argmin(lo))
    win_hi = float(h[idx_hi])
    win_lo = float(lo[idx_lo])
    rng = win_hi - win_lo
    range_pct = rng / current_price if current_price > 0 else 0.0
    net = float(c[-1] - o[0])
    mom = (net / rng) if rng > 0.0 else 0.0
    mom_sign = 1 if mom > 0.0 else (-1 if mom < 0.0 else 0)
    return M15WindowResult(
        win_hi=win_hi,
        win_lo=win_lo,
        idx_hi=idx_hi,
        idx_lo=idx_lo,
        range_pct=range_pct,
        momentum_ratio=mom,
        momentum_sign=mom_sign,
        active=range_pct >= cfg.m15_min_range_pct,
        bars_used=len(c),
    )


def compute_m15_window(m15_closed: pd.DataFrame, current_price: float, cfg: ArmandConfig) -> M15WindowResult | None:
    if len(m15_closed) < cfg.m15_bars or current_price <= 0.0 or not math.isfinite(current_price):
        return None
    win = m15_closed.iloc[-cfg.m15_bars:]
    return compute_m15_window_arrays(
        win["open"].to_numpy(dtype=float),
        win["high"].to_numpy(dtype=float),
        win["low"].to_numpy(dtype=float),
        win["close"].to_numpy(dtype=float),
        current_price,
        cfg,
    )


def compute_poi_arrays(
    h: np.ndarray, lo: np.ndarray, m15_res: M15WindowResult, direction: int, cfg: ArmandConfig
) -> tuple[float | None, float | None, str | None]:
    if len(h) > cfg.m15_bars:
        h, lo = h[-cfg.m15_bars:], lo[-cfg.m15_bars:]
    n = len(h)
    if direction > 0:
        start = m15_res.idx_lo + (1 if cfg.poi_mode == "strict_after" else 0)
        if start >= n:
            return None, None, "aucune bougie M15 après win_lo (strict_after)"
        after_hi = float(np.max(h[start:]))
        if after_hi <= m15_res.win_lo:
            return None, after_hi, "impulsion haussière nulle (after_hi <= win_lo)"
        poi = after_hi - cfg.poi_retracement * (after_hi - m15_res.win_lo)
        return poi, after_hi, None
    if direction < 0:
        start = m15_res.idx_hi + (1 if cfg.poi_mode == "strict_after" else 0)
        if start >= n:
            return None, None, "aucune bougie M15 après win_hi (strict_after)"
        after_lo = float(np.min(lo[start:]))
        if m15_res.win_hi <= after_lo:
            return None, after_lo, "impulsion baissière nulle (win_hi <= after_lo)"
        poi = after_lo + cfg.poi_retracement * (m15_res.win_hi - after_lo)
        return poi, after_lo, None
    return None, None, "direction nulle"


def compute_poi(
    m15_closed: pd.DataFrame,
    m15_res: M15WindowResult,
    direction: int,
    cfg: ArmandConfig,
) -> tuple[float | None, float | None, str | None]:
    """Compute (poi, after_extreme, skip_reason) per Armand V5.2 formulas.

    Long:  POI = after_hi - 0.5 * (after_hi - win_lo)
    Short: POI = after_lo + 0.5 * (win_hi - after_lo)
    """
    win = m15_closed.iloc[-cfg.m15_bars:]
    return compute_poi_arrays(win["high"].to_numpy(dtype=float), win["low"].to_numpy(dtype=float), m15_res, direction, cfg)


def compute_exit_levels(
    symbol: str,
    direction: int,
    entry_price: float,
    cfg: ArmandConfig,
    spec: InstrumentSpec,
) -> tuple[float, float, float, float]:
    """Return (sl, be_trigger, tp1, tp2) rounded to tick_size, verified for side consistency."""
    d = cfg.effective_price_distances(symbol)
    sl = round_to_tick(entry_price * (1.0 - direction * d["sl_dist"]), spec.tick_size)
    be_trig = round_to_tick(entry_price * (1.0 + direction * d["be_dist"]), spec.tick_size)
    tp1 = round_to_tick(entry_price * (1.0 + direction * d["tp1_dist"]), spec.tick_size)
    tp2 = round_to_tick(entry_price * (1.0 + direction * d["tp2_dist"]), spec.tick_size)
    if direction > 0 and not (sl < entry_price < be_trig <= tp1 < tp2):
        raise ValueError(f"niveaux incohérents LONG {symbol}: sl={sl}, entry={entry_price}, tp1={tp1}, tp2={tp2}")
    if direction < 0 and not (tp2 < tp1 <= be_trig < entry_price < sl):
        raise ValueError(f"niveaux incohérents SHORT {symbol}: sl={sl}, entry={entry_price}, tp1={tp1}, tp2={tp2}")
    return sl, be_trig, tp1, tp2


def estimate_net_rr(symbol: str, is_market: bool, cfg: ArmandConfig, spec: InstrumentSpec) -> float:
    """Expected net reward-to-risk ratio after estimated round-trip fees, spread and slippage."""
    d = cfg.effective_price_distances(symbol)
    stress = cfg.cost_stress_mult
    entry_fee = (spec.taker_fee_bps if is_market else spec.maker_fee_bps) / 1e4
    tp_fee = (spec.maker_fee_bps if cfg.tp_is_maker else spec.taker_fee_bps) / 1e4
    sl_fee = spec.taker_fee_bps / 1e4
    half_spread = 0.5 * (spec.spread_bps * stress) / 1e4
    slip_entry = (spec.slippage_bps * stress) / 1e4 if is_market else 0.0
    slip_sl = (spec.slippage_bps * stress) / 1e4
    cost_win = entry_fee + tp_fee + (half_spread if is_market else 0.0) + slip_entry
    cost_loss = entry_fee + sl_fee + half_spread + (half_spread if is_market else 0.0) + slip_entry + slip_sl
    avg_tp = cfg.tp1_close_fraction * d["tp1_dist"] + (1.0 - cfg.tp1_close_fraction) * d["tp2_dist"]
    net_reward = max(0.0, avg_tp - cost_win)
    net_risk = d["sl_dist"] + cost_loss
    return (net_reward / net_risk) if net_risk > 0 else 0.0


def evaluate_symbol_arrays(
    symbol: str,
    now: datetime,
    current_price: float,
    h4_arrays: tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray],
    m15_arrays: tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray],
    cfg: ArmandConfig,
    spec: InstrumentSpec,
) -> SignalDecision:
    """Fast array-backed equivalent of `evaluate_symbol` (bit-for-bit identical)."""
    h4 = compute_h4_bias_arrays(*h4_arrays, cfg)
    if h4 is None:
        return SignalDecision(symbol, now, OrderAction.SKIP, 0, current_price, None, None, None, None, None, None, None, None, None, None, None, ("historique H4 insuffisant",))
    m15 = compute_m15_window_arrays(*m15_arrays, current_price, cfg)
    if m15 is None:
        return SignalDecision(symbol, now, OrderAction.SKIP, 0, current_price, None, None, None, None, None, None, h4, None, None, None, None, ("historique M15 insuffisant",))
    if not m15.active:
        return SignalDecision(symbol, now, OrderAction.SKIP, 0, current_price, None, None, None, None, None, None, h4, m15, None, None, None, ("range M15 inférieur à 0,4 %",))

    if h4.bias != 0:
        direction = h4.bias
    elif cfg.require_h4_non_neutral:
        return SignalDecision(symbol, now, OrderAction.SKIP, 0, current_price, None, None, None, None, None, None, h4, m15, None, None, None, ("biais H4 neutre (filtre H4 strict actif)",))
    else:
        direction = m15.momentum_sign

    if direction == 0:
        return SignalDecision(symbol, now, OrderAction.SKIP, 0, current_price, None, None, None, None, None, None, h4, m15, None, None, None, ("direction indéterminée (H4 neutre et momentum M15 nul)",))

    # ablation switches (defaults = original rules): the SAME moments are traded, only the side is changed
    if cfg.direction_mode == "inverse":
        direction = -direction
    elif cfg.direction_mode == "random":
        coin = hashlib.sha256(f"{symbol}|{now.isoformat()}".encode()).digest()[0]
        direction = 1 if coin % 2 == 0 else -1
    if cfg.entry_mode == "market_now":
        if estimate_net_rr(symbol, True, cfg, spec) < cfg.min_net_rr:   # same A8 filter as the original
            return SignalDecision(symbol, now, OrderAction.SKIP, direction, current_price, None, None, None, None, None, None, h4, m15, None, None, None, ("ratio R:R net dégradé",))
        entry_price = round_to_tick(current_price, spec.tick_size)
        sl, be_trig, tp1, tp2 = compute_exit_levels(symbol, direction, entry_price, cfg, spec)
        return SignalDecision(symbol, now, OrderAction.OPEN_MARKET, direction, current_price, None, entry_price, sl, be_trig, tp1, tp2,
                              h4, m15, None, None, None, ())

    poi, after_ext, poi_err = compute_poi_arrays(m15_arrays[1], m15_arrays[2], m15, direction, cfg)
    if poi is None or poi_err is not None:
        return SignalDecision(symbol, now, OrderAction.SKIP, direction, current_price, None, None, None, None, None, None, h4, m15, after_ext, None, None, (poi_err or "POI invalide",))

    if direction > 0 and not (poi < current_price):
        return SignalDecision(symbol, now, OrderAction.SKIP, direction, current_price, poi, None, None, None, None, None, h4, m15, after_ext, None, None, ("côté invalide : LONG exige POI < prix",))
    if direction < 0 and not (poi > current_price):
        return SignalDecision(symbol, now, OrderAction.SKIP, direction, current_price, poi, None, None, None, None, None, h4, m15, after_ext, None, None, ("côté invalide : SHORT exige POI > prix",))

    is_market = (
        (direction > 0 and current_price <= poi * (1.0 + cfg.market_band_pct))
        or (direction < 0 and current_price >= poi * (1.0 - cfg.market_band_pct))
    )
    if is_market:
        action = OrderAction.OPEN_MARKET
        entry_price = round_to_tick(current_price, spec.tick_size)
    else:
        action = OrderAction.PLACE_LIMIT
        raw_limit = poi * (1.0 - cfg.limit_offset_pct) if direction > 0 else poi * (1.0 + cfg.limit_offset_pct)
        entry_price = round_to_tick(raw_limit, spec.tick_size)
        if (direction > 0 and entry_price >= current_price) or (direction < 0 and entry_price <= current_price):
            action = OrderAction.OPEN_MARKET
            entry_price = round_to_tick(current_price, spec.tick_size)

    if action == OrderAction.PLACE_LIMIT and cfg.entry_mode == "market_only":
        return SignalDecision(symbol, now, OrderAction.SKIP, direction, current_price, poi, entry_price, None, None, None, None, h4, m15, after_ext, None, None, ("ablation : ordres limites désactivés",))
    if action == OrderAction.PLACE_LIMIT and abs(current_price - entry_price) / current_price > cfg.max_limit_distance_pct:
        return SignalDecision(symbol, now, OrderAction.SKIP, direction, current_price, poi, entry_price, None, None, None, None, h4, m15, after_ext, None, None, ("prix trop loin du POI limite (seuil A7)",))

    net_rr = estimate_net_rr(symbol, action == OrderAction.OPEN_MARKET, cfg, spec)
    d = cfg.effective_price_distances(symbol)
    structural_rr = None
    if after_ext is not None and entry_price > 0 and d["sl_dist"] > 0:
        structural_rr = max(0.0, (after_ext - entry_price) * direction / entry_price) / d["sl_dist"]

    if net_rr < cfg.min_net_rr:
        return SignalDecision(symbol, now, OrderAction.SKIP, direction, current_price, poi, entry_price, None, None, None, None, h4, m15, after_ext, structural_rr, net_rr, (f"ratio R:R net dégradé ({net_rr:.2f} < {cfg.min_net_rr:.2f})",))

    sl, be_trig, tp1, tp2 = compute_exit_levels(symbol, direction, entry_price, cfg, spec)
    return SignalDecision(
        symbol=symbol,
        at=now,
        action=action,
        direction=direction,
        price=current_price,
        poi=poi,
        entry_price=entry_price,
        sl_price=sl,
        be_trigger_price=be_trig,
        tp1_price=tp1,
        tp2_price=tp2,
        h4=h4,
        m15=m15,
        after_extreme=after_ext,
        structural_rr=structural_rr,
        net_rr=net_rr,
        reasons=("signal valide",),
    )


def evaluate_symbol(
    symbol: str,
    now: datetime,
    current_price: float,
    h4_closed: pd.DataFrame,
    m15_closed: pd.DataFrame,
    cfg: ArmandConfig,
    spec: InstrumentSpec,
) -> SignalDecision:
    """Evaluate one instrument on strictly closed H4 and M15 bars."""
    h4_win = h4_closed.iloc[-cfg.h4_bars:]
    m15_win = m15_closed.iloc[-cfg.m15_bars:]
    return evaluate_symbol_arrays(
        symbol,
        now,
        current_price,
        (
            h4_win["open"].to_numpy(dtype=float),
            h4_win["high"].to_numpy(dtype=float),
            h4_win["low"].to_numpy(dtype=float),
            h4_win["close"].to_numpy(dtype=float),
        ),
        (
            m15_win["open"].to_numpy(dtype=float),
            m15_win["high"].to_numpy(dtype=float),
            m15_win["low"].to_numpy(dtype=float),
            m15_win["close"].to_numpy(dtype=float),
        ),
        cfg,
        spec,
    )


def evaluate_resting_order_from_decision(
    order: RestingOrderSnapshot,
    current_price: float,
    decision: SignalDecision,
    cfg: ArmandConfig,
) -> OrderEvalResult:
    reasons: list[str] = []

    if decision.m15 is not None:
        if order.direction > 0 and current_price < decision.m15.win_lo:
            reasons.append("structure cassée : prix sous win_lo")
        elif order.direction < 0 and current_price > decision.m15.win_hi:
            reasons.append("structure cassée : prix au-dessus de win_hi")

    if decision.action == OrderAction.SKIP:
        reasons.extend(decision.reasons)
        return OrderEvalResult(OrderAction.CANCEL_ORDER, decision, tuple(reasons))

    if decision.direction != order.direction:
        reasons.append("direction inversée")
        return OrderEvalResult(
            OrderAction.OPEN_MARKET if decision.action == OrderAction.OPEN_MARKET else OrderAction.REPLACE_ORDER,
            decision,
            tuple(reasons),
        )

    if decision.action == OrderAction.OPEN_MARKET:
        reasons.append("prix entré dans la bande marché du POI")
        return OrderEvalResult(OrderAction.OPEN_MARKET, decision, tuple(reasons))

    if abs(current_price - order.limit_price) / current_price > cfg.max_limit_distance_pct:
        reasons.append("ordre au repos trop loin du prix")
        return OrderEvalResult(OrderAction.REPLACE_ORDER, decision, tuple(reasons))

    target_ref = decision.entry_price if cfg.reprice_compare_target == "limit" else decision.poi
    assert target_ref is not None
    drift = abs(target_ref - order.limit_price) / order.limit_price
    if drift > cfg.order_reprice_threshold_pct:
        reasons.append(f"POI déplacé de {drift * 100:.3f} % (> {cfg.order_reprice_threshold_pct * 100:.2f} %)")
        return OrderEvalResult(OrderAction.REPLACE_ORDER, decision, tuple(reasons))

    return OrderEvalResult(OrderAction.KEEP_ORDER, decision, ("ordre au repos conservé (écart <= 0,1 %)",))


def evaluate_resting_order(
    order: RestingOrderSnapshot,
    now: datetime,
    current_price: float,
    h4_closed: pd.DataFrame,
    m15_closed: pd.DataFrame,
    cfg: ArmandConfig,
    spec: InstrumentSpec,
) -> OrderEvalResult:
    """Re-evaluate an existing resting limit order every 10 minutes (PDF 'Ré-analyse à chaque run').

    Handles thesis breakdown (A6), direction reversal, price too far (A7), R:R degradation (A8),
    and POI displacement > 0.1 % (A5).
    """
    decision = evaluate_symbol(order.symbol, now, current_price, h4_closed, m15_closed, cfg, spec)
    return evaluate_resting_order_from_decision(order, current_price, decision, cfg)
