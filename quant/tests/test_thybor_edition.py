"""ATO_Gold_Thybor_Backtest: derived edition of ATO Gold Pilot 0.3.1 for Thybor's backtests (owner's written
authorisation of 2026-11-26). These tests read the sources: the protected Pilot is unchanged, the edition differs only
where it is allowed to (symbol recognition, file names, order comment), and stays tester-only."""

from __future__ import annotations

import difflib
import hashlib
import re
from pathlib import Path

MT5 = Path(__file__).resolve().parents[2] / "mt5"
PILOT = (MT5 / "experts" / "ATO_Gold_Pilot.mq5").read_text(encoding="utf-8").replace("\r\n", "\n")
EDITION = (MT5 / "thybor" / "ATO_Gold_Thybor_Backtest.mq5").read_text(encoding="utf-8").replace("\r\n", "\n")
SYMBOL = (MT5 / "thybor" / "AtoThyborSymbol.mqh").read_text(encoding="utf-8")
GUARD = re.compile(r"if\s*\(\s*!\s*MQLInfoInteger\s*\(\s*MQL_TESTER\s*\)\s*\)")
PROTECTED_LF_HASH = "e2fcb1cf3884824f"   # Pilot 0.3.1 sources (mq5 + 2 includes): the source of every published 0.3.1 result


def test_the_protected_pilot_sources_are_unchanged():
    h = hashlib.sha256()
    for name in ("ATO_Gold_Pilot.mq5", "AtoGoldCore.mqh", "AtoPilotCore.mqh"):
        h.update((MT5 / "experts" / name).read_bytes().replace(b"\r\n", b"\n"))
    assert h.hexdigest()[:16] == PROTECTED_LF_HASH


def test_the_edition_changes_only_symbol_recognition_file_names_comment_and_header():
    changed = [ln[1:] for ln in difflib.unified_diff(PILOT.splitlines(), EDITION.splitlines(), lineterm="", n=0)
               if ln[:1] in "+-" and not ln.startswith(("+++", "---"))]
    allowed = ("//|", "#property description", '#include "AtoThyborSymbol.mqh"', '#define ATO_VERSION', "input string InpJournal",
               "input string InpStateFile", "input string InpStatusFile", "input string InpEquityFile", 'input group "Édition Thybor',
               "input string InpSymbolName", "string contract = ", "AccountInfoString(ACCOUNT_CURRENCY), AccountInfoInteger(ACCOUNT_MARGIN_MODE)",
               "SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE), SymbolInfoInteger(_Symbol, SYMBOL_TRADE_CALC_MODE)",
               "bool sent = dir > 0 ? g_trade.Buy(", ": g_trade.Sell(")
    unexpected = [c for c in changed if c.strip() and not c.strip().startswith(allowed)]
    assert not unexpected, unexpected
    for rule in ("InpRiskPct", "InpSlAtr", "InpTpAtr", "InpMaxDrawdownPct", "InpMaxDailyLossPct", "AtoLots(", "AtoEntryBlocks(", "AtoBreakout(", "AtoTrend("):
        assert PILOT.count(rule) == EDITION.count(rule), rule   # trading, sizing and risk rules untouched


def test_the_edition_is_tester_only_and_reaches_the_broker_through_the_same_two_guarded_functions():
    assert len(GUARD.findall(EDITION)) == len(GUARD.findall(PILOT)) == 3      # OnInit, OpenPosition, ClosePosition
    oninit = EDITION.split("int OnInit()")[1]
    assert oninit.index("MQL_TESTER") < oninit.index("AtoThyborSymbolBlock(")
    for call in (".Buy(", ".Sell(", ".PositionClose("):
        assert EDITION.count(call) == PILOT.count(call)
    for forbidden in ("OrderSend", "WebRequest", "Socket", "#import", ".dll", "ACCOUNT_LOGIN", "ACCOUNT_PASSWORD", "SendNotification", "SendMail"):
        assert forbidden not in EDITION and forbidden not in SYMBOL, forbidden


def test_the_symbol_check_needs_an_explicit_name_and_gold_against_the_dollar():
    body = SYMBOL.split("string AtoThyborSymbolBlock(")[1]
    for must in ('configuredSymbol == ""', "chartSymbol != configuredSymbol", 'baseCcy != "XAU"', 'profitCcy != "USD"',
                 "contractSize - 100.0", "SYMBOL_CALC_MODE_CFDLEVERAGE", 'accountCcy != "USD"', "!hedging"):
        assert must in body, must
    for forbidden in ("StringFind", "StringSubstr", "CTrade", "AccountInfo", "SymbolInfo", "OrderCalc"):
        assert forbidden not in body, forbidden      # no fuzzy name matching, and a pure function
