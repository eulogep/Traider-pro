"""Safety locks of the MT5 tooling (mt5/): our experts can only run inside the Strategy Tester; the runner never
handles credentials, never allows live trading and never launches a third-party .ex5."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

MT5 = Path(__file__).resolve().parents[2] / "mt5"
EXPERTS = sorted((MT5 / "experts").glob("*.mq5"))
TESTER_GUARD = re.compile(r"if\s*\(\s*!\s*MQLInfoInteger\s*\(\s*MQL_TESTER\s*\)\s*\)")
ORDER_CALLS = re.compile(r"\b(OrderSend|OrderSendAsync|PositionOpen|\.Buy\(|\.Sell\(|BuyLimit|SellLimit|BuyStop|SellStop)")
GOLD = (MT5 / "experts" / "ATO_Gold_EA.mq5").read_text()
CORE = (MT5 / "experts" / "AtoGoldCore.mqh").read_text()


def test_every_expert_refuses_to_start_outside_the_tester():
    # a new expert is added consciously
    assert {p.stem for p in EXPERTS} == {"ATO_Baseline", "ATO_ExportBars", "ATO_Gold_EA", "ATO_GoldCore_Tests", "ATO_Gold_Pilot", "ATO_PilotCore_Tests", "ATO_Gold_Pilot_Demo",
                                           "ATO_Frontier_EA",  # Frontier mission, 2026-11-12: tester only, see test_frontier_mq5.py
                                           "ATO_ORB_Classic"}  # EXP-0017, 2026-12-16: tester-only prototype, see test_orb_mt5.py
    for p in EXPERTS:
        if p.stem == "ATO_Gold_Pilot_Demo":
            continue  # the only exception, authorised in writing by the owner on 2026-11-09: see test_the_authorised_demo_expert_is_exactly_the_frozen_source_plus_the_patch
        init = p.read_text().split("int OnInit()")[1].split("\n  }")[0]
        assert TESTER_GUARD.search(init) and "INIT_FAILED" in init, p.name


def test_the_bar_export_contains_no_order_function():
    src = (MT5 / "experts" / "ATO_ExportBars.mq5").read_text()
    assert ORDER_CALLS.search(src) is None and "Trade.mqh" not in src


def test_orders_of_the_baseline_are_preceded_by_a_second_tester_lock():
    src = (MT5 / "experts" / "ATO_Baseline.mq5").read_text()
    first_order = ORDER_CALLS.search(src).start()
    guards = [m.start() for m in TESTER_GUARD.finditer(src)]
    assert len(guards) == 2 and guards[1] < first_order
    assert "AccountInfoString" not in src and "ACCOUNT_LOGIN" not in src  # no account identity read


def test_the_runner_forbids_live_trading_and_handles_no_credential():
    src = (MT5 / "run_tester.py").read_text()
    assert "AllowLiveTrading=0" in src and "AllowDllImport=0" in src and "ShutdownTerminal=1" in src
    assert not re.search(r"(?i)\b(login|password)\s*=", src)
    assert 'Expert=ATO\\\\{expert}' in src  # only our folder
    calls = re.findall(r'run_test\("([^"]+)"', src)
    assert set(calls) == {"ATO_Baseline", "ATO_ExportBars"}


def test_every_order_of_the_gold_ea_is_behind_a_second_tester_lock():
    """Opening and closing each live in one function, and each starts by refusing to act outside the tester."""
    assert len(re.findall(r"\.Buy\(|\.Sell\(", GOLD)) == 2 and len(re.findall(r"\.PositionClose\(", GOLD)) == 1
    assert "OrderSend" not in GOLD and "PositionOpen" not in GOLD
    assert len(TESTER_GUARD.findall(GOLD)) == 3  # OnInit, ClosePosition, OpenPosition
    for signature, call in (("bool ClosePosition(", ".PositionClose("), ("bool OpenPosition(", ".Buy(")):
        body = GOLD.split(signature)[1].split("\n  }")[0]
        assert TESTER_GUARD.search(body) and TESTER_GUARD.search(body).start() < body.index(call), signature


def test_the_gold_ea_has_no_way_out_of_the_tester():
    for forbidden in ("WebRequest", "Socket", "#import", ".dll", "AccountInfoString", "ACCOUNT_LOGIN", "SendNotification", "SendMail"):
        assert forbidden not in GOLD and forbidden not in CORE, forbidden


def test_the_gold_ea_never_sizes_up_after_a_loss_and_always_sends_a_stop():
    inputs = "\n".join(ln for ln in GOLD.splitlines() if ln.startswith("input "))
    assert not re.search(r"(?i)martingale|multiplier|grid|averag", inputs)
    # the size depends on current equity and the stop distance, it never receives the past results
    signature = CORE.split("double AtoLots(")[1].split(")")[0]
    assert not re.search(r"(?i)loss(es|count|streak)|consec|last", signature.replace("lossPerLotAtStop", ""))
    assert ".Buy(lots, _Symbol, entry, sl, tp," in GOLD and ".Sell(lots, _Symbol, entry, sl, tp," in GOLD
    # the only way to send a wrong stop or to lift the budget is the fault injection, off by default
    assert re.search(r"input int\s+InpDiagFault\s*=\s*0;", GOLD)
    assert re.search(r"InpDiagFault == 2\)\s*\n\s*sl = ", GOLD) and re.search(r"InpDiagFault == 3\)\s*\n\s*sl = 0\.0", GOLD)


def test_the_demo_variant_is_an_unapplied_patch_that_still_refuses_real_accounts():
    """Owner's request of 2026-11-08: a demo launch is prepared, orders on a demo account are NOT authorised."""
    assert "ACCOUNT_TRADE_MODE" not in GOLD and "InpHumanApproval" not in GOLD  # the expert of the repo has no demo path
    assert not [p for p in (MT5 / "experts").glob("*[Dd]emo*") if p.name != "ATO_Gold_Pilot_Demo.mq5"]  # nothing the compile step could pick up  # the authorised Pilot demo expert is the only one
    patch = (MT5 / "demo" / "ATO_Gold_EA_demo.patch").read_text()
    added = "\n".join(ln[1:] for ln in patch.splitlines() if ln.startswith("+") and not ln.startswith("+++"))
    assert 'AccountInfoInteger(ACCOUNT_TRADE_MODE) == ACCOUNT_TRADE_MODE_DEMO && AccountInfoString(ACCOUNT_SERVER) == "MetaQuotes-Demo"' in added
    assert "InpHumanApproval" in added and "DIAG_FAULT_FORBIDDEN" in added and "LIMITS_ABOVE_DEMO_CEILING" in added
    assert "ACCOUNT_LOGIN" not in added and "ACCOUNT_TRADE_MODE_REAL" not in added
    assert not re.search(r"(?i)\b(login|password)\s*=", added)
    # owner's authorisation of 2026-11-09 covers only the Pilot demo expert, 2026-11-16 → 2026-11-20; this ATO_Gold_EA patch stays unauthorised
    procedure = (MT5 / "DEMO_PROCEDURE.md").read_text(encoding="utf-8")
    assert "2026-11-16 au 2026-11-20 seulement" in procedure and "ATO_Gold_Pilot_Demo" in procedure and "Avant le 16 et après le 20, aucun ordre" in procedure


def test_the_demo_patch_still_applies_to_the_current_expert(tmp_path):
    """A stale patch would silently describe another robot: it has to be regenerated when the expert changes."""
    (tmp_path / "ATO_Gold_EA.mq5").write_text(GOLD)
    out = subprocess.run(["patch", "--dry-run", "-s", "ATO_Gold_EA.mq5", str(MT5 / "demo" / "ATO_Gold_EA_demo.patch")],
                         cwd=tmp_path, capture_output=True, text=True, check=False)
    assert out.returncode == 0, out.stdout + out.stderr


def test_the_gold_core_is_pure_and_its_unit_tests_send_no_order():
    assert ORDER_CALLS.search(CORE) is None and "Trade.mqh" not in CORE and "File" not in CORE
    tests = (MT5 / "experts" / "ATO_GoldCore_Tests.mq5").read_text()
    assert ORDER_CALLS.search(tests) is None and "Trade.mqh" not in tests


@pytest.fixture(scope="module")
def run_gold():
    sys.path.insert(0, str(MT5))
    try:
        import run_gold as module
    finally:
        sys.path.remove(str(MT5))
    return module


def test_gold_tooling_only_launches_our_experts_and_waits_for_the_grid(run_gold):
    src = (MT5 / "run_gold.py").read_text()
    assert {run_gold.EXPERT, run_gold.CORE_TESTS} == {"ATO_Gold_EA", "ATO_GoldCore_Tests"}
    assert re.findall(r"run_test\(([^,]+),", src) == ["expert"]
    assert "require_free_tester()\n    OUT.mkdir(parents=True, exist_ok=True)\n    run_test(" in src
    assert not re.search(r"(?i)\b(login|password)\s*=", src)
    assert run_gold.DEV_YEARS == ("2023", "2024")  # 2025 and 2026 stay reserved for a frozen version


def test_gold_scenarios_only_set_inputs_that_exist(run_gold):
    inputs = set(re.findall(r"^input\s+\w+\s+(Inp\w+)", GOLD, flags=re.M))
    for name, sc in run_gold.SCENARIOS.items():
        assert set(sc.sets) <= inputs, name
        assert name == "base" or sc.must, f"{name}: a protection scenario must say what has to be seen firing"
    assert "InpJournal" in inputs and "InpEmergencyAt" in inputs


def test_gold_journal_columns_match_the_expert(run_gold):
    header = re.search(r'"(time_server,[^"]*)\\n"', GOLD).group(1)
    assert header.split(",") == run_gold.COLUMNS
    assert re.search(r'StringFormat\("%s,%s,%s,%s,(%\.\df,|%d,)+%s\\n"', GOLD).group(0).count("%") == len(run_gold.COLUMNS)


def _row(event, when="2024.03.04 10:00:00", **kw):
    return {"time_server": when, "event": event, "direction": "", "reason": "", "lots": "0", "sl": "0", "tp": "0", "risk_usd": "0",
            "equity": "10000", "detail": "", **kw}


START = ("risk_pct=0.2500;max_positions=1;max_trades_day=2;max_total_lots=1.00;max_daily_loss_pct=1.000;max_drawdown_pct=10.000;"
         "max_consec_losses=4;donchian=20;ema=50;atr=14;sl_atr=2.00;tp_atr=3.00;diag_fault=0")


def _entered(when="2024.03.04 10:00:00", **kw):
    return _row("ENTERED", when, **{"lots": "0.04", "sl": "2000", "tp": "2100", "risk_usd": "24.9", **kw})


def _failures(rows, sc):
    return [name for name, ok, _ in sys.modules["run_gold"].check_journal(rows, sc) if not ok]


def _journal(*middle):
    return [_row("START", detail=START, reason="0.1.0"), *middle, _row("END", "2024.12.31 23:00:00")]


def test_gold_check_accepts_a_clean_run_and_rejects_a_truncated_one(run_gold):
    sc = run_gold.Scenario("test")
    clean = _journal(_entered(), _row("CLOSED", "2024.03.04 11:00:00"))
    assert _failures(clean, sc) == []
    assert _failures(clean[:-1], sc) == ["journal complet (START puis END)"]
    assert _failures([], sc) == ["journal complet (START puis END)"]


def test_gold_check_reports_a_run_without_any_trade_as_a_failure(run_gold):
    assert _failures(_journal(), run_gold.Scenario("test")) == ["des positions ouvertes et clôturées"]
    assert _failures(_journal(), run_gold.Scenario("test", zero_trades=True)) == []
    assert _failures(_journal(_entered(), _row("CLOSED")), run_gold.Scenario("test", zero_trades=True)) != []


@pytest.mark.parametrize(("entry", "expected"), [
    ({"sl": "0"}, "chaque position a un stop et un objectif"),
    ({"tp": "0"}, "chaque position a un stop et un objectif"),
    ({"lots": "1.5"}, "taille sous le plafond de lots"),
    ({"risk_usd": "40"}, "risque prévu dans la limite du pourcentage d'équité"),
])
def test_gold_check_catches_a_broken_entry(run_gold, entry, expected):
    assert _failures(_journal(_entered(**entry), _row("CLOSED")), run_gold.Scenario("test")) == [expected]


def test_gold_check_catches_broken_limits_and_protections(run_gold):
    sc = run_gold.Scenario("test")
    two_open = _journal(_entered(), _entered(), _row("CLOSED"), _row("CLOSED"))
    assert _failures(two_open, sc) == ["positions simultanées dans la limite"]
    three_a_day = _journal(*[r for _ in range(3) for r in (_entered(), _row("CLOSED"))])
    assert _failures(three_a_day, sc) == ["entrées par jour dans la limite"]
    after_halt = _journal(_entered(), _row("CLOSED"), _row("HALT", reason="MAX_DRAWDOWN"), _entered(), _row("CLOSED"))
    assert _failures(after_halt, sc) == ["aucune entrée après un arrêt"]
    open_at_end = _journal(_row("HALT", reason="EMERGENCY_STOP"), _entered("2024.03.03 10:00:00"))
    assert "aucune position ouverte à la fin après un arrêt" in _failures(open_at_end, sc)
    same_day = _journal(_entered("2024.03.04 09:00:00"), _row("CLOSED"), _row("PROTECTION", "2024.03.04 10:00:00", reason="DAILY_LOSS_LIMIT"),
                        _entered("2024.03.04 12:00:00"), _row("CLOSED"))
    assert _failures(same_day, sc) == ["pas d'entrée après la limite journalière du 2024.03.04"]
    next_day = _journal(_entered("2024.03.04 09:00:00"), _row("CLOSED"), _row("PROTECTION", "2024.03.04 10:00:00", reason="DAILY_LOSS_LIMIT"),
                        _entered("2024.03.05 12:00:00"), _row("CLOSED"))
    assert _failures(next_day, sc) == []
    in_pause = _journal(_entered("2024.03.04 09:00:00"), _row("CLOSED"),
                        _row("PROTECTION", "2024.03.04 10:00:00", reason="LOSS_STREAK_PAUSE", detail="until=2024.03.06 10:00"),
                        _entered("2024.03.05 12:00:00"), _row("CLOSED"))
    assert _failures(in_pause, sc) == ["pas d'entrée pendant la pause du 2024.03.04 10:00"]


def test_gold_check_fails_when_a_protection_never_fired(run_gold):
    """A protection scenario in which nothing fired proves nothing: it must not pass."""
    sc = run_gold.Scenario("test", must=(("HALT", "MAX_DRAWDOWN"),))
    assert _failures(_journal(_entered(), _row("CLOSED")), sc) == ["protection observée : HALT MAX_DRAWDOWN"]


def test_gold_verdict_never_calls_a_silent_or_losing_robot_a_success(run_gold):
    assert run_gold.verdict(0, 0, None, False) == "AUCUN_TRADE"
    assert run_gold.verdict(0, None, None, False) == "AUCUN_TRADE"
    assert run_gold.verdict(0, 0, None, True) == "AUCUN_TRADE_ATTENDU"
    assert run_gold.verdict(5, 5, -12.0, False) == "FONCTIONNEL_NON_RENTABLE"
    assert run_gold.verdict(5, 5, 0.0, False) == "FONCTIONNEL_NON_RENTABLE"
    assert run_gold.verdict(5, None, None, False) == "RAPPORT_ILLISIBLE"
    positive = run_gold.VERDICTS[run_gold.verdict(5, 5, 12.0, False)]
    assert "ni validation, ni promesse" in positive and "non rentable" in run_gold.VERDICTS["FONCTIONNEL_NON_RENTABLE"]


@pytest.fixture(scope="module")
def behaviour_module():
    sys.path.insert(0, str(MT5))
    try:
        import behaviour as module
    finally:
        sys.path.remove(str(MT5))
    return module


def test_behaviour_reproduces_the_reference_collapse_of_v370(behaviour_module):
    """Against the reference report: figures already established independently (quant/docs/REFERENCE_V370.md)."""
    fixture = Path(__file__).parent / "fixtures" / "mt5" / "Gold_Grid_V370_MT5_Baseline_2026.html"
    b = behaviour_module.behaviour(behaviour_module.read_report(fixture))
    assert b["frequency"]["entries"] == b["frequency"]["exits"] == 314
    assert b["lots"]["max_open"] == 9.38
    assert (b["extremes"]["worst_day"], b["extremes"]["worst_day_net"]) == ("2026-07-30", -51990.13)
    assert b["closes"]["stop_out"] + b["closes"]["end_of_test"] == 10  # the ten closes of the collapse
    assert sum(b["closes"].values()) == 314


def test_behaviour_reads_clusters_lots_and_closes_on_a_small_list(behaviour_module):
    from datetime import UTC, datetime

    from ai_trader_optimizer.ea_audit.report import Deal

    def deal(seq, hour, minute, kind, direction, volume, profit=0.0, comment=""):
        return Deal(datetime(2024, 3, 4, hour, minute, tzinfo=UTC), seq, str(seq), "XAUUSD", kind, direction, volume, 2000.0, 0.0, 0.0, profit, None, comment)

    deals = [deal(1, 8, 0, "buy", "in", 0.1), deal(2, 8, 30, "buy", "in", 0.2),  # two entries in one cluster
             deal(3, 9, 0, "sell", "out", 0.1, -50.0, "sl 1990.00"), deal(4, 9, 0, "sell", "out", 0.2, 80.0),
             deal(5, 10, 0, "sell", "in", 0.1), deal(6, 12, 0, "buy", "out", 0.1, 20.0, "tp 1980.00")]
    b = behaviour_module.behaviour(deals)
    assert b["clustering"]["clusters"] == 2 and b["clustering"]["entries_per_cluster_max"] == 2
    assert b["clustering"]["share_entries_within_60_min_same_side"] == 1.0  # the only same-side gap: 30 minutes
    assert b["lots"]["max_open"] == 0.3 and b["lots"]["max_entry_over_min_entry"] == 2.0
    assert b["closes"] == {"stop_out": 0, "stop_loss": 1, "take_profit": 1, "end_of_test": 0, "robot_without_reason": 1}
    assert b["extremes"]["worst_trade"] == -50.0 and b["extremes"]["worst_cluster_net"] == 20.0 and b["extremes"]["losing_days"] == 0
    assert behaviour_module.UNKNOWN  # an algorithm that is not observed is declared unknown, never guessed


PS = """\
17155 Ss   /bin/zsh -c source snap.sh && caffeinate -i python3 mt5/run_grid.py > mt5/results/grid.log
17156 {state}    /opt/homebrew/Frameworks/Python.framework/Versions/3.15/Resources/Python.app/Contents/MacOS/Python mt5/run_grid.py
17157 S    caffeinate -i python3 mt5/run_grid.py
"""


def test_the_grid_state_reads_the_interpreter_and_not_the_lines_that_mention_it(run_gold):
    gp = sys.modules["grid_pause"]
    assert gp.grid_state(PS.format(state="S")) == "running" and gp.grid_processes(PS.format(state="S")) == [(17156, "S")]
    assert gp.grid_state(PS.format(state="T")) == "paused"
    assert gp.grid_state(PS.format(state="R+")) == "running"
    assert gp.grid_state("100 S /bin/zsh -c 'grep run_grid.py notes.txt'\n200 S python3 other.py\n") == "absent"
    assert gp.grid_state("200 S python3 -c 'print(\"run_grid.py\")'\n") == "absent"
    assert gp.grid_state("17157 S caffeinate -i python3 mt5/run_grid.py\n") == "running"  # unsure: the tester stays busy


def test_the_pause_only_freezes_right_after_a_record_and_resuming_loses_nothing(run_gold, tmp_path):
    """Rehearsal on a stand-in process that appends one record per 0.2 s, as the grid appends one per trial."""
    gp = sys.modules["grid_pause"]
    results = tmp_path / "grid.jsonl"
    code = ("import json, time, sys\n"
            "for n in range(1, 41):\n"
            "    with open(sys.argv[1], 'a') as f:\n"
            "        f.write(json.dumps({'key': n}) + '\\n')\n"
            "    time.sleep(0.2)\n")
    proc = subprocess.Popen([sys.executable, "-c", code, str(results)])
    try:
        rec = gp.stop_after_next_record(proc.pid, results, 10)
        assert rec is not None and gp.process_state(proc.pid).startswith("T")
        frozen = gp.count_records(results)
        assert rec["key"] == frozen
        before = gp.sha(results)
        subprocess.run(["sleep", "1"], check=True)
        assert gp.sha(results) == before  # nothing written while frozen
        import signal
        proc.send_signal(signal.SIGCONT)
        assert proc.wait(timeout=30) == 0
    finally:
        proc.kill()
    keys = [int(x.split(":")[1].rstrip("}")) for x in results.read_text().splitlines()]
    assert keys == list(range(1, 41))  # every record, once, in order

    idle = subprocess.Popen(["sleep", "30"])
    try:
        assert gp.stop_after_next_record(idle.pid, results, 0.1) is None  # no record: no freeze
        assert not gp.process_state(idle.pid).startswith("T")
    finally:
        idle.kill()


def test_the_pause_tool_never_kills_and_runs_nothing_itself():
    src = (MT5 / "grid_pause.py").read_text()
    assert "SIGKILL" not in src and "SIGTERM" not in src and "pkill" not in src and "terminate(" not in src
    assert "wine(" not in src and "terminal64" not in src


def _trade(**kw):
    return {"open": "2024-03-04T10:00:00", "side": "buy", "lots": 0.04, "open_price": 2010.0, "sl": 1998.0, "tp": 2028.0,
            "open_comment": "ATO-GOLD 0.1.0", "close": "2024-03-04T12:00:00", "close_price": 2028.0, "close_comment": "tp 2028.00",
            "profit": 72.0, "swap": 0.0, "commission": 0.0, "balance_before": 10000.0, **kw}


def _report_failures(run_gold, trades, entered=None, peak=1):
    # 10 000 x 0.5 % = 50 at risk; 12 $ of stop x 100 oz = 1 200 per lot -> 0.0416 -> 0.04 lot
    rows = _journal(*(entered if entered is not None else [_entered("2024.03.04 10:00:00", sl="1998", tp="2028", risk_usd="48"), _row("CLOSED")]))
    rows[0]["detail"] = START.replace("risk_pct=0.2500", "risk_pct=0.5000")
    proof = {"trades": trades, "profit_matches_contract": True, "max_open_positions": peak}
    return [n for n, ok, _ in run_gold.check_report(rows, proof, run_gold.Scenario("test")) if not ok]


PEAK_CHECK = "rapport MT5 : positions simultanées dans la limite, d'après l'ordre des transactions"


def test_gold_report_measures_simultaneous_positions_from_the_deals(run_gold):
    assert PEAK_CHECK in _report_failures(run_gold, [_trade()], peak=2)
    assert PEAK_CHECK in _report_failures(run_gold, [_trade()], peak=None)  # not measured: never a pass
    sys.path.insert(0, str(MT5))
    try:
        from summarize_gold import peak_open
    finally:
        sys.path.remove(str(MT5))

    class D:
        def __init__(self, direction):
            self.direction = direction

    assert peak_open([D("in"), D("out"), D("in"), D("out")]) == 1  # close then entry in the same second
    assert peak_open([D("in"), D("in"), D("out"), D("out")]) == 2


def test_gold_journal_counts_a_close_requested_on_the_tick_of_an_entry_only_if_it_went_through(run_gold):
    sc = run_gold.Scenario("test")
    tick = "2024.03.04 12:00:00"
    same_tick = _journal(_entered("2024.03.04 09:00:00"), _row("EXIT_REQUEST", tick), _entered(tick), _row("CLOSED", tick), _row("CLOSED", "2024.03.04 13:00:00"))
    assert _failures(same_tick, sc) == []
    refused = _journal(_entered("2024.03.04 09:00:00"), _row("EXIT_REQUEST", tick), _row("EXEC_ERROR", tick, reason="CLOSE_FAILED"), _entered(tick),
                       _row("CLOSED", "2024.03.04 13:00:00"), _row("CLOSED", "2024.03.04 14:00:00"))
    assert _failures(refused, sc) == ["positions simultanées dans la limite"]
    other_tick = _journal(_entered("2024.03.04 09:00:00"), _row("EXIT_REQUEST", "2024.03.04 11:00:00"), _entered(tick), _row("CLOSED", tick), _row("CLOSED", "2024.03.04 13:00:00"))
    assert _failures(other_tick, sc) == ["positions simultanées dans la limite"]


def test_gold_report_proof_accepts_a_consistent_trade_and_rejects_each_defect(run_gold):
    assert _report_failures(run_gold, [_trade()]) == []
    assert _report_failures(run_gold, [], entered=[]) == ["rapport MT5 : au moins une transaction complète, ouverte puis clôturée"]
    assert "rapport MT5 : stop et objectif posés sur chaque ordre d'entrée" in _report_failures(run_gold, [_trade(sl=None)])
    assert "rapport MT5 : stop et objectif du bon côté du prix" in _report_failures(run_gold, [_trade(sl=2020.0)])
    assert "rapport MT5 : chaque entrée porte le commentaire du robot" in _report_failures(run_gold, [_trade(open_comment="autre")])
    assert "journal et rapport MT5 identiques : heure, lots, stop, objectif de chaque entrée" in _report_failures(run_gold, [_trade(lots=0.03)])
    assert "lots recalculés depuis le rapport : jamais au-delà du risque prévu" in _report_failures(run_gold, [_trade(lots=0.05)])
    assert "lots recalculés depuis le rapport : plus grand lot permis, arrondi vers le bas" in _report_failures(run_gold, [_trade(lots=0.02)])


def test_gold_emergency_time_falls_inside_an_open_position(run_gold):
    rows = _journal(_entered("2024.03.04 10:00:00"), _row("CLOSED", "2024.03.04 10:30:00"),
                    _entered("2024.03.05 10:00:00"), _row("CLOSED", "2024.03.05 14:00:00"))
    assert run_gold.emergency_time(rows) == "2024.03.05 11:00"
    with pytest.raises(SystemExit):
        run_gold.emergency_time(_journal(_entered("2024.03.04 10:00:00"), _row("CLOSED", "2024.03.04 10:30:00")))


def test_external_robots_are_a_closed_list_and_run_without_live_trading():
    """Owner's request of 2026-11-08: only the pilot trader's three robots, only in the Strategy Tester."""
    src = (MT5 / "run_external_ea.py").read_text()
    names = set(re.findall(r'"\w+": "([^"]+ EA)"', src))
    assert names == {"Gold Grid Strategy V3.70 EA", "Gold Grid Strategy X V4.1 EA", "Gold EA"}
    assert "AllowLiveTrading=0" in src and "AllowDllImport=0" in src and "ShutdownTerminal=1" in src and "Visual=0" in src
    assert "choices=sorted(ROBOTS)" in src
    assert not re.search(r"(?i)\b(login|password)\s*=", src)


@pytest.fixture
def select_module():
    sys.path.insert(0, str(MT5))
    try:
        yield __import__("select_grid")
    finally:
        sys.path.remove(str(MT5))


def _trial(net=1000.0, dd=10.0, pf=2.0, trades=100):
    return {"net": net, "equity_dd_pct": dd, "pf": pf, "trades": trades, "max_lots": 1.0}


@pytest.mark.parametrize(("summary", "stops", "reason"), [
    (None, None, "essai_sans_rapport"),
    (_trial(), 1, "stop_out"),
    (_trial(), None, "stop_out"),  # stop-outs not read: never a pass
    (_trial(dd=30.01), 0, "drawdown_equite"),
    (_trial(dd=None), 0, "drawdown_equite"),
    (_trial(net=0.0), 0, "net"),
    (_trial(pf=1.09), 0, "profit_factor"),
    (_trial(pf=None), 0, "profit_factor"),
    (_trial(trades=49), 0, "trades"),
])
def test_selection_applies_each_criterion_of_the_plan(select_module, summary, stops, reason):
    assert reason in select_module.failures(summary, stops)


def test_selection_keeps_the_limits_of_the_plan(select_module):
    assert select_module.failures(_trial(net=0.01, dd=30.0, pf=1.10, trades=50), 0) == []
    plan = (MT5 / "OPTIMIZATION_PLAN.md").read_text(encoding="utf-8")
    assert "≤ 30 %" in plan and "≥ 1,10" in plan and "au moins 50 trades" in plan


def test_selection_ranks_on_the_worst_period_and_needs_every_period(select_module):
    steady = {"2023": (_trial(net=1000.0, dd=10.0), 0), "2024": (_trial(net=1000.0, dd=10.0), 0)}  # 1.0 and 1.0
    lucky = {"2023": (_trial(net=9000.0, dd=10.0), 0), "2024": (_trial(net=500.0, dd=10.0), 0)}  # the largest profit, 0.5 on its worst year
    failing = {"2023": (_trial(net=9000.0, dd=5.0), 0), "2024": (_trial(net=-1.0), 0)}
    out = select_module.select({"steady": steady, "lucky": lucky, "failing": failing})
    assert out["selected"] == "steady" and out["eligible"] == 2
    assert out["rejected_by"] == {"net": 1}


def test_selection_says_when_nothing_fits_and_never_settles_a_real_tie(select_module):
    out = select_module.select({"a": {"2024": (_trial(net=-5.0), 0)}})
    assert out["selected"] is None and out["eligible"] == 0
    same = {"2024": (_trial(), 0)}
    assert select_module.select({"m1": same, "m0": same})["selected"] == "m0"  # identical figures: the first setting, both listed
    assert select_module.select({"m1": same, "m0": same})["same_behaviour"] == ["m0", "m1"]
    other = {"2024": (_trial(net=2000.0, dd=20.0), 0)}  # same score, different figures: not a choice to make by hand
    out = select_module.select({"m0": same, "m1": other})
    assert out["selected"] is None and out["unresolved_tie"] == ["m1"]


def test_gold_check_rejects_close_requests_flooding_a_closed_market(run_gold):
    """v0.1.0 sent up to 3 345 refused closes in 59 minutes, one per tick. A close refused because the market is closed waits."""
    sc = run_gold.Scenario("test")
    check = "marché fermé : au plus une tentative de clôture par minute"

    def refused(at, retcode="10018"):
        return _row("EXEC_ERROR", at, reason="CLOSE_FAILED", detail=f"retcode={retcode}")

    flood = _journal(_entered(), refused("2024.03.04 23:00:00"), refused("2024.03.04 23:00:01"), _row("CLOSED", "2024.03.05 01:00:00"))
    assert _failures(flood, sc) == [check]
    paced = _journal(_entered(), refused("2024.03.04 23:00:00"), refused("2024.03.04 23:01:00"), _row("CLOSED", "2024.03.05 01:00:00"))
    assert _failures(paced, sc) == []
    other_code = _journal(_entered(), refused("2024.03.04 12:00:00", "10004"), refused("2024.03.04 12:00:01", "10004"), _row("CLOSED", "2024.03.04 12:00:02"))
    assert _failures(other_code, sc) == []


def test_expert_waits_after_a_refused_close_and_keeps_retrying_until_flat():
    src = (MT5 / "experts" / "ATO_Gold_EA.mq5").read_text(encoding="utf-8")
    close = src[src.index("bool ClosePosition"):src.index("void CloseAll")]
    assert close.index("MQL_TESTER") < close.index("g_closeRetryAt") < close.index("PositionClose")
    assert "TRADE_RETCODE_MARKET_CLOSED ? InpCloseRetrySeconds : 1" in close
    assert "Halt" not in close  # a refused close never ends the retries: the robot stays in charge of closing


@pytest.fixture
def commercial_module():
    sys.path.insert(0, str(MT5))
    try:
        yield __import__("analyse_commercial")
    finally:
        sys.path.remove(str(MT5))


def _deal(seq, minute, kind, direction, volume, price, profit=0.0):
    from datetime import UTC, datetime

    from ai_trader_optimizer.ea_audit.report import Deal

    return Deal(datetime(2024, 3, 4, 10, minute, tzinfo=UTC), seq, str(seq), "XAUUSD", kind, direction, volume, price, 0.0, 0.0, profit, None, "")


def test_commercial_analysis_describes_a_basket_added_against_the_price(commercial_module):
    deals = [_deal(1, 0, "buy", "in", 0.1, 2000.0), _deal(2, 10, "buy", "in", 0.2, 1998.0), _deal(3, 20, "sell", "out", 0.3, 1999.5, 10.0)]
    only = commercial_module.baskets(deals)
    assert len(only) == 1
    b = commercial_module.describe(only[0])
    assert (b["side"], b["depth"], b["adverse"], b["net"], b["same_instant_exit"]) == ("buy", 2, 2.0, 10.0, True)
    assert b["steps"] == [2.0] and b["ratios"] == [2.0]
    assert b["captured_from_average"] == pytest.approx(0.83, abs=0.01)  # average entry 1998.67


def test_commercial_analysis_keeps_two_hedged_sides_apart(commercial_module):
    deals = [_deal(1, 0, "buy", "in", 0.1, 2000.0), _deal(2, 1, "sell", "in", 0.1, 2000.0), _deal(3, 2, "sell", "out", 0.1, 2001.0, 10.0), _deal(4, 3, "buy", "out", 0.1, 2001.0, -10.0)]
    found = {commercial_module.describe(b)["side"]: commercial_module.describe(b)["net"] for b in commercial_module.baskets(deals)}
    assert found == {"buy": 10.0, "sell": -10.0}


def test_entry_context_refuses_reserved_years():
    sys.path.insert(0, str(MT5))
    try:
        import entry_context
    finally:
        sys.path.remove(str(MT5))
    with pytest.raises(SystemExit):
        entry_context.bars_path("2025")
    with pytest.raises(SystemExit):
        entry_context.bars_path("2026")


def test_entry_context_values_use_only_closed_bars():
    """Changing a bar must leave everything known before it untouched."""
    sys.path.insert(0, str(MT5))
    try:
        import entry_context
    finally:
        sys.path.remove(str(MT5))
    import numpy as np
    import pandas as pd

    idx = pd.date_range("2024-03-04", periods=3000, freq="1min")
    close = pd.Series(2000.0 + np.cumsum(np.sin(np.arange(3000) / 7.0)), index=idx)
    bars = pd.DataFrame({"open": close, "high": close + 0.5, "low": close - 0.5, "close": close, "spread": 10.0}, index=idx)
    changed = bars.copy()
    changed.iloc[2000:, :4] += 50.0
    a, b = entry_context.context(bars), entry_context.context(changed)
    pd.testing.assert_frame_equal(a.iloc[:2001], b.iloc[:2001])  # minute 2000 is decided on its open, before that bar exists
    assert not a.iloc[2001:].equals(b.iloc[2001:])


def test_validation_runs_once_and_the_final_needs_a_successful_validation():
    sys.path.insert(0, str(MT5))
    import run_validation as v
    assert v.parse_config("InpAutoLotsValue=4_InpDDMode=0") == {"InpAutoLotsValue": "4", "InpDDMode": "0"}
    assert v.STAGES["validation"]["from"].startswith("2025") and v.STAGES["final"]["to"] == "2026.10.31" and v.STAGES["final"]["model"] == 4
    good = {"equity_dd_pct": 30.0, "net": 1.0}
    assert v.succeeded(good, 0)
    assert not v.succeeded(good, 1) and not v.succeeded(good, None) and not v.succeeded(None, 0)
    assert not v.succeeded({"equity_dd_pct": 30.01, "net": 1.0}, 0) and not v.succeeded({"equity_dd_pct": 5.0, "net": 0.0}, 0) and not v.succeeded({"equity_dd_pct": None, "net": 1.0}, 0)
    seen = {"robot": "x41", "stage": "validation", "summary": {"net": 1}, "success": True}
    assert v.refusal([], "x41", "validation") is None
    assert v.refusal([seen], "x41", "validation")                   # never twice
    assert v.refusal([seen], "v370", "validation") is None          # the other robot is independent
    assert v.refusal([], "x41", "final")                            # final closed without validation
    assert v.refusal([seen], "x41", "final") is None
    assert v.refusal([{**seen, "success": False}], "x41", "final")  # final closed after a failed validation
    no_report = {"robot": "x41", "stage": "validation", "summary": None, "success": False}
    assert v.refusal([no_report], "x41", "validation") is None      # a run without a report was not seen


def test_regime_study_refuses_the_selection_validation_and_stress_years():
    sys.path.insert(0, str(MT5))
    import regimes_v03 as r
    assert r.EXPLORATION == ("2020", "2021", "2022", "2023", "2024")
    for year in ("2015", "2016", "2017", "2018", "2019", "2025", "2026"):
        with pytest.raises(SystemExit):
            r.load_exploration(year)


def test_regime_features_never_use_the_future():
    sys.path.insert(0, str(MT5))
    import numpy as np
    import pandas as pd
    import regimes_v03 as r
    idx = pd.bdate_range("2020-01-01", periods=400)
    rng = np.random.default_rng(1)
    close = 1500 + rng.normal(0, 5, len(idx)).cumsum()
    d = pd.DataFrame({"open": close, "high": close + 3, "low": close - 3, "close": close}, index=idx)
    full = r.features(d)
    cut = r.features(d.iloc[:300])
    for col in ("er20", "atr_pct", "vol_rank", "vol_ratio", "dir20"):
        assert np.allclose(full[col].iloc[:300].to_numpy(), cut[col].to_numpy(), equal_nan=True), col
    row = {"er20": 0.5, "vol_rank": 0.5, "dir20": 1.0}
    assert r.regime(pd.Series(row)) == "tendance_hausse"
    assert r.regime(pd.Series({**row, "dir20": -1.0})) == "tendance_baisse"
    assert r.regime(pd.Series({**row, "vol_rank": 0.8})) == "forte_volatilite"
    assert r.regime(pd.Series({**row, "er20": 0.1})) == "range"
    assert r.regime(pd.Series({**row, "er20": 0.2})) == "intermediaire"
    assert r.regime(pd.Series({**row, "er20": float("nan")})) is None


def test_regime_rank_ignores_warm_up_gaps():
    sys.path.insert(0, str(MT5))
    import numpy as np
    import regimes_v03 as r
    assert r.trailing_rank(np.array([np.nan, np.nan, 1.0, 2.0, 3.0, 4.0])) == 1.0
    assert r.trailing_rank(np.array([np.nan, 1.0, 2.0, 3.0, 2.0])) == 0.75


def test_pilot_keeps_the_tester_lock_the_limits_and_has_no_demo_path():
    src = (MT5 / "experts" / "ATO_Gold_Pilot.mq5").read_text(encoding="utf-8")
    assert src.count("if(!MQLInfoInteger(MQL_TESTER))") == GOLD.count("if(!MQLInfoInteger(MQL_TESTER))")
    assert "ACCOUNT_TRADE_MODE" not in src and "InpHumanApproval" not in src
    assert "Rentabilite NON demontree" in src  # the panel and the status file always tell it
    for line in ("input double InpSlAtr                  = 2.0;", "input double InpTpAtr                  = 3.0;", "input double InpRiskPct                = 0.5;", "input int    InpMaxPositions           = 1;",
                 "input int    InpMaxTradesPerDay        = 2;", "input double InpMaxDailyLossPct        = 1.0;", "input double InpMaxDrawdownPct         = 10.0;", "input int    InpMaxConsecLosses        = 4;"):
        assert line in src, line
    assert "input double InpMaxTotalLots           = 0.10;" in src
    assert "FILE_READ | FILE_WRITE" in src and "RETRY_CONDITIONS_LOST" in src and "ORDER_INTENT" in src and "EventSetTimer" in src
    core = (MT5 / "experts" / "AtoPilotCore.mqh").read_text(encoding="utf-8")
    assert ORDER_CALLS.search(core) is None and "File" not in core


def test_pilot_tells_a_lost_link_and_never_decides_on_the_bar_it_started_in():
    src = (MT5 / "experts" / "ATO_Gold_Pilot.mq5").read_text(encoding="utf-8")
    assert "datetime now = TimeTradeServer();" in src  # TimeCurrent() stands still without ticks: the status would freeze
    assert "AtoLinkEvent(g_connected, connected)" in src and '\\"connected\\":%s' in src and "Liaison : %s" in src
    assert "bool firstBarSeen = g_lastBar == 0;" in src and "if(firstBarSeen)" in src
    assert "AtoCloseRetrySeconds(refused, InpCloseRetrySeconds)" in src
    assert "position=%I64d" in src  # the journal can be matched to the account history, ticket by ticket
    assert "InTradeSession(now) && InTradeSession(g_lastTick)" in src  # the nightly quote pause is no incident
    assert src.count("detected=") == 3  # HALT, link and quote alerts: the journal's own time stands still without ticks
    deinit = src[src.index("void OnDeinit"):]
    assert deinit.index("if(g_ready)") < deinit.index("SaveState()") < deinit.index("LogEvent(")  # a refused start must not replace the saved state
    assert src.index("g_ready = true;") > src.index('LogEvent("START"')
    runner = (MT5 / "run_pilot.py").read_text(encoding="utf-8")
    assert "un démarrage refusé ne touche pas à l'état sauvé" in runner and "jamais remplacé par un état vierge" in runner


def test_secret_scan_finds_values_and_never_prints_them(tmp_path, capsys):
    sys.path.insert(0, str(MT5))
    import secret_scan as s
    text = "# comment\nVITE_PUBLIC_BUILDER_KEY=public123\nLogin: 1234567\nPassword : Abc-Def!9\nServer: MetaQuotes-Demo\nInvestor= Xyz12345\nshort: ab\n"
    values = s.candidates(text)
    assert sorted(k for k, _ in values) == ["investor", "login", "password"]
    assert "public123" not in [v for _, v in values] and "MetaQuotes-Demo" not in [v for _, v in values]
    pats = s.patterns(values)
    (tmp_path / "a.txt").write_text("x Abc-Def!9 y\n", encoding="utf-8")
    (tmp_path / "ok.csv").write_text("91234567,12345678\n", encoding="utf-8")  # a number inside a longer one is no leak
    (tmp_path / "b.htm").write_bytes("login 1234567".encode("utf-16-le"))
    (tmp_path / "ReportTester-1234567.txt").write_text("rien\n", encoding="utf-8")
    import zipfile
    with zipfile.ZipFile(tmp_path / "c.xlsx", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("sheet.xml", "<v>Xyz12345</v>")
    found, _, _ = s.scan_tree([tmp_path], pats)
    by_name = {Path(r["path"]).name: r for r in found}
    assert set(by_name) == {"a.txt", "b.htm", "ReportTester-1234567.txt", "c.xlsx"}
    assert by_name["a.txt"]["hits"] == {"password": 1} and by_name["c.xlsx"]["hits"] == {"investor": 1}
    assert by_name["ReportTester-1234567.txt"]["in_name"] is True
    s.report_tree(found, [], 4)
    printed = capsys.readouterr().out
    assert "Abc-Def!9" not in printed and "Xyz12345" not in printed
    assert "1234567" not in printed  # a file name holding the value is masked too


def test_preflight_reads_the_real_limits_and_can_never_authorise():
    sys.path.insert(0, str(MT5))
    import preflight_demo as f
    src = (MT5 / "experts" / "ATO_Gold_Pilot.mq5").read_text(encoding="utf-8")
    inputs = f.defaults(src)
    assert inputs["InpMaxTotalLots"] == "0.10" and inputs["InpMaxDrawdownPct"] == "10.0" and inputs["InpMagic"] == "20261110"
    assert f.version_of(src) == "0.3.1"
    rows = {r["solde"]: r for r in f.loss_table((10_000, 100_000), 37.3, 0.5, 0.10, 1.0, 10.0)}
    assert rows[10_000]["lots"] == 0.01 and rows[10_000]["perte_au_stop"] == 37.3 and rows[10_000]["limite_jour"] == 100.0
    assert rows[100_000]["lots"] == 0.10 and rows[100_000]["perte_au_stop"] == 373.0 and rows[100_000]["arret_drawdown"] == 10_000.0  # capped at the lot ceiling
    refused = f.loss_table((10_000,), 50.5, 0.5, 0.10, 1.0, 10.0)[0]
    assert refused["trade_refuse_taille"] and refused["perte_au_stop"] is None  # below the minimum lot the robot refuses, it never rounds up
    tool = (MT5 / "preflight_demo.py").read_text(encoding="utf-8")
    assert '"ordres_autorises": False' in tool and "AUTORISE" not in tool.replace("AUTORISATION", "")
    assert not re.search(r"\b(launch|run_test|wine|compile_experts)\(", tool) and "patch" in tool  # it starts nothing; the patch only touches a temporary copy
    assert "config" not in tool and ".dat" not in tool
    humans = f.human_points({"lignes_sensibles_dans_env": [], "refs_distantes_exposees": []})
    assert any("shasum" in h for h in humans) and any("2026-11-20" in h for h in humans)  # still open when every machine check is green


def test_pilot_runner_compares_trades_and_checks_a_restart():
    sys.path.insert(0, str(MT5))
    import run_pilot as p
    t = {"open": "a", "side": "buy", "lots": 0.1, "open_price": 1.0, "close": "b", "close_price": 2.0, "profit": 10.0, "close_comment": "tp"}
    assert p.same_trades([t], [dict(t)]) == []
    assert p.same_trades([t], [{**t, "profit": 9.0}]) and p.same_trades([t], []) and p.same_trades([t], [{**t, "close": "c"}])
    forced = {**t, "close_comment": "end of test"}
    assert p.same_trades([forced], [{**forced, "close": "c"}]) == []   # the tester closes it, not the robot
    assert p.same_trades([forced], [{**forced, "close": "c", "close_price": 3.0}])  # but the price still counts
    first = [{"event": "START", "detail": ""}, {"event": "ENTERED", "detail": ""}]
    good = [*first, {"event": "START", "detail": ""}, {"event": "RESUME", "detail": "peak=100.00;x=1"}]
    assert all(c[1] for c in p.restart_checks(first, good, "v=1;peak=100.00;"))
    assert not p.restart_checks(first, [first[1], *good[1:]], "peak=100.00")[0][1]   # an erased journal fails
    assert not all(c[1] for c in p.restart_checks(first, [*first, {"event": "START", "detail": ""}, {"event": "RESUME", "detail": "peak=90.00"}], "peak=100.00"))  # a forgotten peak fails
    for period in p.REHEARSALS:
        assert period in ("2025", "2026")


def test_session_report_always_shows_the_status_and_escapes_the_journal(tmp_path, monkeypatch):
    sys.path.insert(0, str(MT5))
    import session_report as r
    monkeypatch.setattr(r, "OUT", tmp_path)
    (tmp_path / "s_journal.csv").write_text("time_server,event,direction,reason,lots,price,sl,tp,spread_pts,risk_usd,equity,balance,atr,trend,detail\n"
                                            "2024.01.02 10:00:00,EXEC_ERROR,,<script>,0,0,0,0,0,0,0,0,0,0,x\n2024.01.02 11:00:00,REJECTED,,A;B;,0,0,0,0,0,0,0,0,0,0,\n", encoding="latin-1")
    page = r.build("s")
    assert "NON démontrée" in page and "<script>" not in page and "&lt;script&gt;" in page
    assert "Courbe indisponible" in page and "Aucune position ouverte" in page
    (tmp_path / "s_equity.csv").write_text("time_server,balance,equity,margin,open_positions,open_lots,day_pnl,drawdown_pct,run_state\n2024.01.02 10:00:00,1,100,0,0,0,0,0.5,ACTIF\n2024.01.03 10:00:00,1,90,0,0,0,0,10.0,ARRET\n", encoding="latin-1")
    page = r.build("s")
    assert "<polyline" in page and "NON démontrée" in page
    cards = dict(r.summary_cards(None, r.rows_of(tmp_path / "s_equity.csv"), None))
    assert cards["Résultat"] == "-10,00" and cards["Drawdown max."] == "10,0 %"


def test_the_tester_runner_is_headless_unless_a_run_asks_otherwise():
    src = (MT5 / "run_tester.py").read_text(encoding="utf-8")
    assert "AllowLiveTrading=0" in src and "AllowDllImport=0" in src and "getattr(a, 'visual', 0)" in src


def test_the_authorised_demo_expert_is_exactly_the_frozen_source_plus_the_patch(tmp_path):
    """Owner's written authorisation of 2026-11-09: Pilot 0.3.1, commit 4dfba2b, patch c0425dbdb3000f4d, new MetaQuotes-Demo account, 2026-11-16 → 2026-11-20.
    Any other change to the demo expert, the tester source or the patch breaks this test: a new version needs a new authorisation."""
    import hashlib
    patch_path = MT5 / "demo" / "ATO_Gold_Pilot_demo.patch"
    demo = MT5 / "experts" / "ATO_Gold_Pilot_Demo.mq5"
    assert hashlib.sha256(patch_path.read_bytes()).hexdigest()[:16] == "c0425dbdb3000f4d"
    assert hashlib.sha256(demo.read_bytes()).hexdigest()[:16] == "9b3def4d4e32eebd"
    (tmp_path / "ATO_Gold_Pilot.mq5").write_bytes((MT5 / "experts" / "ATO_Gold_Pilot.mq5").read_bytes())
    subprocess.run(["patch", "-s", "ATO_Gold_Pilot.mq5", str(patch_path)], cwd=tmp_path, check=True)
    assert (tmp_path / "ATO_Gold_Pilot.mq5").read_bytes() == demo.read_bytes()
    src = demo.read_text(encoding="utf-8")
    assert 'AccountInfoInteger(ACCOUNT_TRADE_MODE) == ACCOUNT_TRADE_MODE_DEMO && AccountInfoString(ACCOUNT_SERVER) == "MetaQuotes-Demo"' in src
    assert '#define ATO_VERSION "0.3.1"' in src and "InpMaxTotalLots           = 0.10;" in src and "Rentabilite NON demontree" in src
    for forbidden in ("ACCOUNT_LOGIN", "ACCOUNT_TRADE_MODE_REAL", "WebRequest", "#import", "SendMail"):
        assert forbidden not in src, forbidden
    agents = (MT5.parent / "AGENTS.md").read_text(encoding="utf-8")
    assert "2026-11-16" in agents and "2026-11-20" in agents and "ATO_Gold_Pilot_Demo" in agents


def test_the_pilot_demo_variant_is_an_unapplied_patch_that_applies_and_refuses_real_accounts(tmp_path):
    """Owner's decision of 2026-11-08: prepare the demo version, no order on a demo account before explicit authorisation."""
    src = (MT5 / "experts" / "ATO_Gold_Pilot.mq5").read_text(encoding="utf-8")
    assert "InpHumanApproval" not in src and "ACCOUNT_TRADE_MODE" not in src
    patch_path = MT5 / "demo" / "ATO_Gold_Pilot_demo.patch"
    added = "\n".join(ln[1:] for ln in patch_path.read_text(encoding="utf-8").splitlines() if ln.startswith("+") and not ln.startswith("+++"))
    assert 'AccountInfoInteger(ACCOUNT_TRADE_MODE) == ACCOUNT_TRADE_MODE_DEMO && AccountInfoString(ACCOUNT_SERVER) == "MetaQuotes-Demo"' in added
    for guard in ("InpHumanApproval", "HUMAN_APPROVAL_MISSING_OR_EXPIRED", "DIAG_FAULT_FORBIDDEN", "LIMITS_ABOVE_DEMO_CEILING", "RESUME_STATE_REQUIRED", "ALGO_TRADING_OFF", "STRATEGY_NOT_THE_TESTED_ONE", "FILES_NOT_THE_DEFAULT_ONES", "MANAGE_ONLY"):
        assert guard in added, guard
    assert "ACCOUNT_LOGIN" not in added and "ACCOUNT_TRADE_MODE_REAL" not in added and not re.search(r"(?i)\b(login|password)\s*=", added)
    # the tested strategy, exactly: a demo session must run what the tester ran
    for setting in ("InpSignalTF != PERIOD_H1", "InpTrendTF != PERIOD_H4", "InpDonchianBars != 20", "InpEmaPeriod != 50", "InpAtrPeriod != 14", "InpSlAtr != 2.0", "InpTpAtr != 3.0", "InpMaxTotalLots > 0.10", "InpMaxDrawdownPct > 10.0", "InpMaxDailyLossPct > 1.0"):
        assert setting in added, setting
    assert "gate = DemoGateBlock()" in added and "CountPositions() == 0" in added  # an expired approval must not abandon an open position
    removed = [ln[1:] for ln in patch_path.read_text(encoding="utf-8").splitlines() if ln.startswith("-") and not ln.startswith("---")]
    assert not any(word in ln for ln in removed for word in ("AtoBreakout", "AtoTrend", "AtoLots", "InpSlAtr", "slDist", "tpDist", "CopyBuffer"))  # the patch never touches a decision
    (tmp_path / "ATO_Gold_Pilot.mq5").write_text(src, encoding="utf-8")
    out = subprocess.run(["patch", "--dry-run", "-s", "ATO_Gold_Pilot.mq5", str(patch_path)], cwd=tmp_path, capture_output=True, text=True, check=False)
    assert out.returncode == 0, out.stdout + out.stderr
