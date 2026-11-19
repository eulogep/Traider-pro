"""Frontier risk engine and generic robot (simulation mode): normal path and incidents. No broker, no network, no real data.
A simulated broker injects the faults; the tests state what the robot must do in each case."""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import pytest

from ai_trader_optimizer.frontier.execution import (
    AuditJournal,
    BrokerError,
    DonchianReference,
    Robot,
    SimBroker,
    run_simulation,
)
from ai_trader_optimizer.frontier.risk import (
    Account,
    Position,
    Proposal,
    Quote,
    RiskEngine,
    RiskLimits,
    SymbolSpec,
)

T0 = datetime(2026, 1, 5, 10, 0, 0)
XAU = SymbolSpec("XAUUSD", 100.0, 0.01, 0.01, 50.0, min_stop=0.5, max_spread=0.6, margin_rate=0.01, group="metals")
XAG = SymbolSpec("XAGUSD", 5000.0, 0.01, 0.01, 50.0, min_stop=0.05, max_spread=0.06, margin_rate=0.01, group="metals")
EUR = SymbolSpec("EURUSD", 100_000.0, 0.01, 0.01, 50.0, min_stop=0.0005, max_spread=0.0003, margin_rate=0.01, group="fx")
SPECS = {s.symbol: s for s in (XAU, XAG, EUR)}
EXPECTED = {"server": "SIMULATION", "account": "sim-0001", "currency": "USD"}


def prop(n: int, side: int = 1, stop: float = 1995.0, t: datetime = T0, symbol: str = "XAUUSD") -> Proposal:
    return Proposal(f"s{n}", "test", symbol, side, stop, None, t)


def account(equity: float = 10_000.0) -> Account:
    return Account(equity, equity, T0.date(), equity)


def quote(bid: float = 2000.0, spread: float = 0.2, t: datetime = T0) -> Quote:
    return Quote("XAUUSD", bid, bid + spread, t)


@pytest.fixture()
def rig(tmp_path):
    def make(limits: RiskLimits | None = None, info: dict | None = None, balance: float = 10_000.0, broker: SimBroker | None = None,
             name: str = "state"):
        b = broker or SimBroker(SPECS, balance, info)
        if "XAUUSD" not in b.quotes:
            b.set_quote("XAUUSD", 2000.0, 2000.2, T0)
        robot = Robot(b, RiskEngine(limits or RiskLimits(), SPECS), [], AuditJournal(tmp_path / "audit.jsonl"), tmp_path / f"{name}.json",
                      EXPECTED, halt_file=tmp_path / "HALT")
        robot.start(T0)
        return robot, b
    return make


def events(robot: Robot, name: str) -> list[dict]:
    return [e for e in robot.journal.entries() if e["event"] == name]


# ---------------------------------------------------------------- risk engine
def test_size_comes_from_the_stop_and_is_never_rounded_up():
    eng = RiskEngine(RiskLimits(), SPECS)
    d = eng.check(prop(1, stop=1995.2), account(), quote(), T0)                 # buy at 2000.2, stop 5.0 away, 0.5 % of 10,000
    assert d.allowed and d.lots == pytest.approx(0.10) and d.risk_amount == pytest.approx(50.0)
    d = eng.check(prop(2, stop=1993.2), account(), quote(), T0)                 # 7.0 away: 0.0714 lot is cut to 0.07
    assert d.allowed and d.lots == pytest.approx(0.07) and d.risk_amount == pytest.approx(49.0)
    d = eng.check(prop(3, stop=1940.2), account(), quote(), T0)                 # 60 away: 0.0083 lot does not exist
    assert not d.allowed and d.lots == 0 and "lot minimal" in d.reasons[0]
    short = eng.check(prop(4, side=-1, stop=2005.0), account(), quote(), T0)    # sell at the bid, stop above
    assert short.allowed and short.lots == pytest.approx(0.10)


@pytest.mark.parametrize("change, reason", [
    (dict(q=replace(quote(), time=T0 - timedelta(seconds=30))), "périmée"),
    (dict(q=replace(quote(), time=T0 + timedelta(seconds=5))), "horloge"),
    (dict(q=quote(spread=0.9)), "spread anormal"),
    (dict(q=None), "aucune cotation"),
    (dict(q=replace(quote(), ask=1999.0)), "invalide"),
    (dict(p=prop(1, stop=2010.0)), "mauvais côté"),
    (dict(p=prop(1, stop=1999.9)), "minimum du courtier"),
    (dict(p=prop(1, side=0)), "sens invalide"),
    (dict(p=prop(1, symbol="BTCUSD")), "sans spécification"),
])
def test_bad_inputs_are_refused_with_their_reason(change, reason):
    d = RiskEngine(RiskLimits(), SPECS).check(change.get("p", prop(1)), account(), change.get("q", quote()), T0)
    assert not d.allowed and d.lots == 0 and any(reason in r for r in d.reasons), d.reasons


def test_no_reinforcement_position_count_exposure_and_budgets():
    eng, acct = RiskEngine(RiskLimits(), SPECS), account()
    acct.positions = [Position("P1", "XAUUSD", 1, 0.10, 2000.0, 1995.0, "a")]
    assert "aucun renfort" in " ".join(eng.check(prop(1), acct, quote(), T0).reasons)           # never add to a position
    eur = Quote("EURUSD", 1.1000, 1.1001, T0)
    ok = eng.check(Proposal("e1", "t", "EURUSD", 1, 1.0951, None, T0), acct, eur, T0)
    assert ok.allowed and ok.lots == pytest.approx(0.10)                                        # another group: allowed
    acct.positions += [Position("P2", "EURUSD", 1, 0.10, 1.1, 1.095, "b"), Position("P3", "XAGUSD", 1, 0.01, 25.0, 24.0, "c")]
    assert "nombre maximal" in " ".join(eng.check(Proposal("x", "t", "EURUSD", -1, 1.2, None, T0), acct, eur, T0).reasons)
    heavy = account()
    heavy.positions = [Position("P1", "XAGUSD", 1, 0.30, 25.0, 24.9, "a")]                       # 37,500 of notional in metals
    d = RiskEngine(RiskLimits(max_group_exposure=4.0), SPECS).check(prop(1, stop=1998.2), heavy, quote(), T0)   # +0.25 lot = +50,000
    assert not d.allowed and any("groupe metals" in r for r in d.reasons)
    losing = Account(9_870.0, 10_000.0, T0.date(), 10_000.0, [Position("P1", "EURUSD", 1, 0.10, 1.1, 1.095, "a")])
    d = eng.check(prop(1, stop=1995.2), losing, quote(), T0)       # 130 lost today + 50 at risk + 49 asked > 200
    assert not d.allowed and any("journalier" in r for r in d.reasons)
    naked = Account(10_000.0, 10_000.0, T0.date(), 10_000.0, [Position("P1", "EURUSD", 1, 0.10, 1.1, None, "a")])
    assert not eng.check(prop(1), naked, quote(), T0).allowed      # an open position without a stop is unbounded risk


def test_limits_halt_or_pause_and_a_broken_engine_refuses():
    eng, acct = RiskEngine(RiskLimits(), SPECS), account()
    assert eng.mark(acct, 9_850.0, T0) == [] and acct.paused_day is None
    assert eng.mark(acct, 9_790.0, T0) == ["flatten"] and acct.paused_day == T0.date() and acct.halted is None    # -2.1 % today
    assert not eng.check(prop(1), acct, quote(), T0).allowed
    tomorrow = T0 + timedelta(days=1)
    assert eng.mark(acct, 9_790.0, tomorrow) == [] and eng.check(prop(1), acct, quote(t=tomorrow), tomorrow).allowed   # a new day
    assert "flatten" in eng.mark(acct, 8_990.0, tomorrow) and acct.halted                                           # -10.1 % from the peak
    later = T0 + timedelta(days=30)
    eng.mark(acct, 8_990.0, later)
    assert not eng.check(prop(1), acct, quote(t=later), later).allowed          # only a human clears a halt
    series = account()
    for _ in range(4):
        eng.record_close(series, -10.0)
    assert series.paused_day == T0.date()
    eng.record_close(series, +5.0)
    assert series.consecutive_losses == 0
    broken = RiskEngine(RiskLimits(), {"XAUUSD": replace(XAU, volume_step=0.0)})
    d = broken.check(prop(1), account(), quote(), T0)
    assert not d.allowed and "en défaut" in d.reasons[0]                         # fail-closed
    assert eng.mark(account(), float("nan"), T0) == ["flatten"]


# ---------------------------------------------------------------- robot: the normal path
def test_a_valid_signal_becomes_one_order_with_a_stop_and_a_full_trail(rig):
    robot, broker = rig()
    assert robot.submit(prop(1, stop=1995.2), T0) == "filled"
    assert len(broker.sent) == 1 and broker.sent[0]["lots"] == pytest.approx(0.10)
    (pos,) = broker.positions()
    assert pos.stop == 1995.2 and pos.signal_id == "s1" and robot.tracked == {pos.id: "s1"}
    entry = events(robot, "signal")[-1]
    assert entry["outcome"] == "filled" and entry["risk"] == 50.0 and entry["position"] == pos.id
    assert json.loads((robot.state_path).read_text(encoding="utf-8"))["signals"] == {"s1": "filled"}
    assert robot.submit(prop(1, stop=1995.2), T0) == "duplicate" and len(broker.sent) == 1       # the same signal is never sent twice


def test_invalid_stale_or_refused_signals_send_nothing(rig):
    robot, broker = rig()
    assert robot.submit(prop(1, t=T0 - timedelta(minutes=10)), T0) == "refused"                  # too old
    assert robot.submit(prop(2, stop=float("nan")), T0) == "refused"
    broker.set_quote("XAUUSD", 2000.0, 2001.5, T0)                                               # spread of 1.5
    assert robot.submit(prop(3), T0) == "refused" and "spread anormal" in events(robot, "signal")[-1]["reasons"]
    broker.set_quote("XAUUSD", 2000.0, 2000.2, T0 - timedelta(minutes=1))                        # frozen data
    assert robot.submit(prop(4), T0) == "refused" and "cotation périmée" in events(robot, "signal")[-1]["reasons"]
    assert broker.sent == [] and broker.positions() == []


# ---------------------------------------------------------------- robot: broker incidents
def test_rejections_are_final_except_a_requote_which_gets_one_fresh_attempt(rig):
    robot, broker = rig()
    broker.faults = ["reject:no_money"]
    assert robot.submit(prop(1), T0) == "rejected" and len(broker.sent) == 1                     # insufficient margin: no retry
    broker.faults = ["reject:requote"]
    assert robot.submit(prop(2), T0) == "filled" and len(broker.sent) == 3 and len(events(robot, "retry")) == 1
    robot.flatten(T0, "test")
    broker.faults = ["reject:requote", "reject:requote"]
    assert robot.submit(prop(3), T0) == "rejected" and len(broker.sent) == 5                     # two attempts, never more
    assert robot.signals == {"s1": "rejected", "s2": "filled", "s3": "rejected"}
    broker.faults = ["reject:invalid_stops"]
    assert robot.submit(prop(4), T0) == "rejected" and events(robot, "signal")[-1]["reason"] == "invalid_stops"


def test_a_partial_fill_is_tracked_as_it_is_and_never_completed_by_a_second_order(rig):
    robot, broker = rig()
    broker.faults = ["partial"]
    assert robot.submit(prop(1, stop=1995.2), T0) == "partial" and len(broker.sent) == 1
    assert broker.positions()[0].lots == pytest.approx(0.05) and robot.acct.positions[0].lots == pytest.approx(0.05)
    e = events(robot, "signal")[-1]
    assert e["lots"] == 0.05 and e["asked"] == pytest.approx(0.10)


def test_a_lost_answer_is_never_followed_by_a_second_order(rig):
    robot, broker = rig()
    broker.faults = ["disconnect_after"]                                    # executed, but the robot never hears it
    assert robot.submit(prop(1), T0) == "unknown" and robot.signals["s1"] == "pending"
    robot.on_tick(T0 + timedelta(seconds=1))                                # still offline: no decision
    assert events(robot, "offline") and robot.submit(prop(2), T0 + timedelta(seconds=1)) == "no_connection"
    broker.connected = True
    robot.on_tick(T0 + timedelta(seconds=2))
    assert robot.signals["s1"] == "filled" and len(events(robot, "adopted")) == 1 and len(broker.positions()) == 1
    assert robot.submit(prop(1), T0 + timedelta(seconds=2)) == "duplicate" and len(broker.sent) == 1
    robot2, broker2 = rig(broker=SimBroker(SPECS), name="second")
    broker2.faults = ["disconnect_before"]                                  # this time nothing was executed
    assert robot2.submit(prop(7), T0) == "unknown"
    broker2.connected = True
    robot2.on_tick(T0 + timedelta(seconds=2))
    assert robot2.signals["s7"] == "not_executed" and broker2.positions() == []
    assert robot2.submit(prop(7), T0 + timedelta(seconds=2)) == "duplicate" and len(broker2.sent) == 1   # a stale signal is not replayed


def test_restart_resumes_from_the_saved_state_without_a_duplicate(rig):
    robot, broker = rig()
    robot.submit(prop(1), T0)
    robot.engine.mark(robot.acct, 10_400.0, T0)                             # a peak to remember
    robot._save()
    again, _ = rig(broker=broker)                                           # terminal restarted: new object, same files, same account
    assert again.signals == {"s1": "filled"} and len(again.acct.positions) == 1 and again.acct.peak_equity == 10_400.0
    assert again.submit(prop(1), T0) == "duplicate" and len(broker.sent) == 1 and events(again, "resume")
    again.kill(T0, "essai")
    third, _ = rig(broker=broker)
    assert third.acct.halted == "essai" and third.submit(prop(9), T0) == "refused"   # a halt survives a restart


def test_an_unknown_position_or_a_wrong_account_halts_the_robot(rig):
    robot, broker = rig()
    broker.open.append(Position("MANUAL", "XAUUSD", 1, 1.0, 2000.0, 1990.0, "opened by hand"))
    robot.on_tick(T0 + timedelta(seconds=1))
    assert "position inconnue" in robot.acct.halted and robot.submit(prop(1), T0 + timedelta(seconds=1)) == "refused"
    assert [p.id for p in broker.positions()] == ["MANUAL"]                 # the robot does not touch what it does not own
    for info, reason in (({"real": True}, "réel"), ({"account": "another"}, "différent"), ({"trade_allowed": False}, "non autorisé")):
        base = {"server": "SIMULATION", "account": "sim-0001", "currency": "USD", "real": False, "trade_allowed": True}
        r, b = rig(broker=SimBroker(SPECS, info={**base, **info}), name=reason)   # another installation, its own state
        assert reason in r.acct.halted and r.submit(prop(1), T0) == "refused" and b.sent == []


def test_a_position_without_a_broker_side_stop_is_closed_at_once(rig):
    robot, broker = rig()
    broker.faults = ["no_stop"]
    robot.submit(prop(1), T0)
    assert broker.positions() == [] and events(robot, "stop_missing") and robot.tracked == {}
    broker.faults = ["no_stop", "close_refused"]                            # and when the close is refused, it is retried
    robot.submit(prop(2), T0)
    assert len(broker.positions()) == 1 and events(robot, "close_failed")
    robot.on_tick(T0 + timedelta(seconds=1))
    assert broker.positions() == []


# ---------------------------------------------------------------- robot: limits and emergency stop
def test_daily_loss_flattens_and_pauses_then_drawdown_halts_for_good(rig):
    robot, broker = rig(RiskLimits(risk_per_trade=0.02, max_daily_loss=0.02, max_drawdown=0.04))
    assert robot.submit(prop(1, stop=1980.2), T0) == "filled"               # 0.10 lot, 200 at risk
    broker.set_quote("XAUUSD", 1979.0, 1979.2, T0 + timedelta(seconds=5))   # the broker's stop is hit at 1979.0, beyond 1980.2
    robot.on_tick(T0 + timedelta(seconds=6))
    closed = events(robot, "closed")[-1]
    assert closed["pnl"] == pytest.approx(-212.0) and closed["pnl"] < -200.0  # a gap: the loss EXCEEDS the planned risk
    assert robot.acct.paused_day == T0.date() and robot.acct.halted is None
    assert robot.submit(prop(2, t=T0 + timedelta(seconds=6), stop=1970.0), T0 + timedelta(seconds=6)) == "refused"
    day2 = T0 + timedelta(days=1)
    broker.set_quote("XAUUSD", 1979.0, 1979.2, day2)
    robot.on_tick(day2)
    tight = RiskEngine(RiskLimits(risk_per_trade=0.02, max_daily_loss=0.02, max_drawdown=0.03), SPECS)
    assert "drawdown" in " ".join(tight.check(prop(3, t=day2, stop=1959.2), robot.acct, broker.quote("XAUUSD"), day2).reasons)   # a smaller budget would refuse
    assert robot.submit(prop(3, t=day2, stop=1959.2), day2) == "filled"
    broker.set_quote("XAUUSD", 1958.0, 1958.2, day2 + timedelta(seconds=5))
    robot.on_tick(day2 + timedelta(seconds=6))
    assert robot.acct.halted == "drawdown maximal atteint" and broker.positions() == []
    day9 = T0 + timedelta(days=9)
    broker.set_quote("XAUUSD", 1958.0, 1958.2, day9)
    robot.on_tick(day9)
    assert robot.submit(prop(4, t=day9, stop=1950.0), day9) == "refused"    # still halted days later


def test_emergency_stop_file_closes_everything_and_blocks_entries(rig):
    robot, broker = rig()
    robot.submit(prop(1), T0)
    robot.halt_file.write_text("stop", encoding="utf-8")
    robot.on_tick(T0 + timedelta(seconds=1))
    assert robot.acct.halted == "arrêt d'urgence demandé" and broker.positions() == []
    assert robot.submit(prop(2, t=T0 + timedelta(seconds=1)), T0 + timedelta(seconds=1)) == "refused"


def test_a_clock_going_backwards_halts(rig):
    robot, _ = rig()
    robot.on_tick(T0 - timedelta(days=1))
    assert robot.acct.halted == "horloge revenue en arrière"


def test_the_audit_journal_detects_tampering(rig, tmp_path):
    robot, _ = rig()
    robot.submit(prop(1), T0)
    path = tmp_path / "audit.jsonl"
    assert len(AuditJournal(path).entries()) >= 2
    path.write_text(path.read_text(encoding="utf-8").replace('"outcome": "filled"', '"outcome": "refused"'), encoding="utf-8")
    with pytest.raises(BrokerError, match="altéré"):
        AuditJournal(path).entries()


# ---------------------------------------------------------------- end to end, simulation mode
def bars(n: int = 600, seed: int = 3) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    close = 2000.0 + np.cumsum(rng.normal(0.0, 1.5, n))
    open_ = np.r_[2000.0, close[:-1]]
    idx = pd.date_range("2026-01-05 01:00", periods=n, freq="1h")
    return pd.DataFrame({"open": open_, "high": np.maximum(open_, close) + rng.random(n), "low": np.minimum(open_, close) - rng.random(n),
                         "close": close, "spread": 0.2}, index=idx)


def simulate(tmp_path, name: str, data: pd.DataFrame, broker: SimBroker | None = None, **window) -> tuple[dict, Robot, SimBroker]:
    broker = broker or SimBroker(SPECS)
    robot = Robot(broker, RiskEngine(RiskLimits(), SPECS), [DonchianReference()], AuditJournal(tmp_path / f"{name}.jsonl"),
                  tmp_path / f"{name}.json", EXPECTED)
    return run_simulation(robot, broker, "XAUUSD", data, **window), robot, broker


def test_the_generic_robot_runs_a_reference_strategy_end_to_end_and_deterministically(tmp_path):
    data = bars()
    out, robot, broker = simulate(tmp_path, "a", data)
    assert out["orders_sent"] > 5 and out["halted"] is None
    filled = [e for e in events(robot, "signal") if e["outcome"] in ("filled", "partial")]
    assert filled and all(e["lots"] >= 0.01 and e["risk"] <= 10_600 * 0.005 for e in filled)        # never more than the risk asked
    assert all(e["outcome"] != "duplicate" for e in events(robot, "signal"))
    assert len(broker.positions()) <= 1 and all(p.stop is not None for p in broker.positions())
    again, robot2, _ = simulate(tmp_path, "b", data)
    assert again["equity"] == out["equity"] and again["signals"] == out["signals"]                 # same inputs, same decisions
    assert [e["hash"] for e in robot.journal.entries()] == [e["hash"] for e in robot2.journal.entries()]


def test_a_restart_in_the_middle_of_a_session_changes_nothing(tmp_path):
    data = bars()
    whole, _, _ = simulate(tmp_path, "whole", data)
    broker = SimBroker(SPECS)
    simulate(tmp_path, "cut", data, broker, stop=300)
    resumed, robot, _ = simulate(tmp_path, "cut", data, broker, start=300)                          # same state file, same account
    assert events(robot, "resume") and resumed["halted"] is None
    assert resumed["signals"] == whole["signals"] and resumed["equity"] == pytest.approx(whole["equity"])


# ---------------------------------------------------------------- limits added on 2026-11-19
def test_the_lot_cap_only_ever_cuts_the_size_and_refuses_below_the_minimum():
    eng = RiskEngine(RiskLimits(max_total_lots=0.04), SPECS)
    d = eng.check(prop(1, stop=1995.2), account(), quote(), T0)                 # the risk alone would give 0.10 lot
    assert d.allowed and d.lots == pytest.approx(0.04) and d.risk_amount < 50.0
    full = account()
    full.positions = [Position("P1", "XAGUSD", 1, 0.04, 25.0, 24.0, "x")]       # the cap counts every instrument
    d = RiskEngine(RiskLimits(max_total_lots=0.04, max_gross_exposure=99, max_group_exposure=99), SPECS).check(prop(2, stop=1995.2), full, quote(), T0)
    assert not d.allowed and any("lot minimal" in r for r in d.reasons)


def test_orders_per_day_are_counted_when_sent_reset_at_midnight_and_kept_across_a_restart(rig):
    robot, broker = rig(RiskLimits(max_orders_per_day=1))
    assert robot.submit(prop(1, stop=1995.2), T0) == "filled" and robot.acct.orders_today == 1
    robot.flatten(T0, "essai")
    assert robot.submit(prop(2, stop=1995.2), T0) == "refused"
    assert "nombre maximal d'ordres du jour atteint" in events(robot, "signal")[-1]["reasons"]
    again, _ = rig(RiskLimits(max_orders_per_day=1), broker=broker)            # a restart gives no new allowance
    assert again.acct.orders_today == 1 and again.submit(prop(3, stop=1995.2), T0) == "refused"
    tomorrow = T0 + timedelta(days=1)
    broker.set_quote("XAUUSD", 2000.0, 2000.2, tomorrow)
    again.on_tick(tomorrow)
    assert again.acct.orders_today == 0 and again.submit(prop(4, stop=1995.2, t=tomorrow), tomorrow) == "filled"


def test_a_lost_answer_still_counts_as_a_sent_order(rig):
    robot, broker = rig(RiskLimits(max_orders_per_day=1))
    broker.faults = ["disconnect_after"]
    assert robot.submit(prop(1, stop=1995.2), T0) == "unknown" and robot.acct.orders_today == 1
