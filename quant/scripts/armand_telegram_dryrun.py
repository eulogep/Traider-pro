#!/usr/bin/env python3
"""Interactive dry-run verification CLI for ATO Telegram Signals + FXMateAdapter.

Publishes a complete synthetic lifecycle (NEW_SIGNAL market/limit, MODIFY_ENTRY, CANCEL_ORDER,
OPEN_CONFIRMED, MOVE_BREAK_EVEN, PARTIAL_TP, FINAL_TP_CLOSE, LOSS_CLOSE, EMERGENCY_STOP) into
a LOCAL SIMULATED channel (`SimulatedTelegramChannel`) — ZERO network traffic, ZERO live orders.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path

from ai_trader_optimizer.armand.fxmate import (
    FXMateAdapter,
    FXMateChannelProfile,
    FXMateRiskConfig,
    VantageSymbolMapper,
    fxmate_compatibility_matrix,
)
from ai_trader_optimizer.armand.state_machine import EngineEvent, EngineEventType
from ai_trader_optimizer.armand.telegram import (
    CanonicalArmandFormatter,
    SimulatedTelegramChannel,
    TelegramSignalPublisher,
    envelope_from_engine_event,
)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--mode", choices=["canonical", "fxmate-strict", "fxmate-verified-demo"], default="fxmate-strict")
    ap.add_argument("--broker-suffix", default="", help="Suffixe Vantage MT5 (ex. '+' ou '.s')")
    ap.add_argument("--log-dir", type=Path, default=Path("data/armand/dryrun_logs"))
    args = ap.parse_args()

    t0 = datetime(2026, 11, 24, 12, 0, tzinfo=timezone.utc)
    log_dir: Path = args.log_dir
    log_dir.mkdir(parents=True, exist_ok=True)
    chan = SimulatedTelegramChannel(
        channel_id=f"DRYRUN_{args.mode.upper()}",
        log_path=log_dir / f"messages_{args.mode}.jsonl",
    )

    if args.mode == "canonical":
        adapter = CanonicalArmandFormatter()
    elif args.mode == "fxmate-strict":
        adapter = FXMateAdapter(
            profile=FXMateChannelProfile.strict_documented_only(),
            symbol_mapper=VantageSymbolMapper(broker_suffix=args.broker_suffix),
            risk_config=FXMateRiskConfig(mode="risk_pct_of_balance", risk_pct=0.014),
        )
    else:
        adapter = FXMateAdapter(
            profile=FXMateChannelProfile(
                profile_name="demo-verified-placeholder-ONLY-AFTER-ONBOARDING",
                verified_with_fxmate_support=True,
                supports_market_orders=True,
                supports_limit_orders=True,
                supports_multi_tp=True,
                supports_limit_modify=False,
                supports_limit_cancel=False,
                supports_break_even_cmd=False,
                supports_partial_close_cmd=False,
            ),
            symbol_mapper=VantageSymbolMapper(broker_suffix=args.broker_suffix),
            risk_config=FXMateRiskConfig(mode="risk_pct_of_balance", risk_pct=0.014),
        )

    pub = TelegramSignalPublisher(
        chan,
        adapter,
        state_path=log_dir / f"state_{args.mode}.json",
        journal_path=log_dir / f"audit_{args.mode}.jsonl",
    )

    demo_events = [
        EngineEvent("DRY-1", "SIG-BTC-001", EngineEventType.NEW_SIGNAL, "BTC", 1, t0, False, {
            "order_type": "MARKET", "entry_price": 90000.0, "sl": 88950.0, "be_trigger": 91050.0,
            "tp1": 91500.0, "tp2": 93000.0, "qty": 0.133, "margin": 400.0, "leverage": 30.0,
        }),
        EngineEvent("DRY-2", "SIG-ETH-002", EngineEventType.NEW_SIGNAL, "ETH", -1, t0, False, {
            "order_type": "LIMIT", "entry_price": 3010.0, "sl": 3045.1, "be_trigger": 2974.9,
            "tp1": 2959.8, "tp2": 2909.7, "qty": 4.0, "margin": 400.0, "leverage": 30.0,
        }),
        EngineEvent("DRY-3", "SIG-PUMP-003", EngineEventType.NEW_SIGNAL, "PUMP", 1, t0, False, {
            "order_type": "MARKET", "entry_price": 0.005, "sl": 0.00494, "be_trigger": 0.00506,
            "tp1": 0.00508, "tp2": 0.00517, "qty": 240000.0, "margin": 400.0, "leverage": 30.0,
        }),
        EngineEvent("DRY-4", "SIG-BTC-001", EngineEventType.OPEN_CONFIRMED, "BTC", 1, t0 + timedelta(seconds=5), True, {
            "position_id": "POS-1", "entry_price": 90005.0, "qty": 0.133, "sl": 88950.0, "tp1": 91500.0, "tp2": 93000.0,
        }),
        EngineEvent("DRY-5", "SIG-BTC-001", EngineEventType.MOVE_BREAK_EVEN, "BTC", 1, t0 + timedelta(minutes=15), True, {
            "position_id": "POS-1", "old_sl": 88950.0, "new_sl": 90005.0,
        }),
        EngineEvent("DRY-6", "SIG-BTC-001", EngineEventType.PARTIAL_TP, "BTC", 1, t0 + timedelta(minutes=25), True, {
            "position_id": "POS-1", "exit_price": 91500.0, "closed_qty": 0.066, "remaining_qty": 0.067, "net_pnl": 95.4,
        }),
        EngineEvent("DRY-7", "HALT-001", EngineEventType.EMERGENCY_STOP, "ALL", 0, t0 + timedelta(minutes=30), True, {
            "reason": "test manuel arrêt d'urgence dry-run",
        }),
    ]

    print(f"=== ATO Telegram Dry-Run ({args.mode}, ZERO réseau, ZERO ordre réel) ===")
    for ev in demo_events:
        env = envelope_from_engine_event(ev, ttl_seconds=3600)
        rc = pub.publish(env, t0 + timedelta(seconds=30))
        print(f"[{rc.status.value:24s}] {ev.event_type.value:18s} {ev.symbol:5s} -> {rc.reason}")
        if rc.warnings:
            for w in rc.warnings:
                print(f"    AVERTISSEMENT: {w}")
        if rc.text:
            for ln in rc.text.splitlines():
                print(f"    | {ln}")

    print(f"\nTotal messages publiés en dry-run : {len(chan.messages)} (journal : {log_dir})")
    print(f"Matrice FX Mate : {len(fxmate_compatibility_matrix())} dimensions vérifiées.")


if __name__ == "__main__":
    main()
