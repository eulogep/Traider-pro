"""Platform layer: intake of a strategy resource, strategy-agnostic signals through the existing Telegram and
FX Mate components, anonymised history import. Offline: no network, no account, no real price."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import pytest

from ai_trader_optimizer.armand.fxmate import FXMateAdapter, FXMateRiskConfig
from ai_trader_optimizer.armand.state_machine import EngineEventType
from ai_trader_optimizer.armand.telegram import (
    SignalStatus,
    SimulatedTelegramChannel,
    TelegramSafetyError,
    TelegramSignalPublisher,
)
from ai_trader_optimizer.armand.thybor_import import compare_with_reproduction, load_history
from ai_trader_optimizer.platform.intake import IntakeError, intake
from ai_trader_optimizer.platform.signals import (
    GenericSignalFormatter,
    SignalError,
    SignalEvent,
    TradeSignal,
    dry_run,
    signal_envelope,
)

T0 = datetime(2030, 1, 7, 9, 0, tzinfo=timezone.utc)
RULES = """Stratégie Test.
Achat sur BTC et ETH quand le prix casse le plus haut de 20 bougies H1.
Stop à 2 ATR. Objectif à 3 ATR, puis clôture de 50 % à mi-chemin.
Si le prix est trop loin du niveau, ne pas entrer.
Le niveau d'entrée est zone_hi - 0,5 × (zone_hi - zone_lo).
Levier ×20. Notification envoyée pour chaque trade gagnant."""


def test_intake_finds_rules_parameters_undefined_identifiers_vague_terms_missing_elements_and_risk_flags(tmp_path: Path):
    src = tmp_path / "regles.txt"
    src.write_text(RULES, encoding="utf-8")
    rep = intake(src, title="Stratégie Test", kind="rules")
    kinds = {(a.kind, a.text.split(" ")[0]) for a in rep.ambiguities}
    assert ("identifiant non défini", "zone_hi") in kinds and ("identifiant non défini", "zone_lo") in kinds
    assert any(a.kind == "qualificatif sans seuil" and "trop loin" in a.text for a in rep.ambiguities)
    missing = {a.text for a in rep.ambiguities if a.kind == "élément absent"}
    assert "coûts (frais, spread, glissement)" in missing and "fuseau horaire" in missing
    assert any("levier élevé" in f for f in rep.risk_flags) and any("seuls les gains" in f for f in rep.risk_flags)
    assert any(p["value"] == "20" for p in rep.parameters) and len(rep.rules) >= 4
    files = {p.name for p in rep.write(tmp_path / "out")}
    assert files == {"SPECIFICATION.md", "QUESTIONS.md", "strategy_stub.py", "PREREGISTRATION_DRAFT.md", "intake_report.json"}
    stub = (tmp_path / "out" / "strategy_stub.py").read_text(encoding="utf-8")
    compile(stub, "strategy_stub.py", "exec")                       # the generated skeleton is valid Python
    assert "NotImplementedError" in stub and "NON COMMENCÉE" in (tmp_path / "out" / "SPECIFICATION.md").read_text(encoding="utf-8")
    with pytest.raises(IntakeError):
        intake(src, title="x", kind="inconnu")


def test_intake_of_a_trade_history_summarises_without_keeping_identifiers(tmp_path: Path):
    csv = tmp_path / "hist.csv"
    csv.write_text("Close Time,Symbol,Side,Realized PnL,Fee,Order ID,User Email\n"
                   "2026-01-05 12:00,BTCUSDT,BUY,10,0.5,123,a@b.c\n2026-01-06 12:00,ETHUSDT,SELL,-4,0.4,124,a@b.c\n", encoding="utf-8")
    rep = intake(csv, title="Historique", kind="history")
    assert rep.history_summary["resume"]["trades"] == 2 and rep.history_summary["resume"]["resultat_total"] == 6.0
    hist = load_history(csv)
    assert set(hist.dropped_identifying_columns) == {"Order ID", "User Email"}
    assert "Order ID" not in hist.ignored_columns and "a@b.c" not in hist.trades.to_csv()


def test_comparison_reports_entries_exits_volumes_fees_and_results(tmp_path: Path):
    csv = tmp_path / "h.csv"
    csv.write_text("open_time,close_time,symbol,side,entry_price,exit_price,qty,fee,pnl\n"
                   "2026-01-05 10:00,2026-01-05 12:00,BTCUSDT,long,100,102,2,0.10,3.9\n", encoding="utf-8")
    ours = pd.DataFrame({"symbol": ["BTC"], "direction": [1], "opened_at": ["2026-01-05T10:05:00Z"], "closed_at": ["2026-01-05T12:10:00Z"],
                         "entry_price": [100.1], "exit_price": [101.9], "initial_qty": [2.2], "fees_paid": [0.15], "net_pnl": [3.4]})
    rep = compare_with_reproduction(load_history(csv), ours)
    d = rep["detail_rapproches"][0]
    assert rep["rapproches"] == 1 and d["ecart_volume_pct"] == 10.0 and d["ecart_frais"] == 0.05 and d["ecart_cloture_minutes"] == 10.0
    assert rep["resultat_total_thybor_rapproches"] == 3.9 and rep["resultat_total_reproduction_rapproches"] == 3.4


def _signal(**kw) -> TradeSignal:
    base = dict(strategy_id="TEST", symbol="BTC", side=1, order_type="MARKET", entry=100.0, stop=99.0,
                targets=((101.0, 0.5), (102.0, 0.5)), created_at=T0, risk_pct=0.005)
    return TradeSignal(**{**base, **kw})


def test_trade_signals_are_validated_and_identified_deterministically():
    assert _signal().signal_id() == _signal().signal_id() and _signal().signal_id() != _signal(entry=100.5).signal_id()
    for bad in (dict(side=0), dict(order_type="STOP"), dict(targets=()), dict(stop=101.0), dict(targets=((101.0, 0.5),)),
                dict(side=-1), dict(entry=-1.0)):
        with pytest.raises(SignalError):
            signal_envelope(_signal(**bad))
    one = signal_envelope(_signal(targets=((101.0, 1.0),)))
    assert one.payload["tp1"] == 101.0 and one.payload["single_target"] is True and one.payload["tp2"] > 101.0
    short = signal_envelope(_signal(side=-1, stop=101.0, targets=((99.0, 0.5), (98.0, 0.5))))
    assert short.payload["tp1"] == 99.0 and short.payload["tp2"] == 98.0


def test_dry_run_publishes_once_blocks_duplicates_stale_and_incomplete_events_in_a_simulated_channel_only(tmp_path: Path):
    s = _signal()
    events = [s, s, _signal(created_at=T0 - timedelta(hours=1)),
              SignalEvent(s.signal_id(), "BTC", 1, EngineEventType.MOVE_BREAK_EVEN, T0, {"new_sl": 100.0}),
              SignalEvent(s.signal_id(), "BTC", 1, EngineEventType.FINAL_TP_CLOSE, T0, {"exit_price": 102.0})]
    res = dry_run(events, T0 + timedelta(minutes=1), log_path=tmp_path / "canal.jsonl")
    assert [r.status for r in res.receipts] == [SignalStatus.PUBLISHED, SignalStatus.DUPLICATE_BLOCKED, SignalStatus.EXPIRED_BLOCKED,
                                                SignalStatus.PUBLISHED, SignalStatus.PUBLISHED]
    assert all(m["simulated"] for m in res.messages) and "objectif 2 : 102.0 (50 %)" in res.messages[0]["text"]
    assert res.messages[1]["reply_to_message_id"] == res.messages[0]["message_id"]      # follow-ups thread under the signal
    with pytest.raises(SignalError):
        dry_run([SignalEvent(s.signal_id(), "BTC", 1, EngineEventType.MODIFY_SL, T0, {})], T0)
    with pytest.raises(TelegramSafetyError):
        SimulatedTelegramChannel("x", connected_to_execution=True)
    fake = SimulatedTelegramChannel("x")
    fake.connected_to_execution = True
    with pytest.raises(TelegramSafetyError):
        TelegramSignalPublisher(fake, GenericSignalFormatter())


def test_fx_mate_adapter_serves_any_strategy_and_still_blocks_every_undocumented_command():
    fx = FXMateAdapter(risk_config=FXMateRiskConfig(mode="risk_pct_of_balance", risk_pct=0.005), armand_expected_risk_pct=0.005)
    s = _signal()
    res = dry_run([s, _signal(symbol="ETH", side=-1, order_type="LIMIT", entry=50.0, stop=50.6, targets=((49.0, 1.0),)),
                   SignalEvent(s.signal_id(), "BTC", 1, EngineEventType.PARTIAL_TP, T0, {"exit_price": 101.0, "closed_fraction": 0.5})],
                  T0 + timedelta(minutes=1), adapter=fx)
    assert [r.status for r in res.receipts] == [SignalStatus.PUBLISHED, SignalStatus.UNSUPPORTED_BY_RECEIVER, SignalStatus.UNSUPPORTED_BY_RECEIVER]
    assert "BUY BTCUSD" in res.messages[0]["text"] and any("non encore validé" in w for w in res.receipts[0].warnings)
    unknown = FXMateAdapter()                                        # sizing mode not declared: the signal is refused
    assert dry_run([s], T0 + timedelta(minutes=1), adapter=unknown).receipts[0].status == SignalStatus.UNSUPPORTED_BY_RECEIVER
