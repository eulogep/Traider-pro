"""Deterministic operational state machine for ATO Armand V5.2.

Manages:
  - 10-minute cadence signal evaluations
  - Resting limit orders (create, keep, cancel-and-replace, cancel, expire, partial/full fill)
  - Active isolated positions (initial SL -35% ROI, monotonic break-even at +35% ROI,
    50% partial TP at +50% ROI, final TP at +100%/+150% ROI, liquidation, manual/emergency close)
  - Crash-safe atomic JSON persistence and restart recovery (Frontier pattern)
  - Idempotent event deduplication & hash-chained AuditJournal (reused from ATO Frontier 0.2.0)

No live or demo broker orders are ever transmitted by this module.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta, timezone
from enum import StrEnum
from pathlib import Path
from typing import Any

from ..frontier.execution import AuditJournal
from .signals import (
    OrderAction,
    RestingOrderSnapshot,
    SignalDecision,
    compute_exit_levels,
    evaluate_resting_order,
    evaluate_symbol,
    floor_to_step,
    round_to_tick,
)
from .spec import ArmandConfig, InstrumentSpec, default_instruments


class EngineEventType(StrEnum):
    NEW_SIGNAL = "NEW_SIGNAL"
    MODIFY_ENTRY = "MODIFY_ENTRY"
    CANCEL_ORDER = "CANCEL_ORDER"
    OPEN_CONFIRMED = "OPEN_CONFIRMED"
    MODIFY_SL = "MODIFY_SL"
    MOVE_BREAK_EVEN = "MOVE_BREAK_EVEN"
    PARTIAL_TP = "PARTIAL_TP"
    FINAL_TP_CLOSE = "FINAL_TP_CLOSE"
    LOSS_CLOSE = "LOSS_CLOSE"
    LIQUIDATION_CLOSE = "LIQUIDATION_CLOSE"
    EMERGENCY_STOP = "EMERGENCY_STOP"


@dataclass
class PendingOrder:
    order_id: str
    signal_id: str
    symbol: str
    direction: int
    limit_price: float
    poi: float
    qty: float
    filled_qty: float
    margin_reserved: float
    sl_price: float
    be_trigger_price: float
    tp1_price: float
    tp2_price: float
    created_at: str
    updated_at: str
    expires_at: str
    reprice_count: int = 0

    def to_snapshot(self) -> RestingOrderSnapshot:
        return RestingOrderSnapshot(
            order_id=self.order_id,
            symbol=self.symbol,
            direction=self.direction,
            limit_price=self.limit_price,
            poi=self.poi,
            qty=self.qty - self.filled_qty,
            created_at=datetime.fromisoformat(self.created_at),
        )


@dataclass
class OpenPosition:
    position_id: str
    signal_id: str
    symbol: str
    direction: int
    entry_price: float
    initial_qty: float
    remaining_qty: float
    margin_allocated: float
    remaining_margin: float
    leverage: float
    sl_price: float
    be_trigger_price: float
    tp1_price: float
    tp2_price: float
    liquidation_price: float
    opened_at: str
    entry_is_maker: bool
    be_activated: bool = False
    tp1_executed: bool = False
    realized_pnl: float = 0.0
    entry_fee: float = 0.0
    fees_paid: float = 0.0
    funding_pnl: float = 0.0
    spread_cost: float = 0.0
    slippage_cost: float = 0.0


@dataclass(frozen=True)
class EngineEvent:
    event_id: str
    signal_id: str
    event_type: EngineEventType
    symbol: str
    direction: int
    at: datetime
    is_execution_confirmation: bool
    payload: dict[str, Any] = field(default_factory=dict)


def make_deterministic_id(prefix: str, *parts: Any) -> str:
    raw = "|".join(str(p) for p in parts)
    return f"{prefix}-{hashlib.sha256(raw.encode('utf-8')).hexdigest()[:12]}"


def iso_utc(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat()


def isolated_liquidation_price(entry: float, direction: int, leverage: float, mmr: float, tick_size: float) -> float:
    """Approximate isolated liquidation price where remaining margin hits maintenance margin."""
    adverse_frac = max(0.001, (1.0 / leverage) - mmr)
    raw = entry * (1.0 - direction * adverse_frac)
    return max(tick_size, round_to_tick(raw, tick_size))


class ArmandStateMachine:
    """Crash-safe deterministic state machine for Armand V5.2 execution lifecycle."""

    def __init__(
        self,
        cfg: ArmandConfig,
        instruments: dict[str, InstrumentSpec] | None = None,
        initial_balance: float = 10_000.0,
        state_path: Path | None = None,
        journal_path: Path | None = None,
    ):
        self.cfg = cfg
        self.instruments = instruments or default_instruments()
        self.balance = float(initial_balance)
        self.peak_equity = float(initial_balance)
        self.day: date | None = None
        self.day_start_equity = float(initial_balance)
        self.halted_reason: str | None = None
        self.paused_day: date | None = None
        self.portfolio_cooldown_until: datetime | None = None
        self.symbol_cooldown_until: dict[str, datetime] = {}
        self.consecutive_losses_portfolio = 0
        self.consecutive_losses_symbol: dict[str, int] = {}
        self.orders: dict[str, PendingOrder] = {}       # symbol -> PendingOrder (max 1)
        self.positions: dict[str, OpenPosition] = {}    # symbol -> OpenPosition (max 1)
        self.seen_events: set[str] = set()
        self.closed_trades: list[dict[str, Any]] = []
        self.state_path = Path(state_path) if state_path else None
        self.journal = AuditJournal(journal_path) if journal_path else None
        self._seq = 0

    # ---------- Persistence & Restart ----------
    def save_state(self) -> None:
        if self.state_path is None:
            return
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "variant_id": self.cfg.variant_id,
            "config_hash": self.cfg.config_hash(),
            "balance": self.balance,
            "peak_equity": self.peak_equity,
            "day": self.day.isoformat() if self.day else None,
            "day_start_equity": self.day_start_equity,
            "halted_reason": self.halted_reason,
            "paused_day": self.paused_day.isoformat() if self.paused_day else None,
            "portfolio_cooldown_until": iso_utc(self.portfolio_cooldown_until) if self.portfolio_cooldown_until else None,
            "symbol_cooldown_until": {k: iso_utc(v) for k, v in self.symbol_cooldown_until.items()},
            "consecutive_losses_portfolio": self.consecutive_losses_portfolio,
            "consecutive_losses_symbol": dict(self.consecutive_losses_symbol),
            "orders": {k: asdict(v) for k, v in self.orders.items()},
            "positions": {k: asdict(v) for k, v in self.positions.items()},
            "seen_events": sorted(self.seen_events)[-2000:],
            "seq": self._seq,
        }
        tmp = self.state_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, self.state_path)

    def load_state(self, now: datetime) -> bool:
        if self.state_path is None or not self.state_path.exists():
            return False
        raw = json.loads(self.state_path.read_text(encoding="utf-8"))
        self.balance = float(raw["balance"])
        self.peak_equity = float(raw["peak_equity"])
        self.day = date.fromisoformat(raw["day"]) if raw.get("day") else None
        self.day_start_equity = float(raw["day_start_equity"])
        self.halted_reason = raw.get("halted_reason")
        self.paused_day = date.fromisoformat(raw["paused_day"]) if raw.get("paused_day") else None
        self.portfolio_cooldown_until = (
            datetime.fromisoformat(raw["portfolio_cooldown_until"]) if raw.get("portfolio_cooldown_until") else None
        )
        self.symbol_cooldown_until = {
            k: datetime.fromisoformat(v) for k, v in raw.get("symbol_cooldown_until", {}).items()
        }
        self.consecutive_losses_portfolio = int(raw.get("consecutive_losses_portfolio", 0))
        self.consecutive_losses_symbol = {k: int(v) for k, v in raw.get("consecutive_losses_symbol", {}).items()}
        self.orders = {k: PendingOrder(**v) for k, v in raw.get("orders", {}).items()}
        self.positions = {k: OpenPosition(**v) for k, v in raw.get("positions", {}).items()}
        self.seen_events = set(raw.get("seen_events", []))
        self._seq = int(raw.get("seq", 0))
        if self.journal:
            self.journal.write(now, "resume", orders=len(self.orders), positions=len(self.positions), halted=self.halted_reason)
        return True

    # ---------- Accounting & Margin ----------
    def locked_margin(self) -> float:
        pos_m = sum(p.remaining_margin for p in self.positions.values())
        ord_m = sum(o.margin_reserved for o in self.orders.values())
        return pos_m + ord_m

    def unrealized_pnl(self, mark_prices: dict[str, float]) -> float:
        total = 0.0
        for sym, pos in self.positions.items():
            px = mark_prices.get(sym, pos.entry_price)
            total += (px - pos.entry_price) * pos.direction * pos.remaining_qty
        return total

    def equity(self, mark_prices: dict[str, float]) -> float:
        return self.balance + self.unrealized_pnl(mark_prices)

    def free_margin(self, mark_prices: dict[str, float]) -> float:
        # Isolated wallet: free margin = realized balance - locked margin + min(0, uPnL) conservatively
        return max(0.0, self.balance - self.locked_margin())

    def gross_exposure(self, mark_prices: dict[str, float]) -> float:
        pos_notional = sum(p.remaining_qty * mark_prices.get(s, p.entry_price) for s, p in self.positions.items())
        ord_notional = sum((o.qty - o.filled_qty) * o.limit_price for o in self.orders.values())
        return pos_notional + ord_notional

    def _emit(
        self,
        event_type: EngineEventType,
        signal_id: str,
        symbol: str,
        direction: int,
        at: datetime,
        is_exec: bool,
        payload: dict[str, Any],
    ) -> EngineEvent:
        self._seq += 1
        eid = make_deterministic_id("EVT", self.cfg.variant_id, self._seq, event_type.value, signal_id, symbol, iso_utc(at))
        self.seen_events.add(eid)
        ev = EngineEvent(eid, signal_id, event_type, symbol, direction, at, is_exec, payload)
        if self.journal:
            self.journal.write(
                at,
                event_type.value,
                event_id=eid,
                signal_id=signal_id,
                symbol=symbol,
                direction=direction,
                execution=is_exec,
                **payload,
            )
        return ev

    # ---------- Risk surveillance ----------
    def mark_account(self, now: datetime, mark_prices: dict[str, float]) -> list[EngineEvent]:
        events: list[EngineEvent] = []
        eq = self.equity(mark_prices)
        if self.day is None or now.date() != self.day:
            self.day = now.date()
            self.day_start_equity = eq
            if self.paused_day and self.paused_day < self.day:
                self.paused_day = None
        if eq > self.peak_equity:
            self.peak_equity = eq

        if self.cfg.max_drawdown_halt_pct is not None and self.peak_equity > 0:
            dd = (self.peak_equity - eq) / self.peak_equity
            if dd >= self.cfg.max_drawdown_halt_pct and self.halted_reason is None:
                events.extend(self.emergency_stop(now, f"drawdown maximal atteint ({dd * 100:.2f} %)", mark_prices))
                return events

        if self.cfg.max_daily_loss_pct is not None and self.day_start_equity > 0:
            day_loss = (self.day_start_equity - eq) / self.day_start_equity
            if day_loss >= self.cfg.max_daily_loss_pct and self.paused_day != self.day:
                self.paused_day = self.day
                # Cancel all resting orders when daily loss pause triggers
                for sym in list(self.orders):
                    events.append(self.cancel_order(sym, now, "limite de perte journalière atteinte"))
        return events

    def can_open_new_exposure(self, symbol: str, now: datetime, required_margin: float, new_notional: float, mark_prices: dict[str, float]) -> tuple[bool, str]:
        if self.halted_reason:
            return False, f"moteur arrêté : {self.halted_reason}"
        if self.paused_day == now.date():
            return False, "pause journalière active"
        if self.portfolio_cooldown_until and now < self.portfolio_cooldown_until:
            return False, "cooldown série de pertes portefeuille actif"
        sym_cd = self.symbol_cooldown_until.get(symbol)
        if sym_cd and now < sym_cd:
            return False, f"cooldown série de pertes actif sur {symbol}"
        if symbol in self.positions or symbol in self.orders:
            return False, "exposition déjà présente sur ce symbole (renfort interdit)"
        if len(self.positions) + len(self.orders) >= self.cfg.max_concurrent_positions:
            return False, f"plafond de positions/ordres simultanés atteint ({self.cfg.max_concurrent_positions})"
        if required_margin <= 0 or self.free_margin(mark_prices) + 1e-9 < required_margin:
            return False, "marge libre insuffisante"
        eq = max(self.equity(mark_prices), 1e-9)
        if (self.locked_margin() + required_margin) / eq > self.cfg.max_total_margin_fraction + 1e-9:
            return False, "plafond de marge totale dépassé"
        if (self.gross_exposure(mark_prices) + new_notional) / eq > self.cfg.max_gross_exposure + 1e-9:
            return False, "plafond d'exposition brute dépassé"
        return True, "ok"

    def compute_order_sizing(self, symbol: str, price: float) -> tuple[float, float, str | None]:
        """Compute (qty, required_margin, error) per Armand V5.2: (4% balance * leverage) / price."""
        spec = self.instruments[symbol]
        if self.balance <= 0 or price <= 0:
            return 0.0, 0.0, "solde ou prix invalide"
        base = self.balance if self.cfg.sizing_capital is None else self.cfg.sizing_capital   # research unit: fixed size
        target_margin = base * self.cfg.margin_fraction
        target_notional = target_margin * self.cfg.leverage
        qty = floor_to_step(target_notional / price, spec.step_size)
        if qty < spec.min_qty:
            return 0.0, 0.0, f"quantité {qty} < min_qty {spec.min_qty}"
        actual_notional = qty * price
        if actual_notional < spec.min_notional:
            return 0.0, 0.0, f"notionnel {actual_notional:.2f} < min_notional {spec.min_notional:.2f}"
        actual_margin = actual_notional / self.cfg.leverage
        return qty, actual_margin, None

    # ---------- Order & Position Transitions ----------
    def place_limit_order(self, decision: SignalDecision, now: datetime, mark_prices: dict[str, float]) -> list[EngineEvent]:
        assert decision.entry_price is not None and decision.poi is not None
        assert decision.sl_price is not None and decision.be_trigger_price is not None
        assert decision.tp1_price is not None and decision.tp2_price is not None
        qty, margin, err = self.compute_order_sizing(decision.symbol, decision.entry_price)
        if err:
            return []
        ok, _ = self.can_open_new_exposure(decision.symbol, now, margin, qty * decision.entry_price, mark_prices)
        if not ok:
            return []
        sid = make_deterministic_id("SIG", self.cfg.variant_id, decision.symbol, decision.direction, iso_utc(now))
        oid = make_deterministic_id("ORD", sid, decision.entry_price)
        expires = now + timedelta(minutes=self.cfg.cadence_minutes * 2)
        order = PendingOrder(
            order_id=oid,
            signal_id=sid,
            symbol=decision.symbol,
            direction=decision.direction,
            limit_price=decision.entry_price,
            poi=decision.poi,
            qty=qty,
            filled_qty=0.0,
            margin_reserved=margin,
            sl_price=decision.sl_price,
            be_trigger_price=decision.be_trigger_price,
            tp1_price=decision.tp1_price,
            tp2_price=decision.tp2_price,
            created_at=iso_utc(now),
            updated_at=iso_utc(now),
            expires_at=iso_utc(expires),
        )
        self.orders[decision.symbol] = order
        self.save_state()
        return [
            self._emit(
                EngineEventType.NEW_SIGNAL,
                sid,
                decision.symbol,
                decision.direction,
                now,
                False,
                {
                    "order_type": "LIMIT",
                    "order_id": oid,
                    "entry_price": order.limit_price,
                    "poi": order.poi,
                    "qty": order.qty,
                    "margin": round(margin, 4),
                    "leverage": self.cfg.leverage,
                    "sl": order.sl_price,
                    "be_trigger": order.be_trigger_price,
                    "tp1": order.tp1_price,
                    "tp2": order.tp2_price,
                    "expires_at": order.expires_at,
                },
            )
        ]

    def cancel_order(self, symbol: str, now: datetime, reason: str) -> EngineEvent:
        order = self.orders.pop(symbol)
        self.save_state()
        return self._emit(
            EngineEventType.CANCEL_ORDER,
            order.signal_id,
            symbol,
            order.direction,
            now,
            False,
            {"order_id": order.order_id, "old_limit": order.limit_price, "reason": reason},
        )

    def replace_limit_order(self, decision: SignalDecision, now: datetime, reason: str, mark_prices: dict[str, float]) -> list[EngineEvent]:
        old = self.orders.pop(decision.symbol)
        assert decision.entry_price is not None and decision.poi is not None
        qty, margin, err = self.compute_order_sizing(decision.symbol, decision.entry_price)
        if err:
            self.save_state()
            return [
                self._emit(
                    EngineEventType.CANCEL_ORDER,
                    old.signal_id,
                    decision.symbol,
                    old.direction,
                    now,
                    False,
                    {"order_id": old.order_id, "reason": f"{reason} ; replacement impossible ({err})"},
                )
            ]
        ok, refuse_reason = self.can_open_new_exposure(decision.symbol, now, margin, qty * decision.entry_price, mark_prices)
        if not ok:
            self.save_state()
            return [
                self._emit(
                    EngineEventType.CANCEL_ORDER,
                    old.signal_id,
                    decision.symbol,
                    old.direction,
                    now,
                    False,
                    {"order_id": old.order_id, "reason": f"{reason} ; replacement refusé ({refuse_reason})"},
                )
            ]
        assert decision.sl_price is not None and decision.be_trigger_price is not None
        assert decision.tp1_price is not None and decision.tp2_price is not None
        new_sid = old.signal_id if decision.direction == old.direction else make_deterministic_id("SIG", self.cfg.variant_id, decision.symbol, decision.direction, iso_utc(now))
        new_oid = make_deterministic_id("ORD", new_sid, decision.entry_price, old.reprice_count + 1)
        expires = now + timedelta(minutes=self.cfg.cadence_minutes * 2)
        new_order = PendingOrder(
            order_id=new_oid,
            signal_id=new_sid,
            symbol=decision.symbol,
            direction=decision.direction,
            limit_price=decision.entry_price,
            poi=decision.poi,
            qty=qty,
            filled_qty=0.0,
            margin_reserved=margin,
            sl_price=decision.sl_price,
            be_trigger_price=decision.be_trigger_price,
            tp1_price=decision.tp1_price,
            tp2_price=decision.tp2_price,
            created_at=old.created_at if decision.direction == old.direction else iso_utc(now),
            updated_at=iso_utc(now),
            expires_at=iso_utc(expires),
            reprice_count=old.reprice_count + 1,
        )
        self.orders[decision.symbol] = new_order
        self.save_state()
        if decision.direction == old.direction:
            return [
                self._emit(
                    EngineEventType.MODIFY_ENTRY,
                    new_sid,
                    decision.symbol,
                    decision.direction,
                    now,
                    False,
                    {
                        "old_order_id": old.order_id,
                        "new_order_id": new_oid,
                        "old_entry": old.limit_price,
                        "new_entry": new_order.limit_price,
                        "sl": new_order.sl_price,
                        "tp1": new_order.tp1_price,
                        "tp2": new_order.tp2_price,
                        "reason": reason,
                        "expires_at": new_order.expires_at,
                    },
                )
            ]
        # Direction reversed -> explicit cancel + new signal
        return [
            self._emit(EngineEventType.CANCEL_ORDER, old.signal_id, decision.symbol, old.direction, now, False, {"order_id": old.order_id, "reason": reason}),
            self._emit(
                EngineEventType.NEW_SIGNAL,
                new_sid,
                decision.symbol,
                decision.direction,
                now,
                False,
                {
                    "order_type": "LIMIT",
                    "order_id": new_oid,
                    "entry_price": new_order.limit_price,
                    "poi": new_order.poi,
                    "qty": new_order.qty,
                    "margin": round(margin, 4),
                    "leverage": self.cfg.leverage,
                    "sl": new_order.sl_price,
                    "be_trigger": new_order.be_trigger_price,
                    "tp1": new_order.tp1_price,
                    "tp2": new_order.tp2_price,
                    "expires_at": new_order.expires_at,
                },
            ),
        ]

    def open_position(
        self,
        symbol: str,
        direction: int,
        fill_price: float,
        qty: float,
        now: datetime,
        *,
        signal_id: str,
        is_maker: bool,
        spread_cost: float = 0.0,
        slippage_cost: float = 0.0,
    ) -> list[EngineEvent]:
        spec = self.instruments[symbol]
        if symbol in self.positions:
            return []
        sl, be_trig, tp1, tp2 = compute_exit_levels(symbol, direction, fill_price, self.cfg, spec)
        notional = qty * fill_price
        margin = notional / self.cfg.leverage
        fee_bps = spec.maker_fee_bps if is_maker else spec.taker_fee_bps
        entry_fee = notional * (fee_bps / 1e4)
        self.balance -= entry_fee
        liq_px = isolated_liquidation_price(fill_price, direction, self.cfg.leverage, spec.maintenance_margin_rate, spec.tick_size)
        pid = make_deterministic_id("POS", signal_id, symbol, iso_utc(now))
        pos = OpenPosition(
            position_id=pid,
            signal_id=signal_id,
            symbol=symbol,
            direction=direction,
            entry_price=fill_price,
            initial_qty=qty,
            remaining_qty=qty,
            margin_allocated=margin,
            remaining_margin=margin,
            leverage=self.cfg.leverage,
            sl_price=sl,
            be_trigger_price=be_trig,
            tp1_price=tp1,
            tp2_price=tp2,
            liquidation_price=liq_px,
            opened_at=iso_utc(now),
            entry_is_maker=is_maker,
            entry_fee=entry_fee,
            fees_paid=entry_fee,
            spread_cost=spread_cost,
            slippage_cost=slippage_cost,
        )
        self.positions[symbol] = pos
        self.save_state()
        return [
            self._emit(
                EngineEventType.OPEN_CONFIRMED,
                signal_id,
                symbol,
                direction,
                now,
                True,
                {
                    "position_id": pid,
                    "entry_price": fill_price,
                    "qty": qty,
                    "margin": round(margin, 4),
                    "leverage": self.cfg.leverage,
                    "is_maker": is_maker,
                    "entry_fee": round(entry_fee, 6),
                    "sl": sl,
                    "be_trigger": be_trig,
                    "tp1": tp1,
                    "tp2": tp2,
                    "liquidation_price": liq_px,
                },
            )
        ]

    def move_sl_to_break_even(self, symbol: str, now: datetime) -> EngineEvent | None:
        pos = self.positions.get(symbol)
        if pos is None or pos.be_activated:
            return None
        spec = self.instruments[symbol]
        be_price = round_to_tick(
            pos.entry_price * (1.0 + pos.direction * (self.cfg.be_fee_buffer_bps / 1e4)),
            spec.tick_size,
        )
        # Monotonic invariant: SL NEVER moves backward
        if (pos.direction > 0 and be_price <= pos.sl_price) or (pos.direction < 0 and be_price >= pos.sl_price):
            return None
        old_sl = pos.sl_price
        pos.sl_price = be_price
        pos.be_activated = True
        self.save_state()
        return self._emit(
            EngineEventType.MOVE_BREAK_EVEN,
            pos.signal_id,
            symbol,
            pos.direction,
            now,
            True,
            {"position_id": pos.position_id, "old_sl": old_sl, "new_sl": be_price},
        )

    def modify_sl(self, symbol: str, new_sl: float, now: datetime, reason: str) -> EngineEvent | None:
        """Tighten SL only (strictly monotonic: SL never widens)."""
        pos = self.positions.get(symbol)
        if pos is None:
            return None
        spec = self.instruments[symbol]
        candidate = round_to_tick(new_sl, spec.tick_size)
        if (pos.direction > 0 and candidate <= pos.sl_price) or (pos.direction < 0 and candidate >= pos.sl_price):
            return None
        old_sl = pos.sl_price
        pos.sl_price = candidate
        self.save_state()
        return self._emit(
            EngineEventType.MODIFY_SL,
            pos.signal_id,
            symbol,
            pos.direction,
            now,
            True,
            {"position_id": pos.position_id, "old_sl": old_sl, "new_sl": candidate, "reason": reason},
        )

    def apply_partial_tp(self, symbol: str, exit_price: float, now: datetime) -> EngineEvent | None:
        pos = self.positions.get(symbol)
        if pos is None or pos.tp1_executed:
            return None
        spec = self.instruments[symbol]
        close_qty = floor_to_step(pos.initial_qty * self.cfg.tp1_close_fraction, spec.step_size)
        if close_qty < spec.min_qty or (pos.remaining_qty - close_qty) < spec.min_qty:
            return None
        gross = (exit_price - pos.entry_price) * pos.direction * close_qty
        fee_bps = spec.maker_fee_bps if self.cfg.tp_is_maker else spec.taker_fee_bps
        fee = (close_qty * exit_price) * (fee_bps / 1e4)
        net = gross - fee
        frac = close_qty / pos.remaining_qty
        released_margin = pos.remaining_margin * frac
        pos.remaining_qty = round(pos.remaining_qty - close_qty, spec.qty_decimals + 2)
        pos.remaining_margin = max(0.0, pos.remaining_margin - released_margin)
        pos.realized_pnl += net
        pos.fees_paid += fee
        pos.tp1_executed = True
        self.balance += net
        self.save_state()
        return self._emit(
            EngineEventType.PARTIAL_TP,
            pos.signal_id,
            symbol,
            pos.direction,
            now,
            True,
            {
                "position_id": pos.position_id,
                "exit_price": exit_price,
                "closed_qty": close_qty,
                "remaining_qty": pos.remaining_qty,
                "gross_pnl": round(gross, 6),
                "fee": round(fee, 6),
                "net_pnl": round(net, 6),
            },
        )

    def close_position(
        self,
        symbol: str,
        exit_price: float,
        now: datetime,
        reason: str,
        *,
        is_maker: bool = False,
        is_liquidation: bool = False,
        spread_cost: float = 0.0,
        slippage_cost: float = 0.0,
    ) -> EngineEvent | None:
        pos = self.positions.pop(symbol, None)
        if pos is None:
            return None
        spec = self.instruments[symbol]
        gross = (exit_price - pos.entry_price) * pos.direction * pos.remaining_qty
        if is_liquidation:
            fee = (pos.remaining_qty * exit_price) * (spec.liquidation_fee_bps / 1e4)
            # Isolated margin caps the loss on the remaining slice to -remaining_margin
            net_slice = max(-pos.remaining_margin, gross - fee)
        else:
            fee_bps = spec.maker_fee_bps if is_maker else spec.taker_fee_bps
            fee = (pos.remaining_qty * exit_price) * (fee_bps / 1e4)
            net_slice = gross - fee
            # Isolated margin floor on extreme gap beyond liquidation
            if self.cfg.enable_liquidation and net_slice < -pos.remaining_margin:
                net_slice = -pos.remaining_margin

        self.balance += net_slice
        trade_net_pnl = pos.realized_pnl + net_slice - pos.entry_fee + pos.funding_pnl
        roi_on_margin = (trade_net_pnl / pos.margin_allocated) if pos.margin_allocated > 0 else 0.0

        # Update loss streaks
        if trade_net_pnl < 0:
            self.consecutive_losses_portfolio += 1
            self.consecutive_losses_symbol[symbol] = self.consecutive_losses_symbol.get(symbol, 0) + 1
            if (
                self.cfg.max_consecutive_losses_portfolio is not None
                and self.consecutive_losses_portfolio >= self.cfg.max_consecutive_losses_portfolio
                and self.cfg.loss_cooldown_minutes > 0
            ):
                self.portfolio_cooldown_until = now + timedelta(minutes=self.cfg.loss_cooldown_minutes)
            if (
                self.cfg.max_consecutive_losses_symbol is not None
                and self.consecutive_losses_symbol[symbol] >= self.cfg.max_consecutive_losses_symbol
                and self.cfg.symbol_cooldown_minutes > 0
            ):
                self.symbol_cooldown_until[symbol] = now + timedelta(minutes=self.cfg.symbol_cooldown_minutes)
        else:
            self.consecutive_losses_portfolio = 0
            self.consecutive_losses_symbol[symbol] = 0

        self.closed_trades.append(
            {
                "position_id": pos.position_id,
                "signal_id": pos.signal_id,
                "symbol": symbol,
                "direction": pos.direction,
                "opened_at": pos.opened_at,
                "closed_at": iso_utc(now),
                "entry_price": pos.entry_price,
                "exit_price": exit_price,
                "initial_qty": pos.initial_qty,
                "margin_allocated": round(pos.margin_allocated, 6),
                "leverage": pos.leverage,
                "entry_is_maker": pos.entry_is_maker,
                "be_activated": pos.be_activated,
                "tp1_executed": pos.tp1_executed,
                "reason": reason,
                "is_liquidation": is_liquidation,
                "fees_paid": round(pos.fees_paid + fee, 6),
                "funding_pnl": round(pos.funding_pnl, 6),
                "spread_cost": round(pos.spread_cost + spread_cost, 6),
                "slippage_cost": round(pos.slippage_cost + slippage_cost, 6),
                "net_pnl": round(trade_net_pnl, 6),
                "roi_on_margin": round(roi_on_margin, 6),
                "balance_after": round(self.balance, 6),
            }
        )
        self.save_state()

        if is_liquidation:
            etype = EngineEventType.LIQUIDATION_CLOSE
        elif reason == "tp2":
            etype = EngineEventType.FINAL_TP_CLOSE
        elif trade_net_pnl > 0:
            etype = EngineEventType.FINAL_TP_CLOSE
        else:
            etype = EngineEventType.LOSS_CLOSE

        return self._emit(
            etype,
            pos.signal_id,
            symbol,
            pos.direction,
            now,
            True,
            {
                "position_id": pos.position_id,
                "entry_price": pos.entry_price,
                "exit_price": exit_price,
                "reason": reason,
                "net_pnl": round(trade_net_pnl, 4),
                "roi_pct": round(roi_on_margin * 100.0, 2),
                "fees": round(pos.fees_paid + fee, 4),
                "funding": round(pos.funding_pnl, 4),
                "balance_after": round(self.balance, 4),
            },
        )

    def apply_funding(self, symbol: str, funding_rate: float, mark_price: float) -> float:
        """Apply 8h perpetual futures funding settlement.

        Positive funding rate: longs pay shorts. Negative funding rate: shorts pay longs.
        """
        pos = self.positions.get(symbol)
        if pos is None or not self.cfg.enable_funding:
            return 0.0
        notional = pos.remaining_qty * mark_price
        cashflow = -pos.direction * notional * funding_rate
        pos.funding_pnl += cashflow
        self.balance += cashflow
        return cashflow

    def emergency_stop(self, now: datetime, reason: str, mark_prices: dict[str, float]) -> list[EngineEvent]:
        self.halted_reason = reason
        events: list[EngineEvent] = []
        for sym in list(self.orders):
            events.append(self.cancel_order(sym, now, f"arrêt d'urgence : {reason}"))
        for sym in list(self.positions):
            px = mark_prices.get(sym, self.positions[sym].entry_price)
            ev = self.close_position(sym, px, now, "emergency_stop", is_maker=False)
            if ev is not None:
                events.append(ev)
        events.append(
            self._emit(
                EngineEventType.EMERGENCY_STOP,
                make_deterministic_id("HALT", self.cfg.variant_id, iso_utc(now)),
                "ALL",
                0,
                now,
                True,
                {"reason": reason, "balance": round(self.balance, 4)},
            )
        )
        self.save_state()
        return events

    def on_10m_cycle(
        self,
        now: datetime,
        current_prices: dict[str, float],
        h4_by_sym: dict[str, Any],
        m15_by_sym: dict[str, Any],
    ) -> list[EngineEvent]:
        """Run one 10-minute operational evaluation cycle across all 8 Armand symbols.

        Returns theoretical signals & order-management events (fills/SL/TP are handled on ticks/bars).
        """
        events: list[EngineEvent] = []
        events.extend(self.mark_account(now, current_prices))
        if self.halted_reason:
            return events

        for sym in self.cfg.symbols:
            if sym not in current_prices or sym not in h4_by_sym or sym not in m15_by_sym:
                continue
            px = current_prices[sym]
            spec = self.instruments[sym]
            # Rule: 1 exposure per symbol — if position open, skip detection
            if sym in self.positions:
                continue
            if sym in self.orders:
                ev_res = evaluate_resting_order(self.orders[sym].to_snapshot(), now, px, h4_by_sym[sym], m15_by_sym[sym], self.cfg, spec)
                if ev_res.action == OrderAction.KEEP_ORDER:
                    continue
                if ev_res.action == OrderAction.CANCEL_ORDER:
                    events.append(self.cancel_order(sym, now, "; ".join(ev_res.reasons)))
                elif ev_res.action == OrderAction.REPLACE_ORDER:
                    events.extend(self.replace_limit_order(ev_res.decision, now, "; ".join(ev_res.reasons), current_prices))
                elif ev_res.action == OrderAction.OPEN_MARKET:
                    events.append(self.cancel_order(sym, now, "; ".join(ev_res.reasons)))
                    # Market signal emitted for immediate execution by simulator/broker adapter
                    events.extend(self._emit_market_signal(ev_res.decision, now, current_prices))
            else:
                dec = evaluate_symbol(sym, now, px, h4_by_sym[sym], m15_by_sym[sym], self.cfg, spec)
                if dec.action == OrderAction.PLACE_LIMIT:
                    events.extend(self.place_limit_order(dec, now, current_prices))
                elif dec.action == OrderAction.OPEN_MARKET:
                    events.extend(self._emit_market_signal(dec, now, current_prices))
        return events

    def _emit_market_signal(self, decision: SignalDecision, now: datetime, mark_prices: dict[str, float]) -> list[EngineEvent]:
        assert decision.entry_price is not None
        qty, margin, err = self.compute_order_sizing(decision.symbol, decision.entry_price)
        if err:
            return []
        ok, _ = self.can_open_new_exposure(decision.symbol, now, margin, qty * decision.entry_price, mark_prices)
        if not ok:
            return []
        sid = make_deterministic_id("SIG", self.cfg.variant_id, decision.symbol, decision.direction, iso_utc(now))
        expires = now + timedelta(minutes=2)
        return [
            self._emit(
                EngineEventType.NEW_SIGNAL,
                sid,
                decision.symbol,
                decision.direction,
                now,
                False,
                {
                    "order_type": "MARKET",
                    "entry_price": decision.entry_price,
                    "poi": decision.poi,
                    "qty": qty,
                    "margin": round(margin, 4),
                    "leverage": self.cfg.leverage,
                    "sl": decision.sl_price,
                    "be_trigger": decision.be_trigger_price,
                    "tp1": decision.tp1_price,
                    "tp2": decision.tp2_price,
                    "expires_at": iso_utc(expires),
                },
            )
        ]
