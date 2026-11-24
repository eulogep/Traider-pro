"""Comprehensive unit, causality, state-machine, simulation, Telegram, FX Mate, Vantage and safety tests
for the ATO Armand V5.2 independent module (`ai_trader_optimizer.armand`).

Zero network calls, zero live/demo broker orders, zero secrets.
"""

from __future__ import annotations

import re
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from ai_trader_optimizer.armand.data import SymbolDataset
from ai_trader_optimizer.armand.fxmate import (
    FXMateAdapter,
    FXMateChannelProfile,
    FXMateReconciler,
    FXMateRiskConfig,
    ObservedMT5Execution,
    SentSignalRecord,
    VantageSymbolMapper,
    check_fxmate_risk_parity,
    fxmate_compatibility_matrix,
)
from ai_trader_optimizer.armand.signals import (
    OrderAction,
    RestingOrderSnapshot,
    compute_exit_levels,
    compute_h4_bias,
    compute_m15_window,
    compute_poi,
    evaluate_resting_order,
    evaluate_symbol,
    resample_closed_bars,
)
from ai_trader_optimizer.armand.simulator import HORIZONS, run_armand_backtest
from ai_trader_optimizer.armand.spec import (
    ARMAND_SYMBOLS,
    PRE_REGISTERED_VARIANTS,
    default_instruments,
    original_v52_config,
)
from ai_trader_optimizer.armand.state_machine import (
    ArmandStateMachine,
    EngineEvent,
    EngineEventType,
)
from ai_trader_optimizer.armand.telegram import (
    TELEGRAM_LIVE_BRIDGE_ENABLED,
    CanonicalArmandFormatter,
    GuardedTelegramTestTransport,
    SignalCategory,
    SignalStatus,
    SimulatedTelegramChannel,
    TelegramSafetyError,
    TelegramSignalEnvelope,
    TelegramSignalPublisher,
    envelope_from_engine_event,
)
from ai_trader_optimizer.armand.vantage import (
    INDICATIVE_VANTAGE_CONTRACTS,
    analyze_vantage_compatibility,
    evaluate_instrument_feasibility,
)


def _make_bars_5m(n_bars: int = 1200, start: str = "2026-01-01T00:00:00Z", base_price: float = 100.0, seed: int = 42, drift: float = 0.0001) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    idx = pd.date_range(start, periods=n_bars, freq="5min", tz="UTC")
    rets = drift + rng.normal(0.0, 0.0025, size=n_bars)
    closes = base_price * np.exp(np.cumsum(rets))
    opens = np.concatenate(([base_price], closes[:-1]))
    wicks = np.abs(rng.normal(0.0, 0.0018, size=n_bars)) * closes
    highs = np.maximum(opens, closes) + wicks
    lows = np.maximum(1e-6, np.minimum(opens, closes) - wicks)
    vols = rng.uniform(500.0, 2000.0, size=n_bars)
    return pd.DataFrame(
        {"open": opens, "high": highs, "low": lows, "close": closes, "volume": vols, "quote_volume": vols * closes},
        index=idx,
    )


# ---------- 1. Causality & Signal Specification Tests ----------
def test_strict_causality_prefix_and_future_perturbation():
    bars = _make_bars_5m(1000, seed=7, drift=0.0002)
    cfg = original_v52_config()
    spec = default_instruments()["SOL"]
    check_ts = pd.Timestamp("2026-01-03T12:00:00Z")

    h4_a = resample_closed_bars(bars, "4h", check_ts)
    m15_a = resample_closed_bars(bars, "15min", check_ts)
    px = float(bars.loc[bars.index + pd.Timedelta(minutes=5) <= check_ts, "close"].iloc[-1])
    dec_a = evaluate_symbol("SOL", check_ts.to_pydatetime(), px, h4_a, m15_a, cfg, spec)

    # Prefix truncation: drop everything starting at check_ts
    prefix = bars[bars.index + pd.Timedelta(minutes=5) <= check_ts].copy()
    dec_prefix = evaluate_symbol(
        "SOL",
        check_ts.to_pydatetime(),
        px,
        resample_closed_bars(prefix, "4h", check_ts),
        resample_closed_bars(prefix, "15min", check_ts),
        cfg,
        spec,
    )
    assert dec_a == dec_prefix

    # Future perturbation: wildly corrupt all bars with close_time > check_ts
    perturbed = bars.copy()
    future_mask = perturbed.index + pd.Timedelta(minutes=5) > check_ts
    perturbed.loc[future_mask, ["open", "high", "low", "close"]] *= 5.0
    dec_pert = evaluate_symbol(
        "SOL",
        check_ts.to_pydatetime(),
        px,
        resample_closed_bars(perturbed, "4h", check_ts),
        resample_closed_bars(perturbed, "15min", check_ts),
        cfg,
        spec,
    )
    assert dec_a == dec_pert


def test_h4_bias_m15_window_poi_and_entry_classification():
    cfg = original_v52_config()
    spec = default_instruments()["BTC"]
    now = datetime(2026, 2, 1, 12, 0, tzinfo=timezone.utc)

    # Strong bullish H4: net = 110 - 100 = 10, range = 112 - 99 = 13 -> ratio = 0.769 > 0.35
    h4 = pd.DataFrame(
        {
            "open": [100, 101, 102, 103, 104, 105, 106, 108],
            "high": [102, 103, 104, 105, 106, 107, 109, 112],
            "low": [99, 100, 101, 102, 103, 104, 105, 107],
            "close": [101, 102, 103, 104, 105, 106, 108, 110],
        },
        dtype=float,
    )
    hb = compute_h4_bias(h4, cfg)
    assert hb is not None and hb.bias == 1 and hb.ratio > 0.35

    # M15 window: win_lo = 100 at bar 2, after_hi = 110 at bar 12 -> POI = 110 - 0.5*(110-100) = 105.0
    m15_lo = [104, 103, 100, 102, 103, 104, 105, 106, 107, 107, 108, 108, 108, 107, 106, 106]
    m15_hi = [105, 104, 103, 104, 105, 106, 107, 108, 109, 109, 109, 109, 110, 109, 108, 108]
    m15 = pd.DataFrame({"open": m15_lo, "high": m15_hi, "low": m15_lo, "close": m15_hi}, dtype=float)
    mw = compute_m15_window(m15, 107.0, cfg)
    assert mw is not None and mw.active and mw.win_lo == 100.0 and mw.idx_lo == 2
    poi, after_hi, err = compute_poi(m15, mw, 1, cfg)
    assert err is None and after_hi == 110.0 and poi == pytest.approx(105.0)

    # Current price = 107.0 > POI (105.0) and > 105*1.0005 -> PLACE_LIMIT at 105*0.999 = 104.9 (tick 0.1)
    dec_lim = evaluate_symbol("BTC", now, 107.0, h4, m15, cfg, spec)
    assert dec_lim.action == OrderAction.PLACE_LIMIT
    assert dec_lim.entry_price == pytest.approx(104.9)

    # Current price = 105.04 <= 105*1.0005 (= 105.0525) and > POI -> OPEN_MARKET
    dec_mkt = evaluate_symbol("BTC", now, 105.04, h4, m15, cfg, spec)
    assert dec_mkt.action == OrderAction.OPEN_MARKET

    # Side check hard rule: if price <= POI (e.g. 104.5 <= 105.0) on LONG -> SKIP (no fallback!)
    dec_skip = evaluate_symbol("BTC", now, 104.5, h4, m15, cfg, spec)
    assert dec_skip.action == OrderAction.SKIP


def test_extended_tp_levels_and_a5_reprice_bug_avoidance():
    cfg = original_v52_config()
    specs = default_instruments()

    # Standard BTC: TP2 = +100% ROI at 30x = +3.3333% price
    sl_b, be_b, tp1_b, tp2_b = compute_exit_levels("BTC", 1, 100_000.0, cfg, specs["BTC"])
    assert sl_b == pytest.approx(100_000.0 * (1 - 0.35 / 30), abs=0.2)
    assert be_b == pytest.approx(100_000.0 * (1 + 0.35 / 30), abs=0.2)
    assert tp1_b == pytest.approx(100_000.0 * (1 + 0.50 / 30), abs=0.2)
    assert tp2_b == pytest.approx(100_000.0 * (1 + 1.00 / 30), abs=0.2)

    # Extended ZEC/INJ/HYPE: TP2 = +150% ROI at 30x = +5.0% price
    for sym in ("ZEC", "INJ", "HYPE"):
        _, _, _, tp2_ext = compute_exit_levels(sym, 1, 100.0, cfg, specs[sym])
        assert tp2_ext == pytest.approx(105.0, abs=0.05)

    # A5 ambiguity proof: identical POI=1000.0 with limit order at POI*0.999=999.00 must be KEPT under "limit",
    # whereas literal "raw_poi" comparison triggers false reprice churn on longs (1.0 / 999.0 = 0.1001% > 0.1%)
    now = datetime(2026, 2, 1, 12, 10, tzinfo=timezone.utc)
    h4 = pd.DataFrame({"open": [950] * 8, "high": [1080] * 8, "low": [940] * 8, "close": [1050] * 8}, dtype=float)
    m15 = pd.DataFrame(
        {"open": [950] * 16, "high": [1050] * 16, "low": [950] * 16, "close": [1020] * 16},
        dtype=float,
    )
    order = RestingOrderSnapshot("ORD-1", "ETH", 1, limit_price=999.00, poi=1000.0, qty=1.0, created_at=now)
    res_clean = evaluate_resting_order(order, now, 1020.0, h4, m15, cfg, specs["ETH"])
    assert res_clean.action == OrderAction.KEEP_ORDER
    res_raw_bug = evaluate_resting_order(order, now, 1020.0, h4, m15, replace(cfg, reprice_compare_target="raw_poi"), specs["ETH"])
    assert res_raw_bug.action == OrderAction.REPLACE_ORDER


# ---------- 2. State Machine, Accounting Identity, Persistence & Restart ----------
def test_state_machine_lifecycle_accounting_and_restart(tmp_path: Path):
    cfg = original_v52_config()
    specs = default_instruments()
    state_file = tmp_path / "armand_state.json"
    journal_file = tmp_path / "armand_journal.jsonl"
    t0 = datetime(2026, 3, 1, 10, 0, tzinfo=timezone.utc)

    sm = ArmandStateMachine(cfg, specs, initial_balance=10_000.0, state_path=state_file, journal_path=journal_file)
    # Open LONG on ETH at 2000.0 with qty=6.0 (notional=12,000 = 4% * 10,000 * 30)
    ev_open = sm.open_position("ETH", 1, 2000.0, 6.0, t0, signal_id="SIG-ETH-1", is_maker=True)
    assert len(ev_open) == 1 and ev_open[0].event_type == EngineEventType.OPEN_CONFIRMED
    assert "ETH" in sm.positions
    pos = sm.positions["ETH"]

    # No reinforcement / pyramiding allowed
    ok_add, reason_add = sm.can_open_new_exposure("ETH", t0, 400.0, 12_000.0, {"ETH": 2000.0})
    assert not ok_add and "renfort" in reason_add

    # Monotonic SL: attempting to widen SL backward is ignored
    assert sm.modify_sl("ETH", pos.sl_price - 5.0, t0 + timedelta(minutes=5), "widen_attempt") is None

    # Move to break-even (+35% ROI)
    ev_be = sm.move_sl_to_break_even("ETH", t0 + timedelta(minutes=10))
    assert ev_be is not None and ev_be.event_type == EngineEventType.MOVE_BREAK_EVEN
    assert sm.positions["ETH"].sl_price == pytest.approx(2000.0)
    assert sm.move_sl_to_break_even("ETH", t0 + timedelta(minutes=12)) is None  # idempotent

    # Apply 8h funding settlement (positive rate -> long pays)
    cf = sm.apply_funding("ETH", 0.0001, 2020.0)
    assert cf < 0

    # Partial TP at +50% ROI (close 50% = 3.0 ETH)
    ev_tp1 = sm.apply_partial_tp("ETH", pos.tp1_price, t0 + timedelta(minutes=20))
    assert ev_tp1 is not None and ev_tp1.event_type == EngineEventType.PARTIAL_TP
    assert sm.positions["ETH"].remaining_qty == pytest.approx(3.0)
    assert sm.apply_partial_tp("ETH", pos.tp1_price, t0 + timedelta(minutes=25)) is None  # only 1 partial TP allowed!

    # Simulate crash & restart from persisted JSON state
    sm2 = ArmandStateMachine(cfg, specs, initial_balance=10_000.0, state_path=state_file, journal_path=journal_file)
    assert sm2.load_state(t0 + timedelta(minutes=30)) is True
    assert "ETH" in sm2.positions and sm2.positions["ETH"].tp1_executed is True and sm2.positions["ETH"].be_activated is True
    assert sm2.positions["ETH"].remaining_qty == pytest.approx(3.0)

    # Final TP close on restarted instance
    ev_tp2 = sm2.close_position("ETH", sm2.positions["ETH"].tp2_price, t0 + timedelta(minutes=40), "tp2", is_maker=True)
    assert ev_tp2 is not None and ev_tp2.event_type == EngineEventType.FINAL_TP_CLOSE
    assert "ETH" not in sm2.positions

    # Exact accounting identity check
    total_trade_pnl = sum(t["net_pnl"] for t in sm2.closed_trades)
    assert sm2.balance == pytest.approx(10_000.0 + total_trade_pnl, abs=1e-4)

    # Hash-chained audit journal integrity verified on reload
    assert len(sm2.journal.entries()) >= 5


def test_isolated_liquidation_caps_loss_to_margin():
    cfg = original_v52_config()
    specs = default_instruments()
    t0 = datetime(2026, 3, 1, 10, 0, tzinfo=timezone.utc)
    sm = ArmandStateMachine(cfg, specs, initial_balance=10_000.0)
    sm.open_position("SOL", 1, 100.0, 120.0, t0, signal_id="SIG-SOL-LIQ", is_maker=False)
    # Flash crash straight to 80.0 (-20% price move on 30x isolated) -> loss must be capped at isolated margin (400$) + entry fee
    ev = sm.close_position("SOL", 80.0, t0 + timedelta(minutes=5), "liquidation", is_liquidation=True)
    assert ev is not None and ev.event_type == EngineEventType.LIQUIDATION_CLOSE
    assert sm.balance >= 10_000.0 - 400.0 - 10.0  # never loses entire account like cross margin


# ---------- 3. Multi-Asset Portfolio Simulator Tests ----------
def test_simulator_runs_synchronously_and_checks_accounting_and_horizons():
    # 10 days of synthetic 5m bars across 3 symbols
    n_bars = 10 * 24 * 12
    datasets = {}
    specs = default_instruments()
    for idx, sym in enumerate(("BTC", "ETH", "SOL")):
        bars = _make_bars_5m(n_bars, start="2026-01-01T00:00:00Z", base_price=100.0 * (idx + 1), seed=100 + idx, drift=0.00005)
        fund_idx = pd.date_range("2026-01-01T00:00:00Z", periods=30, freq="8h", tz="UTC")
        funding = pd.DataFrame({"funding_rate": [0.0001] * len(fund_idx)}, index=fund_idx)
        datasets[sym] = SymbolDataset(sym, specs[sym].futures_symbol, bars, funding, {})

    cfg = replace(original_v52_config(), symbols=("BTC", "ETH", "SOL"))
    rep = run_armand_backtest(datasets, cfg, start="2026-01-03T00:00:00Z", end="2026-01-10T23:55:00Z", initial_capital=10_000.0)
    assert rep.summary["trades"] > 0
    assert abs((10_000.0 + sum(t["net_pnl"] for t in rep.trades)) - rep.summary["end_equity"]) < 0.05
    # Verify horizon keys exist and short horizons are available while 1_an is cleanly unavailable
    for label, _ in HORIZONS:
        assert label in rep.horizons_trailing
    assert rep.horizons_trailing["1_jour"]["available"] is True
    assert rep.horizons_trailing["1_semaine"]["available"] is True
    assert rep.horizons_trailing["1_an"]["available"] is False
    assert set(rep.correlation_matrix) == {"BTC", "ETH", "SOL"}


# ---------- 4. ATO Telegram Signals Tests ----------
def test_telegram_signals_all_events_dedup_expiry_separation_and_safety(tmp_path: Path):
    assert TELEGRAM_LIVE_BRIDGE_ENABLED is False
    with pytest.raises(TelegramSafetyError):
        SimulatedTelegramChannel("LIVE", connected_to_execution=True)
    with pytest.raises(TelegramSafetyError):
        GuardedTelegramTestTransport("LIVE", connected_to_execution=True)

    chan = SimulatedTelegramChannel("TEST_PRIVATE_ARMAND", log_path=tmp_path / "tg.jsonl")
    pub = TelegramSignalPublisher(
        chan,
        CanonicalArmandFormatter(),
        state_path=tmp_path / "tg_state.json",
        journal_path=tmp_path / "tg_journal.jsonl",
    )
    t0 = datetime(2026, 4, 1, 10, 0, tzinfo=timezone.utc)

    # 1. NEW_SIGNAL (theoretical)
    ev1 = EngineEvent("EVT-1", "SIG-1", EngineEventType.NEW_SIGNAL, "BTC", 1, t0, False, {
        "order_type": "MARKET", "entry_price": 90000.0, "sl": 88950.0, "be_trigger": 91050.0,
        "tp1": 91500.0, "tp2": 93000.0, "qty": 0.133, "margin": 400.0, "leverage": 30.0,
    })
    env1 = envelope_from_engine_event(ev1, ttl_seconds=120)
    assert env1.category == SignalCategory.THEORETICAL_SIGNAL
    r1 = pub.publish(env1, t0 + timedelta(seconds=10))
    assert r1.status == SignalStatus.PUBLISHED and r1.message_id == "SIM-MSG-000001"
    assert "[SIGNAL THÉORIQUE — NON EXÉCUTÉ]" in (r1.text or "")

    # Duplicate blocked (same event_id)
    r1_dup = pub.publish(env1, t0 + timedelta(seconds=15))
    assert r1_dup.status == SignalStatus.DUPLICATE_BLOCKED

    # Duplicate blocked across restart (new event_id, same idempotency_key)
    pub_reloaded = TelegramSignalPublisher(chan, CanonicalArmandFormatter(), state_path=tmp_path / "tg_state.json")
    env1_clone = TelegramSignalEnvelope(**{**env1.__dict__, "event_id": "EVT-1-CLONE"})
    assert pub_reloaded.publish(env1_clone, t0 + timedelta(seconds=20)).status == SignalStatus.DUPLICATE_BLOCKED

    # Expired signal blocked
    ev_old = EngineEvent("EVT-OLD", "SIG-OLD", EngineEventType.NEW_SIGNAL, "ETH", 1, t0, False, {
        "order_type": "MARKET", "entry_price": 3000.0, "sl": 2965.0, "tp1": 3050.0, "tp2": 3100.0,
    })
    assert pub.publish(envelope_from_engine_event(ev_old, ttl_seconds=30), t0 + timedelta(seconds=60)).status == SignalStatus.EXPIRED_BLOCKED

    # Incomplete/incoherent signal blocked (SL above entry on BUY)
    ev_bad = EngineEvent("EVT-BAD", "SIG-BAD", EngineEventType.NEW_SIGNAL, "ETH", 1, t0, False, {
        "order_type": "MARKET", "entry_price": 3000.0, "sl": 3050.0, "tp1": 3100.0, "tp2": 3200.0,
    })
    assert pub.publish(envelope_from_engine_event(ev_bad), t0).status == SignalStatus.INCOMPLETE_BLOCKED

    # Execution confirmation clearly separated + replies to root signal message
    ev_fill = EngineEvent("EVT-2", "SIG-1", EngineEventType.OPEN_CONFIRMED, "BTC", 1, t0 + timedelta(seconds=2), True, {
        "position_id": "POS-1", "entry_price": 90010.0, "qty": 0.133, "sl": 88950.0, "tp1": 91500.0, "tp2": 93000.0,
    })
    env_fill = envelope_from_engine_event(ev_fill)
    assert env_fill.category == SignalCategory.EXECUTION_CONFIRMATION
    r_fill = pub.publish(env_fill, t0 + timedelta(seconds=5))
    assert r_fill.status == SignalStatus.PUBLISHED and "[CONFIRMATION D'EXÉCUTION]" in (r_fill.text or "")
    assert chan.messages[-1]["reply_to_message_id"] == "SIM-MSG-000001"

    # All remaining required event types publish cleanly in canonical test channel
    extra_events = [
        EngineEvent("EVT-3", "SIG-1", EngineEventType.MODIFY_ENTRY, "BTC", 1, t0, False, {"old_entry": 89900.0, "new_entry": 89950.0, "sl": 88900.0, "tp1": 91450.0, "tp2": 92950.0, "reason": "POI déplacé"}),
        EngineEvent("EVT-4", "SIG-1", EngineEventType.CANCEL_ORDER, "BTC", 1, t0, False, {"order_id": "ORD-1", "reason": "thèse cassée"}),
        EngineEvent("EVT-5", "SIG-1", EngineEventType.MODIFY_SL, "BTC", 1, t0, True, {"old_sl": 88950.0, "new_sl": 89500.0}),
        EngineEvent("EVT-6", "SIG-1", EngineEventType.MOVE_BREAK_EVEN, "BTC", 1, t0, True, {"old_sl": 89500.0, "new_sl": 90010.0}),
        EngineEvent("EVT-7", "SIG-1", EngineEventType.PARTIAL_TP, "BTC", 1, t0, True, {"exit_price": 91500.0, "closed_qty": 0.066, "remaining_qty": 0.067, "net_pnl": 95.0}),
        EngineEvent("EVT-8", "SIG-1", EngineEventType.FINAL_TP_CLOSE, "BTC", 1, t0, True, {"exit_price": 93000.0, "reason": "tp2", "net_pnl": 280.0, "roi_pct": 70.0}),
        EngineEvent("EVT-9", "SIG-2", EngineEventType.LOSS_CLOSE, "ETH", -1, t0, True, {"exit_price": 3035.0, "reason": "stop_loss", "net_pnl": -145.0, "roi_pct": -36.2}),
        EngineEvent("EVT-10", "HALT-1", EngineEventType.EMERGENCY_STOP, "ALL", 0, t0 + timedelta(hours=1), True, {"reason": "test kill switch"}),
    ]
    for ev in extra_events:
        rec = pub.publish(envelope_from_engine_event(ev, ttl_seconds=600), t0 + timedelta(seconds=5))
        assert rec.status == SignalStatus.PUBLISHED, (ev.event_type, rec)


# ---------- 5. FXMateAdapter, Symbol Mapping, Risk Parity & Reconciliation ----------
def test_fxmate_adapter_never_invents_undocumented_syntax_and_enforces_guards():
    t0 = datetime(2026, 4, 1, 10, 0, tzinfo=timezone.utc)
    mapper = VantageSymbolMapper(broker_suffix="+")

    # Strict default profile: unknown FX Mate dashboard risk -> BLOCKED (no silent risk override)
    adapter_unknown_risk = FXMateAdapter(FXMateChannelProfile.strict_documented_only(), mapper, FXMateRiskConfig(mode="unknown"))
    ev_mkt_btc = envelope_from_engine_event(EngineEvent("E1", "S1", EngineEventType.NEW_SIGNAL, "BTC", 1, t0, False, {
        "order_type": "MARKET", "entry_price": 90000.0, "sl": 88950.0, "tp1": 91500.0, "tp2": 93000.0,
    }))
    r_blk = adapter_unknown_risk.render(ev_mkt_btc)
    assert not r_blk.ok and "dimensionnement FX Mate" in (r_blk.block_reason or "")

    # Aligned risk_pct (1.4% = 4% margin * 35% SL) -> MARKET signal on BTCUSD+ renders cleanly
    aligned_risk = FXMateRiskConfig(mode="risk_pct_of_balance", risk_pct=0.014)
    adapter = FXMateAdapter(FXMateChannelProfile.strict_documented_only(), mapper, aligned_risk)
    r_ok = adapter.render(ev_mkt_btc)
    assert r_ok.ok and "BUY BTCUSD+" in r_ok.text and "SL: 88950.0" in r_ok.text and "TP: 91500.0" in r_ok.text

    # Unverified / absent Vantage symbols (PUMP, HYPE, ZEC, INJ) -> fail-closed refusal
    for missing_sym in ("PUMP", "HYPE", "ZEC", "INJ"):
        ev_missing = envelope_from_engine_event(EngineEvent(f"EM-{missing_sym}", f"SM-{missing_sym}", EngineEventType.NEW_SIGNAL, missing_sym, 1, t0, False, {
            "order_type": "MARKET", "entry_price": 10.0, "sl": 9.88, "tp1": 10.17, "tp2": 10.50,
        }))
        res = adapter.render(ev_missing)
        assert not res.ok and missing_sym in (res.block_reason or "")

    # Undocumented commands (LIMIT, MODIFY_ENTRY, CANCEL_ORDER, MOVE_BREAK_EVEN, PARTIAL_TP) MUST be refused under strict profile
    ev_lim = envelope_from_engine_event(EngineEvent("E2", "S2", EngineEventType.NEW_SIGNAL, "ETH", 1, t0, False, {
        "order_type": "LIMIT", "entry_price": 2990.0, "sl": 2955.0, "tp1": 3040.0, "tp2": 3090.0,
    }))
    assert not adapter.render(ev_lim).ok
    ev_be = envelope_from_engine_event(EngineEvent("E3", "S1", EngineEventType.MOVE_BREAK_EVEN, "BTC", 1, t0, True, {"old_sl": 88950.0, "new_sl": 90000.0}))
    assert not adapter.render(ev_be).ok
    ev_ptp = envelope_from_engine_event(EngineEvent("E4", "S1", EngineEventType.PARTIAL_TP, "BTC", 1, t0, True, {"exit_price": 91500.0, "closed_qty": 0.05}))
    assert not adapter.render(ev_ptp).ok

    # Silent risk drift (>20% off) blocked by RiskParityGuard
    drifted = check_fxmate_risk_parity(ev_mkt_btc, FXMateRiskConfig(mode="risk_pct_of_balance", risk_pct=0.05))
    assert not drifted.ok and "dérive de risque" in (drifted.block_reason or "")

    # Verified onboarding profile with explicit confirmed template CAN emit follow-up commands
    verified_profile = FXMateChannelProfile(
        profile_name="thybor-verified",
        verified_with_fxmate_support=True,
        supports_break_even_cmd=True,
        custom_templates={"MOVE_BREAK_EVEN": "BE {symbol} SL {new_sl} ({signal_id})"},
    )
    adapter_ver = FXMateAdapter(verified_profile, mapper, aligned_risk)
    r_be = adapter_ver.render(ev_be)
    assert r_be.ok and r_be.text == "BE BTCUSD+ SL 90000.0 (S1)"

    # Compatibility matrix covers all 8 core dimensions
    assert len(fxmate_compatibility_matrix()) >= 8


def test_fxmate_reconciler_detects_missing_orphans_lot_drift_and_missing_sl():
    rec = FXMateReconciler(max_time_delta_seconds=60, max_price_slip_pct=0.005, max_lot_drift_pct=0.20)
    sent = [
        SentSignalRecord("SIG-1", "BTC", "BTCUSD+", 1, "2026-04-01T10:00:00+00:00", 90000.0, 88950.0, expected_lots=0.02),
        SentSignalRecord("SIG-2", "ETH", "ETHUSD+", -1, "2026-04-01T10:10:00+00:00", 3000.0, 3035.0, expected_lots=0.10),
    ]
    executed = [
        ObservedMT5Execution("TK-1", "BTCUSD+", 1, "2026-04-01T10:00:04+00:00", 90050.0, None, 0.05, comment="SIG-1"),
        ObservedMT5Execution("TK-ORPHAN", "SOLUSD+", 1, "2026-04-01T10:20:00+00:00", 180.0, 175.0, 0.10),
    ]
    report = rec.reconcile(sent, executed)
    assert report["fxmate_realtime_api_available"] is False
    assert report["matched_count"] == 1
    assert len(report["missing_signals"]) == 1 and report["missing_signals"][0]["signal_id"] == "SIG-2"
    assert len(report["orphan_executions"]) == 1 and report["orphan_executions"][0]["ticket"] == "TK-ORPHAN"
    joined = " | ".join(report["anomalies"])
    assert "SL absent" in joined and "dérive de lot" in joined


# ---------- 6. Vantage MT5 Compatibility & 50 EUR Capital Feasibility ----------
def test_vantage_50_eur_incompatibility_and_no_broker_order_paths():
    btc = next(c for c in INDICATIVE_VANTAGE_CONTRACTS if c.armand_base == "BTC")
    res_50_20 = evaluate_instrument_feasibility(btc, capital_eur=50.0, broker_leverage=20.0)
    assert not res_50_20["can_size_respecting_armand"]
    assert not res_50_20["can_partial_close_50pct"]
    assert not res_50_20["feasible_full_rules"]
    assert res_50_20["min_capital_for_partial_close_eur"] > 1000.0

    full = analyze_vantage_compatibility()
    assert "INCOMPATIBLE" in full["verdict_50_eur"]
    assert "NON DÉMONTRÉE" in full["verdict_ea_vantage"]
    assert len(PRE_REGISTERED_VARIANTS) == 5 and len(ARMAND_SYMBOLS) == 8

    # Safety scan: zero forbidden broker/order calls in armand package
    pkg_dir = Path(__file__).resolve().parents[1] / "src" / "ai_trader_optimizer" / "armand"
    forbidden = re.compile(r"order_send|import\s+MetaTrader5|from\s+MetaTrader5|mt5\.initialize|mt5\.login", re.IGNORECASE)
    for py_file in pkg_dir.rglob("*.py"):
        assert not forbidden.search(py_file.read_text(encoding="utf-8")), py_file


# ---------- engine 5.2.1: gap-aware stop / liquidation precedence (2026-11-24) ----------
def test_a_wick_beyond_the_liquidation_price_hits_the_stop_first_and_never_liquidates():
    # continuous opens (each bar opens at the previous close) but very long wicks (about 4 %), far beyond the
    # stop (1.17 %) and the isolated liquidation (about 2.8 %) at 30x: a continuous path reaches the stop first
    n_bars = 10 * 24 * 12
    rng = np.random.default_rng(5)
    idx = pd.date_range("2026-01-01T00:00:00Z", periods=n_bars, freq="5min", tz="UTC")
    closes = 100.0 * np.exp(np.cumsum(rng.normal(0.0, 0.003, n_bars)))
    opens = np.concatenate(([100.0], closes[:-1]))
    highs = np.maximum(opens, closes) * 1.04
    lows = np.minimum(opens, closes) * 0.96
    vols = np.full(n_bars, 1e6)
    bars = pd.DataFrame({"open": opens, "high": highs, "low": lows, "close": closes, "volume": vols, "quote_volume": vols * closes}, index=idx)
    specs = default_instruments()
    funding = pd.DataFrame({"funding_rate": [0.0] * 30}, index=pd.date_range("2026-01-01T00:00:00Z", periods=30, freq="8h", tz="UTC"))
    datasets = {"SOL": SymbolDataset("SOL", specs["SOL"].futures_symbol, bars, funding, {})}
    cfg = replace(original_v52_config(), symbols=("SOL",))
    rep = run_armand_backtest(datasets, cfg, start="2026-01-03T00:00:00Z", end="2026-01-10T23:55:00Z", initial_capital=10_000.0)
    assert rep.summary["trades"] > 0
    assert rep.summary["liquidations"] == 0



def test_a_stop_placed_beyond_the_liquidation_price_is_never_reached_the_position_is_liquidated():
    n_bars = 10 * 24 * 12
    rng = np.random.default_rng(9)
    idx = pd.date_range("2026-01-01T00:00:00Z", periods=n_bars, freq="5min", tz="UTC")
    closes = 0.005 * np.exp(np.cumsum(rng.normal(0.0, 0.003, n_bars)))
    opens = np.concatenate(([0.005], closes[:-1]))
    bars = pd.DataFrame({"open": opens, "high": np.maximum(opens, closes) * 1.03, "low": np.minimum(opens, closes) * 0.97,
                         "close": closes, "volume": np.full(n_bars, 1e9), "quote_volume": np.full(n_bars, 1e9) * closes}, index=idx)
    specs = default_instruments()
    funding = pd.DataFrame({"funding_rate": [0.0] * 30}, index=pd.date_range("2026-01-01T00:00:00Z", periods=30, freq="8h", tz="UTC"))
    datasets = {"PUMP": SymbolDataset("PUMP", specs["PUMP"].futures_symbol, bars, funding, {})}
    # stop at -70 % ROI = 2.33 % at 30x, beyond PUMP's liquidation (about 1.83 %): every stopped trade must be a liquidation
    cfg = replace(original_v52_config(), symbols=("PUMP",), sl_roi=0.70, min_net_rr=0.0)
    rep = run_armand_backtest(datasets, cfg, start="2026-01-03T00:00:00Z", end="2026-01-10T23:55:00Z", initial_capital=10_000.0)
    reasons = {t["reason"] for t in rep.trades}
    assert rep.summary["liquidations"] > 0 and "stop_loss" not in reasons


# ---------- import of Thybor's original history (no credential, file only) ----------
def test_thybor_history_import_normalises_rejects_and_matches_without_any_credential(tmp_path: Path):
    from ai_trader_optimizer.armand.thybor_import import (
        HistoryImportError,
        compare_with_reproduction,
        load_history,
        summarise,
    )

    csv = tmp_path / "export.csv"
    csv.write_text(
        "Date ouverture;Clôture;Symbole;Sens;Prix entrée;Prix sortie;Quantité;Frais;PnL;Levier\n"
        "2026-01-05 10:00:00;2026-01-05 12:00:00;BTCUSDT;Long;100;101;1;0.1;0.9;30\n"
        "2026-01-05 11:00:00;2026-01-05 13:00:00;ETH-USDT-PERP;Short;50;51;2;0.1;-2.1;30\n"
        "2026-01-06 09:00:00;2026-01-06 10:00:00;DOGEUSDT;Long;1;1;1;0;0;30\n",
        encoding="utf-8")
    hist = load_history(csv)
    assert len(hist.trades) == 2 and hist.rejected_rows[0]["raison"] == "instrument hors des 8 d'Armand"
    assert set(hist.trades["symbol"]) == {"BTC", "ETH"} and list(hist.trades["direction"]) == [1, -1]
    assert summarise(hist.trades)["resultat_total"] == -1.2
    ours = pd.DataFrame({"symbol": ["BTC", "SOL"], "direction": [1, 1], "opened_at": ["2026-01-05T10:05:00Z", "2026-01-05T10:00:00Z"],
                         "closed_at": ["2026-01-05T12:00:00Z", "2026-01-05T12:00:00Z"], "entry_price": [100.1, 20.0],
                         "exit_price": [101.0, 20.5], "net_pnl": [0.8, 3.0]})
    rep = compare_with_reproduction(hist, ours)
    assert rep["rapproches"] == 1 and rep["seulement_chez_thybor"] == 1 and rep["seulement_dans_la_reproduction"] == 1
    assert rep["meme_signe_de_resultat_pct"] == 100.0
    leak = tmp_path / "leak.csv"
    leak.write_text("time,symbol,side,pnl,api_key\n2026-01-05,BTCUSDT,buy,1,abc\n", encoding="utf-8")
    with pytest.raises(HistoryImportError):
        load_history(leak)
