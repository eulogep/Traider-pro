"""Frontier — generic robot in SIMULATION mode: strategy interface, order pipeline, simulated broker, audit journal.

Nothing here can reach a real broker: the only broker implemented is `SimBroker`. The pipeline is the specification
the MQL5 robot must follow, step by step, and every step leaves a line in a hash-chained journal:

    signal → duplicate check → validation → fresh quote → RISK ENGINE → write-ahead state → order → confirmation
           → stop verified on the broker side → position tracked → reconciliation at every tick → close → journal

Rules that make it safe to restart and safe to lose the connection:
  - a signal id is written to the state BEFORE the order leaves; a signal already known is never sent again;
  - when the answer to an order is lost, the outcome is UNKNOWN: nothing is resent, the next reconciliation decides;
  - a position found on the account that the robot does not know halts it (a human must look);
  - a position without a stop on the broker side is closed at once;
  - a real account, an unexpected account or a disabled trading permission halts the robot before anything else.
Local protections stop working when the terminal is off or disconnected: only the broker-side stop remains then.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
from dataclasses import asdict, dataclass, replace
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Protocol

import numpy as np
import pandas as pd

from .risk import Account, Position, Proposal, Quote, RiskEngine, SymbolSpec

RETRYABLE = ("requote", "price_changed")
MAX_ATTEMPTS = 2
MAX_SIGNAL_AGE = timedelta(minutes=2)


class BrokerError(RuntimeError):
    pass


class ConnectionLost(BrokerError):
    """The request may or may not have been executed."""


@dataclass(frozen=True)
class OrderResult:
    status: str                   # "filled" | "partial" | "rejected"
    reason: str = ""
    position_id: str | None = None
    lots: float = 0.0
    price: float = 0.0


class Strategy(Protocol):
    id: str

    def on_bar(self, symbol: str, bars: pd.DataFrame, now: datetime) -> Proposal | None: ...


class DonchianReference:
    """Reference strategy for technical tests only. It has NO demonstrated edge (EXP-0007 rejected its family)."""

    def __init__(self, n: int = 20, atr_n: int = 14, stop_atr: float = 2.0):
        self.id, self.n, self.atr_n, self.stop_atr = "ref-donchian", n, atr_n, stop_atr

    def on_bar(self, symbol: str, bars: pd.DataFrame, now: datetime) -> Proposal | None:
        if len(bars) < max(self.n, self.atr_n) + 2:
            return None
        h, lo, c = bars["high"].to_numpy(), bars["low"].to_numpy(), bars["close"].to_numpy()
        prev = c[-self.atr_n - 1:-1]                                   # true range, as MetaTrader's iATR (fixed 2026-11-19)
        atr = float(np.mean(np.maximum(h[-self.atr_n:], prev) - np.minimum(lo[-self.atr_n:], prev)))
        side = 1 if c[-1] > h[-self.n - 1:-1].max() else -1 if c[-1] < lo[-self.n - 1:-1].min() else 0
        if side == 0 or atr <= 0:
            return None
        return Proposal(f"{self.id}:{symbol}:{bars.index[-1].isoformat()}", self.id, symbol, side, float(c[-1] - side * self.stop_atr * atr), None, now)


class SimBroker:
    """Deterministic simulated broker with fault injection. Like a real one it is NOT idempotent: the same request
    sent twice opens two positions, so duplicate prevention has to be proven on the robot's side."""

    def __init__(self, specs: dict[str, SymbolSpec], balance: float = 10_000.0, info: dict | None = None):
        self.specs, self.balance, self.connected = specs, balance, True
        self.info = info or {"server": "SIMULATION", "account": "sim-0001", "currency": "USD", "real": False, "trade_allowed": True}
        self.quotes: dict[str, Quote] = {}
        self.open: list[Position] = []
        self.history: dict[str, dict] = {}
        self.faults: list[str] = []
        self.sent: list[dict] = []      # every order request received, executed or not
        self._n = 0

    def _need(self) -> None:
        if not self.connected:
            raise ConnectionLost("connexion perdue")

    def account_info(self) -> dict:
        self._need()
        return dict(self.info)

    def quote(self, symbol: str) -> Quote | None:
        self._need()
        return self.quotes.get(symbol)

    def _value(self, p: Position) -> float:
        q = self.quotes[p.symbol]
        return ((q.bid if p.side > 0 else q.ask) - p.entry) * p.side * p.lots * self.specs[p.symbol].contract_size

    def equity(self) -> float:
        self._need()
        return self.balance + sum(self._value(p) for p in self.open)

    def positions(self) -> list[Position]:
        self._need()
        return [replace(p) for p in self.open]

    def closed_pnl(self, position_id: str) -> float | None:
        return self.history.get(position_id, {}).get("pnl")

    def set_quote(self, symbol: str, bid: float, ask: float, time: datetime) -> None:
        """A new price. Stops and targets resting at the broker are executed here, at the quoted price (gaps included)."""
        self.quotes[symbol] = Quote(symbol, bid, ask, time)
        for p in [x for x in self.open if x.symbol == symbol]:
            out = bid if p.side > 0 else ask
            if p.stop is not None and (out - p.stop) * p.side <= 0:
                self._close(p, "stop")
            elif p.target is not None and (out - p.target) * p.side >= 0:
                self._close(p, "target")

    def _close(self, p: Position, reason: str) -> float:
        pnl = self._value(p)
        self.balance += pnl
        self.open.remove(p)
        self.history[p.id] = {"pnl": pnl, "reason": reason}
        return pnl

    def send(self, symbol: str, side: int, lots: float, stop: float, target: float | None, comment: str) -> OrderResult:
        self._need()
        self.sent.append({"symbol": symbol, "side": side, "lots": lots, "comment": comment})
        fault = self.faults.pop(0) if self.faults else ""
        if fault == "disconnect_before":
            self.connected = False
            raise ConnectionLost("connexion perdue avant l'envoi")
        if fault.startswith("reject:"):
            return OrderResult("rejected", fault[7:])
        spec, q = self.specs[symbol], self.quotes[symbol]
        price = q.ask if side > 0 else q.bid
        steps = lots / spec.volume_step
        if lots < spec.volume_min or lots > spec.volume_max or abs(steps - round(steps)) > 1e-6:
            return OrderResult("rejected", "invalid_volume")
        if abs(price - stop) < spec.min_stop:
            return OrderResult("rejected", "invalid_stops")
        if lots * spec.contract_size * price * spec.margin_rate > self.equity():
            return OrderResult("rejected", "no_money")
        filled = max(spec.volume_min, math.floor(lots / 2 / spec.volume_step) * spec.volume_step) if fault == "partial" else lots
        self._n += 1
        pos = Position(f"P{self._n}", symbol, side, round(filled, 8), price, None if fault == "no_stop" else stop, comment, target)
        self.open.append(pos)
        if fault == "disconnect_after":
            self.connected = False
            raise ConnectionLost("réponse perdue : l'ordre a pu être exécuté")
        return OrderResult("partial" if filled < lots else "filled", "", pos.id, pos.lots, price)

    def set_stop(self, position_id: str, stop: float) -> None:
        self._need()
        if self.faults and self.faults[0] == "stop_refused":
            self.faults.pop(0)
            raise BrokerError("modification du stop refusée")
        next(p for p in self.open if p.id == position_id).stop = stop

    def close(self, position_id: str) -> float:
        self._need()
        if self.faults and self.faults[0] == "close_refused":
            self.faults.pop(0)
            raise BrokerError("clôture refusée")
        pos = next((p for p in self.open if p.id == position_id), None)
        if pos is None:
            raise BrokerError("position inconnue")
        return self._close(pos, "closed")


class AuditJournal:
    """Append-only, hash-chained record of every decision: why an order was sent, refused or left alone."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._last: dict | None = None

    def entries(self) -> list[dict]:
        out, prev = [], "0" * 64
        if self.path.exists():
            for n, line in enumerate(self.path.read_text(encoding="utf-8").splitlines(), 1):
                e = json.loads(line)
                body = {k: v for k, v in e.items() if k != "hash"}
                if e["prev"] != prev or e["seq"] != n or e["hash"] != hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False).encode()).hexdigest():
                    raise BrokerError(f"journal d'audit altéré à la ligne {n}")
                out.append(e)
                prev = e["hash"]
        return out

    def write(self, at: datetime, event: str, **fields) -> None:
        if self._last is None and self.path.exists():
            entries = self.entries()        # a restart re-reads and verifies the whole chain once
            self._last = entries[-1] if entries else None
        last = self._last
        e = {"seq": (last["seq"] + 1) if last else 1, "prev": last["hash"] if last else "0" * 64, "at": at.isoformat(), "event": event, **fields}
        e["hash"] = hashlib.sha256(json.dumps(e, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(e, sort_keys=True, ensure_ascii=False) + "\n")
        self._last = e


class Robot:
    def __init__(self, broker, engine: RiskEngine, strategies: list, journal: AuditJournal, state_path: Path, expected: dict,
                 halt_file: Path | None = None):
        self.broker, self.engine, self.strategies, self.journal = broker, engine, strategies, journal
        self.state_path, self.expected, self.halt_file = Path(state_path), expected, halt_file
        self.signals: dict[str, str] = {}      # signal id → pending | filled | refused | rejected | not_executed
        self.tracked: dict[str, str] = {}      # position id → signal id
        self.acct: Account | None = None
        self.offline = False

    # ---- state ----
    def _save(self) -> None:
        a = self.acct
        state = {"signals": self.signals, "tracked": self.tracked, "peak_equity": a.peak_equity, "day": a.day.isoformat(),
                 "day_start_equity": a.day_start_equity, "halted": a.halted, "paused_day": a.paused_day.isoformat() if a.paused_day else None,
                 "consecutive_losses": a.consecutive_losses, "orders_today": a.orders_today}
        tmp = self.state_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(state, ensure_ascii=False, sort_keys=True), encoding="utf-8")
        os.replace(tmp, self.state_path)  # atomic: a crash leaves the previous state, never half a file

    def _halt(self, now: datetime, reason: str) -> None:
        if not self.acct.halted:
            self.acct.halted = reason
            self.journal.write(now, "halt", reason=reason)
        self._save()

    def start(self, now: datetime) -> None:
        """Start or restart. The saved state wins over memory; the account is verified before anything else."""
        equity = self.broker.equity()
        self.acct = Account(equity, equity, now.date(), equity)
        if self.state_path.exists():
            s = json.loads(self.state_path.read_text(encoding="utf-8"))
            self.signals, self.tracked = s["signals"], s["tracked"]
            self.acct.peak_equity = max(s["peak_equity"], equity)
            self.acct.halted, self.acct.consecutive_losses = s["halted"], s["consecutive_losses"]
            self.acct.paused_day = date.fromisoformat(s["paused_day"]) if s["paused_day"] else None
            if s["day"] == now.date().isoformat():
                self.acct.day_start_equity = s["day_start_equity"]
                self.acct.orders_today = s.get("orders_today", 0)   # a restart does not give a new daily allowance
            self.journal.write(now, "resume", signals=len(self.signals), positions=len(self.tracked))
        else:
            self.journal.write(now, "start", equity=equity)
        info = self.broker.account_info()
        if info.get("real"):
            self._halt(now, "compte réel : refusé par construction")
        elif any(info.get(k) != v for k, v in self.expected.items()):
            self._halt(now, "compte différent de celui attendu")
        elif not info.get("trade_allowed"):
            self._halt(now, "trading non autorisé sur ce compte")
        self.reconcile(now)
        self._save()

    # ---- the pipeline ----
    def on_bar(self, symbol: str, bars: pd.DataFrame, now: datetime) -> list[str]:
        return [self.submit(p, now) for s in self.strategies if (p := s.on_bar(symbol, bars, now)) is not None]

    def submit(self, p: Proposal, now: datetime) -> str:
        log = lambda outcome, **kw: (self.journal.write(now, "signal", id=p.signal_id, strategy=p.strategy, symbol=p.symbol, side=p.side, outcome=outcome, **kw), outcome)[1]  # noqa: E731
        if p.signal_id in self.signals:
            return log("duplicate", known_as=self.signals[p.signal_id])
        if not (now - MAX_SIGNAL_AGE <= p.time <= now) or p.stop is None or not math.isfinite(p.stop):
            self.signals[p.signal_id] = "refused"
            self._save()
            return log("refused", reasons=["signal invalide ou trop ancien"])
        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                quote = self.broker.quote(p.symbol)
            except ConnectionLost:
                return log("no_connection")      # nothing was sent and nothing is remembered: a later bar may signal again
            decision = self.engine.check(p, self.acct, quote, now)
            if not decision.allowed:
                self.signals[p.signal_id] = "refused"
                self._save()
                return log("refused", reasons=list(decision.reasons))
            self.signals[p.signal_id] = "pending"
            self.acct.orders_today += 1           # counted before the order leaves: a lost answer still counts
            self._save()                          # write-ahead: after a crash the signal is known and will not be resent
            try:
                res = self.broker.send(p.symbol, p.side, decision.lots, p.stop, p.target, p.signal_id)
            except ConnectionLost:
                return log("unknown", lots=decision.lots)   # the next tick notes the outage, the next reconciliation settles the order
            if res.status == "rejected":
                if res.reason in RETRYABLE and attempt < MAX_ATTEMPTS:
                    self.journal.write(now, "retry", id=p.signal_id, reason=res.reason, attempt=attempt)
                    continue
                self.signals[p.signal_id] = "rejected"
                self._save()
                return log("rejected", reason=res.reason, attempts=attempt)
            self.signals[p.signal_id] = "filled"
            self.tracked[res.position_id] = p.signal_id
            self._save()
            log(res.status, lots=res.lots, asked=decision.lots, price=res.price, risk=round(decision.risk_amount, 2), position=res.position_id)
            self.reconcile(now)
            return res.status
        return "rejected"

    # ---- surveillance ----
    def on_tick(self, now: datetime) -> None:
        if self.acct.day > now.date():
            return self._halt(now, "horloge revenue en arrière")
        if self.halt_file is not None and self.halt_file.exists() and not self.acct.halted:
            self.kill(now, "arrêt d'urgence demandé")
        try:
            equity = self.broker.equity()
        except ConnectionLost:
            if not self.offline:
                self.offline = True
                self.journal.write(now, "offline", note="aucune décision ; seuls les stops du courtier protègent les positions")
            return
        if self.offline:
            self.offline = False
            self.journal.write(now, "online")
        self.reconcile(now)
        if "flatten" in self.engine.mark(self.acct, equity, now) or self.acct.halted:
            self.flatten(now, self.acct.halted or "limite de perte journalière")
        self._save()

    def reconcile(self, now: datetime) -> None:
        """Make the state agree with the account. The account is the truth; the robot never invents a position."""
        try:
            live = {p.id: p for p in self.broker.positions()}
        except ConnectionLost:
            return
        for pos in live.values():
            if pos.id not in self.tracked:
                if self.signals.get(pos.signal_id) == "pending":      # the answer was lost, the order was executed
                    self.tracked[pos.id], self.signals[pos.signal_id] = pos.signal_id, "filled"
                    self.journal.write(now, "adopted", id=pos.signal_id, position=pos.id, lots=pos.lots)
                else:
                    self._halt(now, f"position inconnue sur le compte : {pos.id}")
        for sid, status in list(self.signals.items()):
            if status == "pending" and sid not in {p.signal_id for p in live.values()}:
                self.signals[sid] = "not_executed"                    # never resent: the signal is stale by now
                self.journal.write(now, "not_executed", id=sid)
        for pid in [x for x in self.tracked if x not in live]:
            pnl = self.broker.closed_pnl(pid)
            self.engine.record_close(self.acct, pnl if pnl is not None else 0.0)
            self.journal.write(now, "closed", position=pid, id=self.tracked.pop(pid), pnl=None if pnl is None else round(pnl, 2))
        self.acct.positions = [p for p in live.values() if p.id in self.tracked]
        for pos in self.acct.positions:
            if pos.stop is None:                                      # a position must never live without a broker-side stop
                self.journal.write(now, "stop_missing", position=pos.id)
                self._close(now, pos.id, "stop absent chez le courtier")
        self._save()

    def _close(self, now: datetime, position_id: str, reason: str) -> bool:
        try:
            pnl = self.broker.close(position_id)
        except BrokerError as exc:
            self.journal.write(now, "close_failed", position=position_id, reason=reason, error=str(exc))
            return False                                              # retried at the next tick: a close is never abandoned
        self.engine.record_close(self.acct, pnl)
        self.journal.write(now, "closed", position=position_id, id=self.tracked.pop(position_id, None), pnl=round(pnl, 2), reason=reason)
        self.acct.positions = [p for p in self.acct.positions if p.id != position_id]
        return True

    def flatten(self, now: datetime, reason: str) -> None:
        for pid in list(self.tracked):
            self._close(now, pid, reason)

    def kill(self, now: datetime, reason: str) -> None:
        """Emergency stop: no new entry until a human clears the halt, every tracked position is closed."""
        self._halt(now, reason)
        self.flatten(now, reason)
        self._save()


def run_simulation(robot: Robot, broker: SimBroker, symbol: str, bars: pd.DataFrame, lookback: int = 60, start: int = 0,
                   stop: int | None = None) -> dict:
    """Drive the robot through bars [start, stop) (bid OHLC + spread); earlier bars only serve as history.
    It exercises the plumbing; the lab simulator measures results."""
    robot.start(bars.index[start].to_pydatetime())
    for i in range(start, len(bars) if stop is None else stop):
        row, t = bars.iloc[i], bars.index[i].to_pydatetime()
        for k, price in enumerate((row["open"], row["low"], row["high"], row["close"])):
            broker.set_quote(symbol, float(price), float(price + row["spread"]), t + timedelta(seconds=k))
        end = t + timedelta(seconds=3)
        robot.on_tick(end)
        robot.on_bar(symbol, bars.iloc[max(0, i + 1 - lookback):i + 1], end)
    return {"equity": broker.equity(), "signals": dict(robot.signals), "orders_sent": len(broker.sent), "halted": robot.acct.halted,
            "account": asdict(robot.acct) | {"positions": len(robot.acct.positions)}}
