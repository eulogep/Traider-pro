"""ATO_ORB_Classic (tester-only prototype) and the simulated messages: locks read from the source, nothing is launched."""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
import pytest

from ai_trader_optimizer.orb_lab import signals

MT5 = Path(__file__).resolve().parents[2] / "mt5"
EA = (MT5 / "experts" / "ATO_ORB_Classic.mq5").read_text(encoding="utf-8")
GUARD = re.compile(r"if\(!MQLInfoInteger\(MQL_TESTER\)\)")


def body(signature: str) -> str:
    return EA.split(signature)[1].split("\n  }")[0]


def test_every_order_is_behind_a_second_tester_lock():
    assert GUARD.search(body("int OnInit()")) and "INIT_FAILED" in body("int OnInit()")
    for signature, call in (("void Open(", "g_trade.Buy("), ("void Close()", "g_trade.PositionClose(")):
        assert GUARD.search(body(signature)).start() < body(signature).index(call)
    assert len(re.findall(r"\.Buy\(|\.Sell\(", EA)) == 2 and len(re.findall(r"\.PositionClose\(", EA)) == 1


def test_no_way_out_of_the_tester_and_no_account_identity():
    for forbidden in ("WebRequest", "Socket", "#import", ".dll", "AccountInfoString", "ACCOUNT_LOGIN", "SendNotification", "SendMail", "OrderSend", "ACCOUNT_TRADE_MODE"):
        assert forbidden not in EA, forbidden


def test_stop_always_sent_no_addition_no_rounding_up():
    opening = body("void Open(")
    assert ".Buy(lots, _Symbol, ask, sl, tp" in opening and ".Sell(lots, _Symbol, bid, sl, tp" in opening
    assert "PositionsTotal() > 0" in opening and "MathFloor(equity * InpRiskPct" in opening and "LOT_BELOW_MINIMUM" in opening
    assert not re.search(r"(?i)martingale|multiplier|grid|averag", "\n".join(ln for ln in EA.splitlines() if ln.startswith("input ")))


def test_the_runner_refuses_periods_outside_dev():
    src = (MT5 / "run_orb.py").read_text(encoding="utf-8")
    assert 'if not ("2020" <= a.from_date[:4] and a.to_date[:4] <= "2024")' in src
    assert not re.search(r"(?i)\b(login|password)\s*=", src)


def test_messages_are_labelled_simulations_and_never_miss_the_stop():
    t = pd.Series({"entry_ts": pd.Timestamp("2024-03-12 16:45"), "exit_ts": pd.Timestamp("2024-03-12 18:00"), "side": -1, "entry": 2160.0, "exit": 2165.0, "stop": 5.0, "r": -1.02, "reason": "stop"})
    out = signals.opening_message("XAUUSD", "us", t, 2.0, "Europe/Athens")
    assert out.startswith(signals.HEADER) and "15:45 (Paris)" in out and "Stop : 2165.00" in out and "Objectif : 2150.00" in out and "REJETÉE" in out
    assert "-1.02 R" in signals.closing_message("XAUUSD", t, "Europe/Athens")
    with pytest.raises(ValueError):
        signals.opening_message("XAUUSD", "us", t.where(t.index != "stop", float("nan")), 2.0, "Europe/Athens")
    source = Path(signals.__file__).read_text(encoding="utf-8")
    assert "http" not in source and "urllib" not in source and "socket" not in source
