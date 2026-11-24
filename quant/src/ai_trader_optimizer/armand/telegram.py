"""ATO Telegram Signals — private Telegram signal publication engine (simulation / dry-run first).

Safety guarantees (non-negotiable):
  - `TELEGRAM_LIVE_BRIDGE_ENABLED` is permanently `False`: refuses to publish to any channel
    flagged as connected to live/demo execution.
  - Default transport is `SimulatedTelegramChannel` (local memory / JSONL file only, zero network).
  - Strict separation between:
      * `THEORETICAL_SIGNAL` (strategy intent: NEW_SIGNAL, MODIFY_ENTRY, CANCEL_ORDER)
      * `EXECUTION_CONFIRMATION` (observed fill/SL/BE/TP/close events)
      * `SAFETY_ALERT` (EMERGENCY_STOP)
  - Every published envelope carries unique `signal_id`, `event_id`, UTC `timestamp`, `expires_at`,
    `status`, deduplication ledger, staleness guard, and hash-chained `AuditJournal`.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone
from enum import StrEnum
from pathlib import Path
from typing import Any, Protocol

from ..frontier.execution import AuditJournal
from .state_machine import EngineEvent, EngineEventType, iso_utc

TELEGRAM_LIVE_BRIDGE_ENABLED: bool = False


class SignalCategory(StrEnum):
    THEORETICAL_SIGNAL = "THEORETICAL_SIGNAL"
    EXECUTION_CONFIRMATION = "EXECUTION_CONFIRMATION"
    SAFETY_ALERT = "SAFETY_ALERT"


class SignalStatus(StrEnum):
    PENDING = "PENDING"
    PUBLISHED = "PUBLISHED"
    DUPLICATE_BLOCKED = "DUPLICATE_BLOCKED"
    EXPIRED_BLOCKED = "EXPIRED_BLOCKED"
    INCOMPLETE_BLOCKED = "INCOMPLETE_BLOCKED"
    UNSUPPORTED_BY_RECEIVER = "UNSUPPORTED_BY_RECEIVER"
    SAFETY_BLOCKED = "SAFETY_BLOCKED"


class TelegramSafetyError(RuntimeError):
    """Raised when a channel target violates simulation/test-only safety locks."""


@dataclass(frozen=True)
class TelegramSignalEnvelope:
    """Canonical structured signal envelope before receiver-specific formatting."""

    event_id: str
    signal_id: str
    event_type: EngineEventType
    category: SignalCategory
    symbol: str
    direction: int                  # +1 BUY/LONG, -1 SELL/SHORT, 0 ALL/N/A
    timestamp: str                  # ISO-8601 UTC
    expires_at: str                 # ISO-8601 UTC
    status: SignalStatus
    payload: dict[str, Any] = field(default_factory=dict)
    parent_message_id: str | None = None
    idempotency_key: str = ""

    def is_expired(self, now: datetime) -> bool:
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        exp = datetime.fromisoformat(self.expires_at)
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        return now > exp


@dataclass(frozen=True)
class RenderedTelegramMessage:
    """Output of a receiver adapter (canonical or FXMateAdapter)."""

    ok: bool
    adapter_name: str
    text: str
    reply_to_message_id: str | None = None
    warnings: tuple[str, ...] = ()
    block_reason: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class PublishReceipt:
    status: SignalStatus
    event_id: str
    signal_id: str
    channel_id: str
    message_id: str | None
    text: str | None
    reason: str = ""
    warnings: tuple[str, ...] = ()


class SignalReceiverAdapter(Protocol):
    name: str

    def render(self, envelope: TelegramSignalEnvelope) -> RenderedTelegramMessage: ...


class CanonicalArmandFormatter:
    """Reference human-readable & machine-parseable formatter for test/audit private channels.

    Clearly labels theoretical signals vs execution confirmations vs emergency alerts.
    """

    name = "canonical-armand-v5.2"

    def render(self, env: TelegramSignalEnvelope) -> RenderedTelegramMessage:
        side = "BUY" if env.direction > 0 else ("SELL" if env.direction < 0 else "ALL")
        tag = {
            SignalCategory.THEORETICAL_SIGNAL: "[SIGNAL THÉORIQUE — NON EXÉCUTÉ]",
            SignalCategory.EXECUTION_CONFIRMATION: "[CONFIRMATION D'EXÉCUTION]",
            SignalCategory.SAFETY_ALERT: "[ALERTE SÉCURITÉ / ARRÊT D'URGENCE]",
        }[env.category]
        p = env.payload
        lines = [
            f"{tag} {env.event_type.value}",
            f"ID: {env.signal_id} | EVT: {env.event_id}",
            f"Instrument: {env.symbol} | Sens: {side}",
            f"Horodatage UTC: {env.timestamp} | Expire: {env.expires_at}",
        ]
        if env.event_type == EngineEventType.NEW_SIGNAL:
            lines.append(f"Type: {p.get('order_type', 'LIMIT')} | Entrée: {p.get('entry_price')}")
            lines.append(f"SL: {p.get('sl')} | BE déclencheur: {p.get('be_trigger')} | TP1 (50%): {p.get('tp1')} | TP2: {p.get('tp2')}")
            lines.append(f"Marge cible: {p.get('margin')} | Levier: x{p.get('leverage')} | Qté: {p.get('qty')}")
        elif env.event_type == EngineEventType.MODIFY_ENTRY:
            lines.append(f"Entrée: {p.get('old_entry')} -> {p.get('new_entry')} | SL: {p.get('sl')} | TP1: {p.get('tp1')} | TP2: {p.get('tp2')}")
            lines.append(f"Raison: {p.get('reason', '')}")
        elif env.event_type == EngineEventType.CANCEL_ORDER:
            lines.append(f"Ordre annulé: {p.get('order_id')} | Raison: {p.get('reason', '')}")
        elif env.event_type == EngineEventType.OPEN_CONFIRMED:
            lines.append(f"Position: {p.get('position_id')} | Prix rempli: {p.get('entry_price')} | Qté: {p.get('qty')}")
            lines.append(f"SL actif: {p.get('sl')} | TP1: {p.get('tp1')} | TP2: {p.get('tp2')}")
        elif env.event_type in (EngineEventType.MODIFY_SL, EngineEventType.MOVE_BREAK_EVEN):
            lines.append(f"SL modifié: {p.get('old_sl')} -> {p.get('new_sl')}")
        elif env.event_type == EngineEventType.PARTIAL_TP:
            lines.append(f"TP partiel 50% @ {p.get('exit_price')} | Qté fermée: {p.get('closed_qty')} | Reste: {p.get('remaining_qty')} | PnL net: {p.get('net_pnl')}")
        elif env.event_type in (EngineEventType.FINAL_TP_CLOSE, EngineEventType.LOSS_CLOSE, EngineEventType.LIQUIDATION_CLOSE):
            lines.append(f"Clôture ({p.get('reason')}) @ {p.get('exit_price')} | PnL net: {p.get('net_pnl')} | ROI marge: {p.get('roi_pct')}%")
        elif env.event_type == EngineEventType.EMERGENCY_STOP:
            lines.append(f"ARRÊT D'URGENCE : {p.get('reason', 'non précisé')}")
        return RenderedTelegramMessage(
            ok=True,
            adapter_name=self.name,
            text="\n".join(lines),
            reply_to_message_id=env.parent_message_id,
        )


class SimulatedTelegramChannel:
    """In-memory / local JSONL simulated private Telegram channel (ZERO network, ZERO real orders)."""

    def __init__(self, channel_id: str = "SIM_PRIVATE_TEST_CHANNEL", log_path: Path | None = None, connected_to_execution: bool = False):
        if connected_to_execution:
            raise TelegramSafetyError("canal relié à un système d'exécution réel : interdit par construction")
        self.channel_id = channel_id
        self.connected_to_execution = False
        self.log_path = Path(log_path) if log_path else None
        self.messages: list[dict[str, Any]] = []
        self._msg_seq = 0

    def send(self, text: str, reply_to_message_id: str | None = None, metadata: dict[str, Any] | None = None) -> str:
        self._msg_seq += 1
        mid = f"SIM-MSG-{self._msg_seq:06d}"
        record = {
            "message_id": mid,
            "channel_id": self.channel_id,
            "reply_to_message_id": reply_to_message_id,
            "text": text,
            "metadata": metadata or {},
            "simulated": True,
        }
        self.messages.append(record)
        if self.log_path is not None:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            with self.log_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        return mid


class GuardedTelegramTestTransport:
    """Placeholder transport for a disconnected private Telegram test channel (dry-run by default).

    Never reads hardcoded secrets, never permits a live-execution channel, and requires explicit
    `dry_run=False` plus `ATO_TELEGRAM_TEST_CHANNEL_ALLOWLIST` match for any non-simulated use.
    """

    def __init__(self, channel_id: str, *, dry_run: bool = True, connected_to_execution: bool = False):
        if connected_to_execution or TELEGRAM_LIVE_BRIDGE_ENABLED:
            raise TelegramSafetyError("publication vers un canal connecté à l'exécution interdite (TELEGRAM_LIVE_BRIDGE_ENABLED=False)")
        self.channel_id = channel_id
        self.dry_run = dry_run
        self.connected_to_execution = False
        self.dry_run_log: list[dict[str, Any]] = []
        self._seq = 0

    def send(self, text: str, reply_to_message_id: str | None = None, metadata: dict[str, Any] | None = None) -> str:
        if TELEGRAM_LIVE_BRIDGE_ENABLED or self.connected_to_execution:
            raise TelegramSafetyError("verrou sécurité Telegram déclenché")
        if self.dry_run:
            self._seq += 1
            mid = f"DRYRUN-{self._seq:06d}"
            self.dry_run_log.append(
                {"message_id": mid, "channel_id": self.channel_id, "reply_to": reply_to_message_id, "text": text, "metadata": metadata or {}}
            )
            return mid
        # Even outside dry-run, refuse unless explicitly allowlisted as a disconnected test channel
        allowed = {x.strip() for x in os.environ.get("ATO_TELEGRAM_TEST_CHANNEL_ALLOWLIST", "").split(",") if x.strip()}
        if self.channel_id not in allowed:
            raise TelegramSafetyError(
                f"canal {self.channel_id} absent de ATO_TELEGRAM_TEST_CHANNEL_ALLOWLIST : publication bloquée (fail-closed)"
            )
        raise TelegramSafetyError(
            "envoi réseau Telegram désactivé dans ce build de recherche ; utiliser le mode dry_run=True ou SimulatedTelegramChannel"
        )


def classify_event_category(event_type: EngineEventType, is_execution_confirmation: bool) -> SignalCategory:
    if event_type == EngineEventType.EMERGENCY_STOP:
        return SignalCategory.SAFETY_ALERT
    if event_type in (
        EngineEventType.OPEN_CONFIRMED,
        EngineEventType.MODIFY_SL,
        EngineEventType.MOVE_BREAK_EVEN,
        EngineEventType.PARTIAL_TP,
        EngineEventType.FINAL_TP_CLOSE,
        EngineEventType.LOSS_CLOSE,
        EngineEventType.LIQUIDATION_CLOSE,
    ):
        return SignalCategory.EXECUTION_CONFIRMATION
    if is_execution_confirmation:
        return SignalCategory.EXECUTION_CONFIRMATION
    return SignalCategory.THEORETICAL_SIGNAL


def envelope_from_engine_event(
    event: EngineEvent,
    *,
    ttl_seconds: int = 300,
    parent_message_id: str | None = None,
) -> TelegramSignalEnvelope:
    cat = classify_event_category(event.event_type, event.is_execution_confirmation)
    at_utc = event.at if event.at.tzinfo else event.at.replace(tzinfo=timezone.utc)
    expires_raw = event.payload.get("expires_at")
    expires_at = expires_raw if isinstance(expires_raw, str) else iso_utc(at_utc + timedelta(seconds=ttl_seconds))
    idem_src = json.dumps(
        {"sig": event.signal_id, "type": event.event_type.value, "sym": event.symbol, "dir": event.direction, "payload": event.payload},
        sort_keys=True,
        ensure_ascii=False,
    )
    idem = hashlib.sha256(idem_src.encode("utf-8")).hexdigest()[:16]
    return TelegramSignalEnvelope(
        event_id=event.event_id,
        signal_id=event.signal_id,
        event_type=event.event_type,
        category=cat,
        symbol=event.symbol,
        direction=event.direction,
        timestamp=iso_utc(at_utc),
        expires_at=expires_at,
        status=SignalStatus.PENDING,
        payload=dict(event.payload),
        parent_message_id=parent_message_id,
        idempotency_key=idem,
    )


def validate_envelope_completeness(env: TelegramSignalEnvelope) -> tuple[bool, str]:
    if not env.event_id or not env.signal_id or not env.symbol:
        return False, "identifiant ou symbole manquant"
    if env.event_type != EngineEventType.EMERGENCY_STOP and env.direction not in (1, -1):
        return False, "sens invalide (attendu +1 ou -1)"
    p = env.payload
    if env.event_type == EngineEventType.NEW_SIGNAL:
        for req in ("entry_price", "sl", "tp1", "tp2"):
            v = p.get(req)
            if v is None or not isinstance(v, (int, float)) or v <= 0:
                return False, f"champ obligatoire manquant ou invalide : {req}"
        entry, sl, tp1, tp2 = float(p["entry_price"]), float(p["sl"]), float(p["tp1"]), float(p["tp2"])
        if env.direction > 0 and not (sl < entry < tp1 < tp2):
            return False, "cohérence LONG violée (SL < entrée < TP1 < TP2)"
        if env.direction < 0 and not (tp2 < tp1 < entry < sl):
            return False, "cohérence SHORT violée (TP2 < TP1 < entrée < SL)"
    elif env.event_type == EngineEventType.MODIFY_ENTRY:
        if not p.get("new_entry") or not p.get("sl"):
            return False, "MODIFY_ENTRY incomplet (new_entry ou sl absent)"
    elif env.event_type in (EngineEventType.MODIFY_SL, EngineEventType.MOVE_BREAK_EVEN):
        if not p.get("new_sl"):
            return False, "nouveau SL absent"
    return True, "ok"


class TelegramSignalPublisher:
    """Deduplicating, staleness-checked, crash-safe Telegram signal publisher."""

    def __init__(
        self,
        channel: SimulatedTelegramChannel | GuardedTelegramTestTransport,
        adapter: SignalReceiverAdapter | None = None,
        *,
        state_path: Path | None = None,
        journal_path: Path | None = None,
    ):
        if getattr(channel, "connected_to_execution", True) or TELEGRAM_LIVE_BRIDGE_ENABLED:
            raise TelegramSafetyError("publication interdite vers un canal connecté à l'exécution")
        self.channel = channel
        self.adapter: SignalReceiverAdapter = adapter or CanonicalArmandFormatter()
        self.state_path = Path(state_path) if state_path else None
        self.journal = AuditJournal(journal_path) if journal_path else None
        self.published_event_ids: set[str] = set()
        self.published_idempotency_keys: set[str] = set()
        self.signal_root_message_id: dict[str, str] = {}
        if self.state_path and self.state_path.exists():
            self._load_state()

    def _save_state(self) -> None:
        if self.state_path is None:
            return
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "published_event_ids": sorted(self.published_event_ids)[-5000:],
            "published_idempotency_keys": sorted(self.published_idempotency_keys)[-5000:],
            "signal_root_message_id": dict(self.signal_root_message_id),
        }
        tmp = self.state_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, self.state_path)

    def _load_state(self) -> None:
        assert self.state_path is not None
        raw = json.loads(self.state_path.read_text(encoding="utf-8"))
        self.published_event_ids = set(raw.get("published_event_ids", []))
        self.published_idempotency_keys = set(raw.get("published_idempotency_keys", []))
        self.signal_root_message_id = dict(raw.get("signal_root_message_id", {}))

    def publish(self, envelope: TelegramSignalEnvelope, now: datetime) -> PublishReceipt:
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)

        # 1. Anti-duplicate (by event_id OR idempotency_key)
        if envelope.event_id in self.published_event_ids or (
            envelope.idempotency_key and envelope.idempotency_key in self.published_idempotency_keys
        ):
            self._audit(now, "duplicate_blocked", envelope, "événement déjà publié")
            return PublishReceipt(SignalStatus.DUPLICATE_BLOCKED, envelope.event_id, envelope.signal_id, self.channel.channel_id, None, None, "doublon bloqué")

        # 2. Anti-stale / expired guard (never blocks EMERGENCY_STOP!)
        if envelope.event_type != EngineEventType.EMERGENCY_STOP and envelope.is_expired(now):
            self._audit(now, "expired_blocked", envelope, "signal périmé")
            return PublishReceipt(SignalStatus.EXPIRED_BLOCKED, envelope.event_id, envelope.signal_id, self.channel.channel_id, None, None, "signal périmé")

        # 3. Completeness & price coherence guard
        complete, err = validate_envelope_completeness(envelope)
        if not complete:
            self._audit(now, "incomplete_blocked", envelope, err)
            return PublishReceipt(SignalStatus.INCOMPLETE_BLOCKED, envelope.event_id, envelope.signal_id, self.channel.channel_id, None, None, err)

        # Attach parent Telegram message ID automatically for follow-up events on the same signal
        if envelope.parent_message_id is None and envelope.signal_id in self.signal_root_message_id:
            envelope = TelegramSignalEnvelope(
                **{**asdict(envelope), "parent_message_id": self.signal_root_message_id[envelope.signal_id]}
            )

        # 4. Adapter rendering (receiver capability check)
        rendered = self.adapter.render(envelope)
        if not rendered.ok:
            self._audit(now, "unsupported_by_receiver", envelope, rendered.block_reason or "non pris en charge par l'adaptateur")
            return PublishReceipt(
                SignalStatus.UNSUPPORTED_BY_RECEIVER,
                envelope.event_id,
                envelope.signal_id,
                self.channel.channel_id,
                None,
                None,
                rendered.block_reason or "non pris en charge",
                rendered.warnings,
            )

        # 5. Write-ahead deduplication before sending (Frontier crash-safe pattern)
        self.published_event_ids.add(envelope.event_id)
        if envelope.idempotency_key:
            self.published_idempotency_keys.add(envelope.idempotency_key)
        self._save_state()

        mid = self.channel.send(rendered.text, reply_to_message_id=rendered.reply_to_message_id, metadata={
            "event_id": envelope.event_id,
            "signal_id": envelope.signal_id,
            "event_type": envelope.event_type.value,
            "category": envelope.category.value,
            "adapter": rendered.adapter_name,
            **rendered.metadata,
        })
        if envelope.event_type == EngineEventType.NEW_SIGNAL and envelope.signal_id not in self.signal_root_message_id:
            self.signal_root_message_id[envelope.signal_id] = mid
            self._save_state()

        self._audit(now, "published", envelope, f"msg={mid}", message_id=mid, adapter=rendered.adapter_name, warnings=list(rendered.warnings))
        return PublishReceipt(
            SignalStatus.PUBLISHED,
            envelope.event_id,
            envelope.signal_id,
            self.channel.channel_id,
            mid,
            rendered.text,
            "publié",
            rendered.warnings,
        )

    def _audit(self, now: datetime, action: str, env: TelegramSignalEnvelope, detail: str, **extra: Any) -> None:
        if self.journal:
            self.journal.write(
                now,
                f"telegram_{action}",
                event_id=env.event_id,
                signal_id=env.signal_id,
                event_type=env.event_type.value,
                category=env.category.value,
                symbol=env.symbol,
                detail=detail,
                **extra,
            )
