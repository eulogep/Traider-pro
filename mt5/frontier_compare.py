#!/usr/bin/env python3
"""Trade-by-trade comparison of a Strategy Tester run of ATO_Frontier_EA with the Python replay of the same quotes.

    quant/.venv/bin/python mt5/frontier_compare.py <scenario>        # e.g. smoke, reference

Reads mt5/results/frontier/<scenario>/frontier_<scenario>.htm (the tester report, parsed by the project's reader),
replays the SAME quote stream with `frontier.mt5_compare.replay` and the same limits, and writes
mt5/results/frontier/<scenario>/comparaison.json + comparaison_trades.csv: timing, price, volume, cost and result
differences, trade by trade. Differences are reported as they are; nothing is adjusted to make them vanish.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "quant" / "src"))
import frontier_tester as ft
from ai_trader_optimizer.external_lab.mt5_report import read_members
from ai_trader_optimizer.frontier.mt5_compare import (
    compare,
    mt5_deals_to_trades,
    replay,
)
from ai_trader_optimizer.frontier.risk import RiskLimits, SymbolSpec


def limits_from(inputs: dict) -> RiskLimits:
    return RiskLimits(risk_per_trade=float(inputs["InpRiskPerTrade"]), max_daily_loss=float(inputs["InpMaxDailyLoss"]),
                      max_drawdown=float(inputs["InpMaxDrawdown"]), max_positions=int(inputs["InpMaxPositions"]),
                      max_gross_exposure=float(inputs["InpMaxGrossExposure"]), max_group_exposure=float(inputs["InpMaxGrossExposure"]),
                      max_margin_use=float(inputs["InpMaxMarginUse"]), max_quote_age=timedelta(seconds=int(inputs["InpMaxQuoteAgeSec"])),
                      max_consecutive_losses=int(inputs["InpMaxConsecLosses"]),
                      max_total_lots=float(inputs.get("InpMaxTotalLots", 1e9)), max_orders_per_day=int(inputs.get("InpMaxOrdersPerDay", 10**9)))


def main(name: str) -> int:
    out = ft.RESULTS / name
    meta = json.loads((out / "run.json").read_text(encoding="utf-8"))
    report = out / f"frontier_{name}.htm"
    reps, _ = read_members(report.name, report.read_bytes())
    deals = [d for r in reps for d in r.deals if d.symbol]
    mt = mt5_deals_to_trades(deals)
    start = datetime.strptime(meta["from"], "%Y.%m.%d")
    end = datetime.strptime(meta["to"], "%Y.%m.%d") - timedelta(days=1)      # the tester's ToDate is exclusive
    _, t, bid, ask = ft.quotes(start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d"))
    inputs = meta["inputs"]
    spec = SymbolSpec(ft.SYMBOL, ft.SPEC["contract_size"], ft.SPEC["volume_min"], ft.SPEC["volume_step"], ft.SPEC["volume_max"],
                      0.0, float(inputs["InpMaxSpreadPoints"]) * ft.SPEC["point"], 0.01)
    import csv
    with open(out / "frontier_journal.csv", encoding="latin-1") as f:
        first = next(r for r in csv.DictReader(f, delimiter=";") if r["event"] in ("start", "resume"))
    started = datetime.strptime(first["time"], "%Y.%m.%d %H:%M:%S")
    start_ms = int((started - datetime(1970, 1, 1)).total_seconds() * 1000)
    py = replay(t, bid, ask, spec, limits_from(inputs), donchian=int(inputs["InpDonchian"]), atr_n=int(inputs["InpAtrPeriod"]),
                stop_atr=float(inputs["InpStopAtr"]), max_spread_points=float(inputs["InpMaxSpreadPoints"]), start_ms=start_ms,
                max_signal_age_s=int(inputs.get("InpMaxSignalAgeSec", 10**9)))
    # the tester closes what is still open at the end of the test, at the last quote
    if py.trades and py.trades[-1].close_time is None:
        last = py.trades[-1]
        last.close_time, last.close_price = datetime(1970, 1, 1) + timedelta(milliseconds=int(t[-1])), float(bid[-1] if last.side > 0 else ask[-1])
        last.pnl, last.reason = round((last.close_price - last.open_price) * last.side * last.lots * spec.contract_size, 2), "fin du test"
    for m in mt:
        m["open_time"], m["close_time"] = m["open_time"].replace(tzinfo=None), m["close_time"].replace(tzinfo=None)
    c = compare(py, mt)
    rows = c["matched"]
    import pandas as pd
    df = pd.DataFrame(rows)
    if len(df):
        df["d_lots"] = (df.lots_mt5 - df.lots_py).round(4)
        df["d_open_price"] = (df.open_mt5 - df.open_py).round(4)
        df["d_close_price"] = (df.close_mt5 - df.close_py).round(4)
        df["d_close_seconds"] = [(a - b).total_seconds() if a is not None and b is not None else None for a, b in zip(df.close_time_mt5, df.close_time_py)]
        df["d_pnl"] = (df.pnl_mt5 - df.pnl_py).round(2)
        df.to_csv(out / "comparaison_trades.csv", index=False)
    summary = {
        "scenario": name, "demarrage_du_robot_dans_le_testeur": str(started), "periode": [meta["from"], meta["to"]], "trades_mt5": len(mt), "trades_python": len(py.trades),
        "apparies_sur_l_heure_d_ouverture": len(rows), "seulement_mt5": len(c["only_mt5"]), "seulement_python": len(c["only_python"]),
        "sens_identiques": int(df.side_equal.sum()) if len(df) else 0,
        "volumes_identiques": int((df.d_lots == 0).sum()) if len(df) else 0,
        "prix_ouverture_identiques": int((df.d_open_price.abs() < 1e-6).sum()) if len(df) else 0,
        "prix_cloture_identiques": int((df.d_close_price.abs() < 1e-6).sum()) if len(df) else 0,
        "heures_cloture_identiques": int((df.d_close_seconds == 0).sum()) if len(df) else 0,
        "resultats_identiques_au_centime": int((df.d_pnl.abs() < 0.005).sum()) if len(df) else 0,
        "ecart_resultat_total": round(float(df.d_pnl.sum()), 2) if len(df) else 0.0,
        "resultat_mt5": round(sum(m["pnl"] for m in mt), 2), "resultat_python": round(sum(x.pnl or 0 for x in py.trades), 2),
        "frais_mt5_commission_swap": round(sum(d.commission + d.swap for d in deals), 2),
        "premiers_ecarts": [{k: str(v) for k, v in r.items()} for r in rows if r["lots_py"] != r["lots_mt5"] or abs(r["pnl_py"] - r["pnl_mt5"]) >= 0.005][:8],
        "seulement_mt5_detail": [{k: str(v) for k, v in m.items()} for m in c["only_mt5"][:8]],
        "seulement_python_detail": [{"open_time": str(x.open_time), "side": x.side, "lots": x.lots, "open": x.open_price, "reason": x.reason} for x in c["only_python"][:8]],
        "refus_python": len(py.refusals), "arrets_python": [(str(a), b) for a, b in py.halts], "fermetures_forcees_python": len(py.flattens),
    }
    (out / "comparaison.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if not k.endswith("detail") and k != "premiers_ecarts"}, indent=1, ensure_ascii=False))
    for k in ("premiers_ecarts", "seulement_mt5_detail", "seulement_python_detail"):
        for r in summary[k][:4]:
            print(k, r)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
