#!/usr/bin/env python3
"""Fictional signals of a fictional strategy, through the canonical formatter and the FX Mate adapter, into a
SIMULATED channel. Writes docs/signals/EXEMPLES_SIGNAUX_FICTIFS.md. No network, no account, no real price.

    cd quant && PYTHONPATH=src .venv/bin/python scripts/ato_signals_dryrun.py
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

from ai_trader_optimizer.armand.fxmate import FXMateAdapter, FXMateRiskConfig
from ai_trader_optimizer.armand.state_machine import EngineEventType
from ai_trader_optimizer.platform.signals import (
    GenericSignalFormatter,
    SignalEvent,
    TradeSignal,
    dry_run,
    signal_envelope,
)

OUT = Path(__file__).resolve().parents[2] / "docs" / "signals" / "EXEMPLES_SIGNAUX_FICTIFS.md"
T0 = datetime(2030, 1, 7, 9, 0, tzinfo=timezone.utc)     # a date in the future: nothing here is a market price


def scenario() -> list:
    s1 = TradeSignal("DEMO-FICTIVE", "BTC", 1, "MARKET", 100.0, 99.0, ((101.5, 0.5), (103.0, 0.5)), T0, risk_pct=0.005, note="exemple fictif")
    s2 = TradeSignal("DEMO-FICTIVE", "ETH", -1, "LIMIT", 50.0, 50.6, ((49.0, 1.0),), T0, risk_pct=0.005, note="exemple fictif")
    sid1, sid2 = s1.signal_id(), s2.signal_id()
    return [
        s1, s2, s1,                                                    # s1 twice: the duplicate is blocked
        SignalEvent(sid2, "ETH", -1, EngineEventType.MODIFY_ENTRY, T0 + timedelta(minutes=1), {"new_entry": 50.2, "sl": 50.8}),
        SignalEvent(sid2, "ETH", -1, EngineEventType.CANCEL_ORDER, T0 + timedelta(minutes=2), {"reason": "thèse invalidée"}),
        SignalEvent(sid1, "BTC", 1, EngineEventType.OPEN_CONFIRMED, T0 + timedelta(minutes=1), {"fill_price": 100.02, "qty": 0.5}),
        SignalEvent(sid1, "BTC", 1, EngineEventType.MOVE_BREAK_EVEN, T0 + timedelta(minutes=2), {"new_sl": 100.02}),
        SignalEvent(sid1, "BTC", 1, EngineEventType.PARTIAL_TP, T0 + timedelta(minutes=3), {"exit_price": 101.5, "closed_fraction": 0.5}),
        SignalEvent(sid1, "BTC", 1, EngineEventType.FINAL_TP_CLOSE, T0 + timedelta(minutes=4), {"exit_price": 103.0}),
        SignalEvent("DEMO-FICTIVE-ALL", "ALL", 0, EngineEventType.EMERGENCY_STOP, T0 + timedelta(minutes=4), {"reason": "exemple d'arrêt d'urgence"}),
    ]


def main() -> int:
    items = scenario()
    now = T0 + timedelta(minutes=4, seconds=30)
    stale = TradeSignal("DEMO-FICTIVE", "BTC", 1, "MARKET", 100.0, 99.0, ((102.0, 1.0),), T0 - timedelta(hours=1))
    lines = ["# Exemples de signaux fictifs (générés hors réseau)", "",
             "Stratégie fictive `DEMO-FICTIVE`, prix fictifs, date fictive (2030). Canal **simulé** : aucun message n'a quitté la machine, aucun compte n'est relié.",
             "Généré par `quant/scripts/ato_signals_dryrun.py`.", ""]
    adapters = (("Formateur générique (canal de test interne)", GenericSignalFormatter()),
                ("Adaptateur FX Mate, profil « documenté seulement », risque déclaré", FXMateAdapter(risk_config=FXMateRiskConfig(mode="risk_pct_of_balance", risk_pct=0.005), armand_expected_risk_pct=0.005)))
    for title, adapter in adapters:
        res = dry_run([*items, stale], now, adapter=adapter)
        lines += [f"## {title}", "", "| # | Événement | Statut | Raison ou avertissement |", "|---|---|---|---|"]
        for i, (it, r) in enumerate(zip([*items, stale], res.receipts, strict=True), 1):
            ev = "NEW_SIGNAL" if isinstance(it, TradeSignal) else it.event_type.value
            lines.append(f"| {i} | {ev} {it.symbol} | {r.status.value} | {(r.reason or '') + (' ; ' + ' / '.join(r.warnings) if r.warnings else '')} |")
        lines += ["", "Messages réellement « envoyés » dans le canal simulé :", ""]
        for m in res.messages:
            lines += ["```", m["text"], "```"]
        lines.append("")
    env = signal_envelope(items[0])
    lines += ["## Enveloppe canonique d'un signal (ce que reçoit tout adaptateur)", "", "```", str(env), "```", ""]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"écrit : {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
