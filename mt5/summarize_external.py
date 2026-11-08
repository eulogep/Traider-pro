#!/usr/bin/env python3
"""One line per external-robot report: figures recomputed from the deals, reconciled with MT5's summary.

    cd quant && .venv/bin/python ../mt5/summarize_external.py control_v370 ...
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from ai_trader_optimizer.ea_audit import analyse
from ai_trader_optimizer.ea_audit.report import ParsedReport
from ai_trader_optimizer.external_lab.mt5_report import read_members
from ai_trader_optimizer.external_lab.reconstruct import deal_metrics, period_check, reconcile

OUT = Path(__file__).resolve().parent / "results" / "external"


def summary(name: str) -> dict:
    path = OUT / f"{name}.htm"
    rep = max(read_members(path.name, path.read_bytes())[0], key=lambda r: len(r.deals))
    deals = sorted(rep.deals, key=lambda d: (d.time, d.seq))
    trading = [d for d in deals if d.kind in ("buy", "sell")]
    m = deal_metrics(deals)
    rec = reconcile(rep.summary, m)
    beh = analyse(ParsedReport(deals=deals, source_format=rep.source_format, encoding=rep.encoding, header=rep.deal_header), 100.0, "")
    per = period_check(rep.metadata, deals)
    eq = rep.summary.get("equity_dd_maximal", {})
    return {"name": name, "expert": rep.metadata.get("Expert"), "period": rep.metadata.get("Period"),
            "quality": rep.metadata.get("History Quality"), "net": round(m["net_profit"], 2), "final": round(m["final_balance"] or 0, 2),
            "trades": m["total_trades"], "win_pct": round(m["profit_trades_pct"] or 0, 2),
            "pf": round(m["profit_factor"], 3) if m["profit_factor"] else None, "avg_win": round(m["average_profit_trade"] or 0, 2),
            "avg_loss": round(m["average_loss_trade"] or 0, 2), "equity_dd_pct": eq.get("pct"), "balance_dd_pct": round(m["balance_dd_maximal_pct"], 2),
            "reconciled": f"{sum(r['status'] == 'concordant' for r in rec)}/{len(rec)}", "verdict": beh["verdict"]["code"],
            "flags": [f["code"] for f in beh["flags"]], "max_positions": beh["exposure"]["max_positions_same_direction"],
            "max_lots": round(beh["exposure"]["max_gross_lots"], 2), "last_deal": trading[-1].time.isoformat()[:16] if trading else None,
            "ends_early": per["ends_early"]}


if __name__ == "__main__":
    for n in sys.argv[1:]:
        print(json.dumps(summary(n), ensure_ascii=False))
