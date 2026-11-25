"""Strategy-agnostic trade signals, published through the EXISTING Telegram and FX Mate components.

Any strategy (Frontier lab, Armand engine, a future one) describes what it wants with a `TradeSignal` and its life
events with `SignalEvent`; this module turns them into the canonical `TelegramSignalEnvelope` of
`armand.telegram`, so that the same deduplicating, expiring, journaled publisher and the same receiver adapters
(`CanonicalArmandFormatter`, `FXMateAdapter`) serve every strategy. Nothing is re-implemented here.

Safety is inherited, not re-declared: `TELEGRAM_LIVE_BRIDGE_ENABLED` is False and the publisher refuses any channel
flagged as connected to an execution account. `dry_run` only ever uses `SimulatedTelegramChannel` (memory or a
local JSONL file, no network).
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from ..armand.state_machine import EngineEventType
from ..armand.telegram import (
    PublishReceipt,
    RenderedTelegramMessage,
    SignalCategory,
    SignalReceiverAdapter,
    SignalStatus,
    SimulatedTelegramChannel,
    TelegramSignalEnvelope,
    TelegramSignalPublisher,
)

ORDER_TYPES = ("MARKET", "LIMIT")
# life events a strategy may emit after the signal itself, and the payload each needs
EVENT_FIELDS: dict[EngineEventType, tuple[str, ...]] = {
    EngineEventType.MODIFY_ENTRY: ("new_entry", "sl"),
    EngineEventType.CANCEL_ORDER: ("reason",),
    EngineEventType.OPEN_CONFIRMED: ("fill_price", "qty"),
    EngineEventType.MODIFY_SL: ("new_sl",),
    EngineEventType.MOVE_BREAK_EVEN: ("new_sl",),
    EngineEventType.PARTIAL_TP: ("exit_price", "closed_fraction"),
    EngineEventType.FINAL_TP_CLOSE: ("exit_price",),
    EngineEventType.LOSS_CLOSE: ("exit_price",),
    EngineEventType.EMERGENCY_STOP: ("reason",),
}
EXECUTION_EVENTS = {EngineEventType.OPEN_CONFIRMED, EngineEventType.PARTIAL_TP, EngineEventType.FINAL_TP_CLOSE,
                    EngineEventType.LOSS_CLOSE, EngineEventType.MODIFY_SL, EngineEventType.MOVE_BREAK_EVEN}


class SignalError(ValueError):
    pass


def _utc(t: datetime) -> datetime:
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


@dataclass(frozen=True)
class TradeSignal:
    """What a strategy proposes. Prices are the strategy's own; the receiver decides nothing silently."""

    strategy_id: str
    symbol: str                         # the strategy's symbol (mapping to a broker symbol is the adapter's job)
    side: int                           # +1 buy / long, -1 sell / short
    order_type: str                     # "MARKET" | "LIMIT"
    entry: float
    stop: float
    targets: tuple[tuple[float, float], ...]   # ((price, fraction of the position), …), nearest first, fractions sum to 1
    created_at: datetime
    valid_for: timedelta = timedelta(minutes=5)
    risk_pct: float | None = None       # intended loss at the stop, fraction of capital (for the risk-parity guard)
    note: str = ""

    def signal_id(self) -> str:
        key = json.dumps([self.strategy_id, self.symbol, self.side, self.order_type, round(self.entry, 10), round(self.stop, 10),
                          [list(t) for t in self.targets], _utc(self.created_at).isoformat()])
        return f"{self.strategy_id}-{hashlib.sha256(key.encode()).hexdigest()[:12]}"

    def validate(self) -> None:
        if self.side not in (1, -1):
            raise SignalError("sens invalide (+1 ou -1)")
        if self.order_type not in ORDER_TYPES:
            raise SignalError(f"type d'ordre invalide : {self.order_type}")
        if not self.targets:
            raise SignalError("au moins un objectif est requis")
        prices = [p for p, _ in self.targets]
        if any(p <= 0 for p in (self.entry, self.stop, *prices)):
            raise SignalError("prix nul ou négatif")
        if abs(sum(f for _, f in self.targets) - 1.0) > 1e-9:
            raise SignalError("les fractions des objectifs doivent faire 100 %")
        ordered = [self.stop, self.entry, *prices]
        if self.side < 0:
            ordered = list(reversed(ordered))
        if any(b <= a for a, b in zip(ordered, ordered[1:], strict=False)):
            raise SignalError("incohérence : il faut stop < entrée < objectifs croissants (achat), l'inverse en vente")


@dataclass(frozen=True)
class SignalEvent:
    """A life event of a published signal (modification, cancellation, fill, stop moved, partial or final exit…)."""

    signal_id: str
    symbol: str
    side: int
    event_type: EngineEventType
    at: datetime
    payload: dict[str, Any] = field(default_factory=dict)
    valid_for: timedelta = timedelta(minutes=5)


def _envelope(event_id: str, signal_id: str, event_type: EngineEventType, category: SignalCategory, symbol: str, side: int,
              at: datetime, valid_for: timedelta, payload: dict) -> TelegramSignalEnvelope:
    at = _utc(at)
    idem = hashlib.sha256(json.dumps([signal_id, event_type.value, symbol, side, payload], sort_keys=True, default=str).encode()).hexdigest()[:16]
    return TelegramSignalEnvelope(event_id=event_id, signal_id=signal_id, event_type=event_type, category=category, symbol=symbol,
                                  direction=side, timestamp=at.isoformat(), expires_at=(at + valid_for).isoformat(),
                                  status=SignalStatus.PENDING, payload=payload, idempotency_key=idem)


def signal_envelope(sig: TradeSignal) -> TelegramSignalEnvelope:
    """The NEW_SIGNAL envelope. The first target is `tp1`, the last `tp2` (the shape the existing adapters read)."""
    sig.validate()
    sid = sig.signal_id()
    payload = {"order_type": sig.order_type, "entry_price": sig.entry, "sl": sig.stop, "tp1": sig.targets[0][0],
               "tp2": sig.targets[-1][0], "targets": [list(t) for t in sig.targets], "strategy_id": sig.strategy_id,
               "intended_risk_pct": sig.risk_pct, "note": sig.note}
    if len(sig.targets) == 1:
        # one target: the envelope check wants tp1 < tp2 (long). tp1 is the REAL target (single-TP adapters publish
        # tp1); tp2 is a technical value 0.01 % further, flagged so that nobody reads it as a second target
        t = sig.targets[0][0]
        payload["tp2"] = t + (t - sig.entry) * 1e-4 if t != sig.entry else t
        payload["single_target"] = True
    return _envelope(f"{sid}-NEW", sid, EngineEventType.NEW_SIGNAL, SignalCategory.THEORETICAL_SIGNAL, sig.symbol, sig.side,
                     sig.created_at, sig.valid_for, payload)


def event_envelope(ev: SignalEvent) -> TelegramSignalEnvelope:
    need = EVENT_FIELDS.get(ev.event_type)
    if need is None:
        raise SignalError(f"type d'événement non géré : {ev.event_type}")
    missing = [k for k in need if ev.payload.get(k) in (None, "")]
    if missing:
        raise SignalError(f"{ev.event_type.value} incomplet : {', '.join(missing)}")
    cat = (SignalCategory.SAFETY_ALERT if ev.event_type == EngineEventType.EMERGENCY_STOP
           else SignalCategory.EXECUTION_CONFIRMATION if ev.event_type in EXECUTION_EVENTS else SignalCategory.THEORETICAL_SIGNAL)
    eid = f"{ev.signal_id}-{ev.event_type.value}-{_utc(ev.at).strftime('%Y%m%dT%H%M%S')}"
    return _envelope(eid, ev.signal_id, ev.event_type, cat, ev.symbol, ev.side, ev.at, ev.valid_for, dict(ev.payload))


class GenericSignalFormatter:
    """Strategy-agnostic, human-readable format for a private TEST channel. It labels what is a theoretical signal,
    what is an execution confirmation and what is a safety alert, lists every target with its fraction, and shows
    no field the strategy did not give. It is not a receiver syntax (FX Mate has its own adapter)."""

    name = "ato-generic-v1"
    TAGS = {SignalCategory.THEORETICAL_SIGNAL: "[SIGNAL THÉORIQUE — NON EXÉCUTÉ]",
            SignalCategory.EXECUTION_CONFIRMATION: "[CONFIRMATION D'EXÉCUTION]",
            SignalCategory.SAFETY_ALERT: "[ALERTE SÉCURITÉ]"}

    def render(self, env: TelegramSignalEnvelope) -> RenderedTelegramMessage:
        side = {1: "ACHAT", -1: "VENTE"}.get(env.direction, "TOUS")
        p = env.payload
        lines = [f"{self.TAGS[env.category]} {env.event_type.value}", f"Signal : {env.signal_id}",
                 f"{env.symbol} · {side} · {env.timestamp} (expire {env.expires_at})"]
        if env.event_type == EngineEventType.NEW_SIGNAL:
            lines.append(f"{p.get('order_type')} · entrée {p.get('entry_price')} · stop {p.get('sl')}")
            for i, (price, frac) in enumerate(p.get("targets") or [[p.get("tp2"), 1.0]], 1):
                lines.append(f"objectif {i} : {price} ({frac * 100:.0f} %)")
            if p.get("intended_risk_pct") is not None:
                lines.append(f"risque prévu au stop : {p['intended_risk_pct'] * 100:.2f} % du capital")
            if p.get("strategy_id"):
                lines.append(f"stratégie : {p['strategy_id']}")
        else:
            lines += [f"{k} : {v}" for k, v in p.items() if v not in (None, "")]
        return RenderedTelegramMessage(ok=True, adapter_name=self.name, text="\n".join(lines),
                                       reply_to_message_id=env.parent_message_id)


@dataclass
class DryRunResult:
    receipts: list[PublishReceipt]
    messages: list[dict]


def dry_run(items: list[TradeSignal | SignalEvent], now: datetime, *, adapter: SignalReceiverAdapter | None = None,
            log_path: Path | None = None, state_path: Path | None = None, journal_path: Path | None = None) -> DryRunResult:
    """Publishes into a SIMULATED channel only. Returns every receipt (published, blocked, duplicate, expired)."""
    channel = SimulatedTelegramChannel("SIM_PLATFORM_DRY_RUN", log_path=log_path, connected_to_execution=False)
    pub = TelegramSignalPublisher(channel, adapter or GenericSignalFormatter(), state_path=state_path, journal_path=journal_path)
    receipts = []
    for it in items:
        env = signal_envelope(it) if isinstance(it, TradeSignal) else event_envelope(it)
        receipts.append(pub.publish(env, now))
    return DryRunResult(receipts, list(getattr(channel, "messages", [])))
