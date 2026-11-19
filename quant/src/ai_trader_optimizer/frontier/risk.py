"""Frontier — risk engine, independent of every strategy. Fail-closed: when in doubt, no new entry.

A strategy only PROPOSES (side, stop, target). This engine alone decides whether an order may exist and how large it
is, from the account, the instrument specification and a fresh quote. It never sizes up to recover a loss, never
rounds a volume up, and any error inside it is a refusal. It cannot place an order: it returns a decision.

What no engine can promise: a stop-loss is an order, not a guarantee. A gap or a broker outage can close a position
far beyond its stop, and a daily limit only stops NEW risk once the loss is seen.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta


@dataclass(frozen=True)
class SymbolSpec:
    symbol: str
    contract_size: float          # units of the asset per lot (XAUUSD: 100 ounces)
    volume_min: float
    volume_step: float
    volume_max: float
    min_stop: float               # smallest stop distance the broker accepts, in price units
    max_spread: float             # above it the market is not tradable for us, in price units
    margin_rate: float            # margin required as a fraction of the notional (1:100 leverage = 0.01)
    group: str = "default"        # instruments expected to move together share a group


@dataclass(frozen=True)
class RiskLimits:
    risk_per_trade: float = 0.005        # fraction of equity lost if the stop is hit at its price
    max_daily_loss: float = 0.02         # realised + open risk, against the equity at the start of the day
    max_drawdown: float = 0.10           # from the equity peak: reaching it halts the robot until a human resets it
    max_positions: int = 3
    max_positions_per_symbol: int = 1    # never add to a position: no averaging down, no pyramiding
    max_gross_exposure: float = 6.0      # sum of notionals / equity
    max_group_exposure: float = 4.0      # same, inside one group of correlated instruments
    max_margin_use: float = 0.5          # margin of all positions / equity
    max_quote_age: timedelta = timedelta(seconds=10)
    max_consecutive_losses: int = 4      # then no entry until the next day
    max_total_lots: float = 1.0          # hard cap on the lots open at once, all instruments: the size is cut down to it
    max_orders_per_day: int = 6          # orders SENT per server day: a strategy stuck in a loop cannot flood the broker


@dataclass
class Position:
    id: str
    symbol: str
    side: int                     # +1 long, -1 short
    lots: float
    entry: float
    stop: float | None
    signal_id: str
    target: float | None = None


@dataclass
class Account:
    equity: float
    peak_equity: float
    day: date
    day_start_equity: float
    positions: list[Position] = field(default_factory=list)
    halted: str | None = None            # a reason: only a human clears it
    paused_day: date | None = None       # no entry on that day
    consecutive_losses: int = 0
    orders_today: int = 0                # orders sent since the start of the server day


@dataclass(frozen=True)
class Quote:
    symbol: str
    bid: float
    ask: float
    time: datetime


@dataclass(frozen=True)
class Proposal:
    signal_id: str                # unique and deterministic: the same signal always carries the same id
    strategy: str
    symbol: str
    side: int
    stop: float                   # price
    target: float | None
    time: datetime


@dataclass(frozen=True)
class Decision:
    allowed: bool
    lots: float
    reasons: tuple[str, ...]
    risk_amount: float = 0.0


class RiskEngine:
    def __init__(self, limits: RiskLimits, specs: dict[str, SymbolSpec]):
        self.limits, self.specs = limits, specs

    # ---- account surveillance ----
    def mark(self, acct: Account, equity: float, now: datetime) -> list[str]:
        """Update the account with a new equity. Returns the actions the robot MUST take ('flatten')."""
        actions: list[str] = []
        if not math.isfinite(equity) or equity < 0:
            acct.halted = acct.halted or "équité illisible"
            return ["flatten"]
        if now.date() != acct.day:
            acct.day, acct.day_start_equity, acct.consecutive_losses, acct.orders_today = now.date(), equity, 0, 0
        acct.equity = equity
        acct.peak_equity = max(acct.peak_equity, equity)
        if acct.peak_equity > 0 and (acct.peak_equity - equity) / acct.peak_equity >= self.limits.max_drawdown:
            acct.halted = acct.halted or "drawdown maximal atteint"
            actions.append("flatten")
        if acct.day_start_equity > 0 and (acct.day_start_equity - equity) / acct.day_start_equity >= self.limits.max_daily_loss:
            acct.paused_day = acct.day
            actions.append("flatten")
        return actions

    def record_close(self, acct: Account, pnl: float) -> None:
        acct.consecutive_losses = acct.consecutive_losses + 1 if pnl < 0 else 0
        if acct.consecutive_losses >= self.limits.max_consecutive_losses:
            acct.paused_day = acct.day

    def open_risk(self, acct: Account) -> float:
        """Loss if every open position is stopped at its stop price. A position without a stop counts as unbounded."""
        total = 0.0
        for p in acct.positions:
            spec = self.specs.get(p.symbol)
            if spec is None or p.stop is None:
                return math.inf
            total += max(0.0, (p.entry - p.stop) * p.side) * p.lots * spec.contract_size
        return total

    # ---- the only door to a new position ----
    def check(self, p: Proposal, acct: Account, quote: Quote | None, now: datetime) -> Decision:
        try:
            return self._check(p, acct, quote, now)
        except Exception as exc:  # noqa: BLE001 — a failing risk engine must refuse, whatever the cause
            return Decision(False, 0.0, (f"moteur de risque en défaut : {type(exc).__name__}",))

    def _check(self, p: Proposal, acct: Account, quote: Quote | None, now: datetime) -> Decision:
        lim, no = self.limits, []
        spec = self.specs.get(p.symbol)
        if acct.halted:
            no.append(f"robot arrêté : {acct.halted}")
        if acct.paused_day == now.date():
            no.append("pause jusqu'à demain (limite journalière ou série de pertes)")
        if spec is None:
            return Decision(False, 0.0, (*no, "instrument sans spécification"))
        if p.side not in (1, -1):
            return Decision(False, 0.0, (*no, "sens invalide"))
        if quote is None or quote.symbol != p.symbol:
            return Decision(False, 0.0, (*no, "aucune cotation"))
        age = now - quote.time
        if age < timedelta(0):
            no.append("horloge incohérente : cotation datée du futur")
        elif age > lim.max_quote_age:
            no.append("cotation périmée")
        if not all(math.isfinite(v) and v > 0 for v in (quote.bid, quote.ask, acct.equity)) or quote.ask < quote.bid:
            return Decision(False, 0.0, (*no, "cotation ou équité invalide"))
        if quote.ask - quote.bid > spec.max_spread:
            no.append("spread anormal")
        entry = quote.ask if p.side > 0 else quote.bid
        distance = (entry - p.stop) * p.side if p.stop is not None and math.isfinite(p.stop) else -1.0
        if distance <= 0:
            return Decision(False, 0.0, (*no, "stop absent ou du mauvais côté"))
        if distance < spec.min_stop:
            no.append("stop plus proche que le minimum du courtier")
        if len(acct.positions) >= lim.max_positions:
            no.append("nombre maximal de positions atteint")
        if sum(1 for q in acct.positions if q.symbol == p.symbol) >= lim.max_positions_per_symbol:
            no.append("position déjà ouverte sur cet instrument : aucun renfort")
        if acct.orders_today >= lim.max_orders_per_day:
            no.append("nombre maximal d'ordres du jour atteint")
        risk_budget = acct.equity * lim.risk_per_trade
        lots = math.floor(risk_budget / (distance * spec.contract_size) / spec.volume_step + 1e-9) * spec.volume_step
        room = lim.max_total_lots - sum(q.lots for q in acct.positions)
        lots = min(lots, math.floor(max(room, 0.0) / spec.volume_step + 1e-9) * spec.volume_step)   # the cap only ever cuts the size
        lots = round(min(lots, spec.volume_max), 8)
        if lots < spec.volume_min:
            return Decision(False, 0.0, (*no, "taille sous le lot minimal : le risque demandé ne peut pas être respecté"))
        risk = lots * distance * spec.contract_size
        notional = lots * spec.contract_size * entry
        held = [(q, self.specs.get(q.symbol)) for q in acct.positions]
        if any(s is None for _, s in held):
            return Decision(False, 0.0, (*no, "position ouverte sur un instrument inconnu"))
        gross = sum(q.lots * s.contract_size * q.entry for q, s in held)
        group = sum(q.lots * s.contract_size * q.entry for q, s in held if s.group == spec.group)
        margin = sum(q.lots * s.contract_size * q.entry * s.margin_rate for q, s in held)
        if (gross + notional) / acct.equity > lim.max_gross_exposure:
            no.append("exposition globale maximale dépassée")
        if (group + notional) / acct.equity > lim.max_group_exposure:
            no.append(f"exposition maximale du groupe {spec.group} dépassée")
        if (margin + notional * spec.margin_rate) / acct.equity > lim.max_margin_use:
            no.append("marge maximale dépassée")
        day_loss = max(0.0, acct.day_start_equity - acct.equity)
        if day_loss + self.open_risk(acct) + risk > acct.day_start_equity * lim.max_daily_loss:
            no.append("budget de perte journalier épuisé, risque ouvert inclus")
        if (acct.peak_equity - acct.equity) + self.open_risk(acct) + risk > acct.peak_equity * lim.max_drawdown:
            no.append("budget de drawdown épuisé, risque ouvert inclus")
        return Decision(not no, lots if not no else 0.0, tuple(no), risk if not no else 0.0)
