#!/usr/bin/env python3
"""ORB prototype: Strategy Tester run, then trade-by-trade comparison with the Python ORB Lab on the same period.

    <quant venv>/python mt5/run_orb.py compile
    ATO_FRONTIER_DIR=... <quant venv>/python mt5/run_orb.py test --session us [--paper] [--from 2024.01.02 --to 2024.12.30]

Simulation only, on the DEV period already measured (2020-2024): a sealed year is refused. Same locks as run_tester.py.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "quant" / "src"))
import run_tester as rt  # noqa: E402

EXPERT = "ATO_ORB_Classic"
SESSIONS = ("tokyo", "london", "comex", "us")


def python_trades(session: str, paper: bool, start: str, end: str) -> pd.DataFrame:
    from ai_trader_optimizer.frontier.sim import Costs, simulate_trades
    from ai_trader_optimizer.orb_lab import lab
    ctx, bars = lab.prepare("XAUUSD_M1_mqdemo")
    params = {"session": session, "range_min": 5 if paper else 15, "entry": "touch", "direction": "candle" if paper else "both", "stop": "0.1" if paper else "range",
              "target_r": 0.0 if paper else 2.0, "rvol": 0.0, "trend": 0, "vwap": 0, "vol": 0}
    out = simulate_trades(bars.frame, lab.orb(ctx, **params), Costs.from_spec(bars.spec, "nominal"))
    return out[(out["entry_ts"] >= start) & (out["entry_ts"] < end)].reset_index(drop=True)


def mt5_trades(path: Path) -> pd.DataFrame:
    d = pd.read_csv(path, parse_dates=["time"], date_format="%Y.%m.%d %H:%M:%S")
    a, b = d[d["entry"] == 0].set_index("position"), d[d["entry"] == 1].set_index("position")
    reason = b["reason"].map({4: "stop", 5: "target"}).fillna("time")
    return pd.DataFrame({"entry_ts": a["time"], "exit_ts": b["time"], "side": np.where(a["type"] == 0, 1, -1), "entry": a["price"], "exit": b["price"], "lots": a["lots"],
                         "profit": b["profit"] + b["swap"] + a["commission"] + b["commission"], "reason": reason}).dropna().reset_index(drop=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=("compile", "test", "compare"))
    ap.add_argument("--session", choices=SESSIONS, default="us")
    ap.add_argument("--paper", action="store_true")
    ap.add_argument("--from", dest="from_date", default="2024.01.02")
    ap.add_argument("--to", dest="to_date", default="2024.12.30")
    ap.add_argument("--model", type=int, default=1)
    ap.add_argument("--deposit", type=int, default=100000)
    a = ap.parse_args()
    if a.command == "compile":
        rt.compile_experts((EXPERT,))
        return
    if not ("2020" <= a.from_date[:4] and a.to_date[:4] <= "2024"):
        sys.exit("période hors DEV (2020-2024) : refusée")
    a.symbol, a.leverage, a.timeout = "XAUUSD", 100, 3600
    name = f"orb_{a.session}_{'article' if a.paper else 'reference'}_{a.from_date[:4]}"
    out = HERE / "results" / "orb"
    out.mkdir(parents=True, exist_ok=True)
    if a.command == "test":
        sets = {"InpSession": SESSIONS.index(a.session), "InpRangeMin": 5 if a.paper else 15, "InpCandleOnly": str(a.paper).lower(), "InpStopAtr": 0.1 if a.paper else 0.0,
                "InpTargetR": 0.0 if a.paper else 2.0, "InpRiskPct": 0.5, "InpMaxDailyPct": 2.0, "InpMaxDdPct": 99.0, "InpMaxSpread": 5.0, "InpFile": f"ATO\\{name}"}
        rt.run_test(EXPERT, sets, name, a)
        for suffix in ("_decisions.csv", "_trades.csv"):
            shutil.copy2(rt.COMMON / f"{name}{suffix}", out / f"{name}{suffix}")
    mt = mt5_trades(out / f"{name}_trades.csv")
    py = python_trades(a.session, a.paper, a.from_date.replace(".", "-"), a.to_date.replace(".", "-"))
    mt["day"], py["day"] = mt["entry_ts"].dt.floor("min"), py["entry_ts"].dt.floor("min")
    both = py.merge(mt, on=["day", "side"], how="outer", suffixes=("_py", "_mt"), indicator=True)
    ok = both[both["_merge"] == "both"]
    start = pd.Timestamp(a.from_date.replace(".", "-"))
    result = {"run": name, "model": a.model, "period": [a.from_date, a.to_date], "python_trades": len(py), "mt5_trades": len(mt), "matched_minute_and_side": len(ok),
              "python_only": [str(x) for x in both.loc[both["_merge"] == "left_only", "day"].head(12)], "mt5_only": [str(x) for x in both.loc[both["_merge"] == "right_only", "day"].head(12)],
              "entry_price_diff": {"median_abs": round(float((ok["entry_py"] - ok["entry_mt"]).abs().median()), 3), "max_abs": round(float((ok["entry_py"] - ok["entry_mt"]).abs().max()), 3)},
              "same_exit_reason": round(float((ok["reason_py"] == ok["reason_mt"]).mean()), 4),
              "python_win_rate": round(float((py["r"] > 0).mean()), 4), "mt5_win_rate": round(float((mt["profit"] > 0).mean()), 4),
              "python_sum_r_nominal": round(float(py["r"].sum()), 2), "mt5_sum_r": round(float(((ok["exit_mt"] - ok["entry_mt"]) * ok["side"] / ok["stop"]).sum()), 2),
              "mt5_net_pct_of_deposit": round(float(mt["profit"].sum()) / a.deposit * 100, 2), "first_day": str(start.date())}
    (out / f"{name}_comparaison.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
