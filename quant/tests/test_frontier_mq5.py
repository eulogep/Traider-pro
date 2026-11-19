"""ATO_Frontier_EA (generic robot of the Frontier mission): locks read from the source. Nothing is compiled or launched here.
The behaviour itself is specified and tested in Python (test_frontier_robot.py); these tests keep the MQL5 port inside the same rules."""

from __future__ import annotations

import re
from pathlib import Path

MT5 = Path(__file__).resolve().parents[2] / "mt5"
EA = (MT5 / "experts" / "ATO_Frontier_EA.mq5").read_text(encoding="utf-8")
RISK = (MT5 / "experts" / "AtoFrontierRisk.mqh").read_text(encoding="utf-8")
ENV = (MT5 / "frontier_env.py").read_text(encoding="utf-8")
GUARD = re.compile(r"if\s*\(\s*!\s*MQLInfoInteger\s*\(\s*MQL_TESTER\s*\)\s*\)")


def body(signature: str) -> str:
    return EA.split(signature)[1].split("\n  }")[0]


def test_the_robot_cannot_trade_outside_the_tester_and_only_two_functions_reach_the_broker():
    assert len(GUARD.findall(EA)) == 3                                           # OnInit, OpenPosition, ClosePosition
    assert len(re.findall(r"\.Buy\(|\.Sell\(", EA)) == 2 and len(re.findall(r"\.PositionClose\(", EA)) == 1
    assert "OrderSend" not in EA and "PositionOpen" not in EA and "OrderSendAsync" not in EA
    for signature, call in (("bool OpenPosition(", ".Buy("), ("bool ClosePosition(", ".PositionClose(")):
        b = body(signature)
        assert GUARD.search(b) and GUARD.search(b).start() < b.index(call), signature
    for forbidden in ("WebRequest", "Socket", "#import", ".dll", "ACCOUNT_LOGIN", "SendNotification", "SendMail", "ACCOUNT_PASSWORD"):
        assert forbidden not in EA and forbidden not in RISK, forbidden


def test_a_real_account_is_refused_and_a_saved_state_that_cannot_be_read_stops_the_start():
    setup = body("bool Setup()")
    assert "ACCOUNT_TRADE_MODE_REAL" in setup and setup.index("ACCOUNT_TRADE_MODE_REAL") < setup.index("return(false)")
    assert "etat sauve illisible" in setup and "InpRiskPerTrade > 0.02" in setup      # a risk above 2 % per trade is not a setting


def test_the_signal_is_written_before_the_order_and_an_unknown_outcome_is_never_resent():
    submit = body("void Submit(")
    pending, save, send = submit.index('Remember(id, "pending")'), submit.index("SaveState();   //"), submit.index("OpenPosition(sym")
    assert submit.index("FindId(id) >= 0") < submit.index("FrCheck(") < pending < save < send   # duplicate → risk → state → order
    unknown = submit.split("TRADE_RETCODE_TIMEOUT")[1].split("}")[0]
    assert "return;" in unknown and "OpenPosition" not in unknown and 'Remember(id, "rejected")' not in unknown
    assert "attempt <= 2" in submit and "attempt < 2" in submit                        # one fresh retry on a requote, never more


def test_reconciliation_halts_on_foreign_positions_and_closes_a_position_without_a_stop():
    rec = body("void Reconcile()")
    assert 'Halt("position inconnue sur le compte")' in rec and "POSITION_SL) <= 0.0" in rec and "stop absent chez le courtier" in rec
    assert '"not_executed"' in rec and '"adopted"' in rec
    step = body("void Step(const bool fromTick)")
    assert step.index("InpHaltFile") < step.index("Reconcile();") < step.index("FrMark(") < step.index("Signal(i)")


def test_the_risk_include_is_pure_and_never_rounds_a_volume_up():
    for forbidden in ("CTrade", "OrderCalc", "AccountInfo", "SymbolInfo", "PositionGet", "FileOpen", "Print(", "MathCeil", "MathRound"):
        assert forbidden not in RISK, forbidden
    assert "MathFloor(lots / vstep" in RISK and "return(v < vmin ? 0.0" in RISK
    check = RISK.split("string FrCheck(")[1]
    for reason in ("robot arrete", "cotation perimee", "spread anormal", "aucun renfort", "lot minimal", "budget de perte journalier", "budget de drawdown"):
        assert reason in check, reason


def test_the_isolated_environment_tool_never_launches_a_terminal_nor_touches_the_demo_prefix():
    assert "ato-frontier-mt5" in ENV and '"metaeditor64.exe", "/portable"' in ENV
    launches = [ln for ln in ENV.splitlines() if "subprocess.run(" in ln]
    assert len(launches) == 2 and all("terminal64" not in ln for ln in launches)        # ps and MetaEditor, nothing else
    assert not re.search(r"(?i)\b(login|password)\s*=", ENV)
    writes = [ln for ln in ENV.splitlines() if "DEMO_PREFIX" in ln and re.search(r"write|unlink|copy|mkdir|rmtree", ln)]
    assert writes == []                                                                 # the demo prefix is only compared and listed


def test_the_presentation_package_holds_sources_and_documents_only(tmp_path):
    import importlib.util
    import zipfile

    spec = importlib.util.spec_from_file_location("frontier_package", MT5 / "frontier_package.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    sums = mod.build(tmp_path / "package.zip")
    with zipfile.ZipFile(tmp_path / "package.zip") as z:
        names = sorted(n.split("/", 1)[1] for n in z.namelist())
        readme = z.read(f"ATO_Frontier_{mod.VERSION}/LISEZ-MOI.md").decode("utf-8")
    assert names == sorted([*mod.FILES, "SHA256SUMS"]) and len(sums) == len(mod.FILES)
    assert not [n for n in names if n.endswith((".ex5", ".csv", ".parquet", ".zip", ".dat"))]      # no binary, no market data, no account file
    for must in ("que dans le Strategy Tester", "aucune stratégie gagnante", "refuse de démarrer", "non, aucune", "Un stop n'est pas une garantie"):
        assert must in readme, must


def test_limits_added_on_2026_11_19_are_enforced_by_the_code():
    check = RISK.split("string FrCheck(")[1]
    assert "nombre maximal d'ordres du jour atteint" in check and "maxTotalLots - openLots" in check
    assert "MathMin(wanted, MathMax(room, 0.0))" in check                     # the lot cap only cuts the size
    assert "acct.ordersToday = 0;" in RISK.split("bool FrMark(")[1]          # reset at the start of the server day
    submit = body("void Submit(")
    assert submit.index("TERMINAL_CONNECTED") < submit.index("for(int attempt")   # no connection: nothing is sent nor remembered
    assert "ACCOUNT_TRADE_ALLOWED" in submit and "TERMINAL_TRADE_ALLOWED" in submit
    assert submit.index("g_acct.ordersToday++") < submit.index("OpenPosition(sym")   # counted before the order leaves
    assert "signal trop ancien" in body("void Signal(") and "InpMaxOrdersPerDay < 1" in body("bool Setup()")
    assert 'savedOrders' in body("bool LoadState()")                          # a restart gives no new daily allowance


def test_the_server_day_starts_at_its_first_quote_never_on_the_timer():
    # found on 2026-11-19 by the trade-by-trade comparison: the tester fires no timer while the market is closed
    step = EA.split("void Step(const bool fromTick)")[1]
    assert "void OnTimer() { Step(false); }" in EA and "void OnTick()  { Step(true); }" in EA
    assert step.index("if(!fromTick && (long)now / 86400 != g_acct.day)") < step.index("FrMark(")


def test_the_import_script_creates_a_custom_symbol_and_cannot_trade():
    script = (MT5 / "scripts" / "ATO_Frontier_ImportTicks.mq5").read_text(encoding="utf-8")
    for forbidden in ("CTrade", "OrderSend", "PositionOpen", "Buy(", "Sell(", "#import", "WebRequest", "ACCOUNT_LOGIN", "ACCOUNT_PASSWORD"):
        assert forbidden not in script, forbidden
    assert 'StringFind(name, ".F") < 0' in script and "CustomSymbolCreate(name" in script   # only a custom, suffixed symbol
    assert "if(!custom)" in script                                                          # never deletes a broker symbol
