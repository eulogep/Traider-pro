"""Formal check of the claim « no recorded trial would pass D2 with correction 2a ». Changes NO official verdict.

Reads the stored daily series of every recorded DEV trial (fingerprints verified) and recomputes both versions of D2.
    ATO_FRONTIER_DIR=<frontier data> python quant/frontier/evaluator_v2/recheck_2a.py --out FILE
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from ai_trader_optimizer.frontier import lab, stats  # noqa: E402
from ai_trader_optimizer.frontier.data import REGISTRY_PATH  # noqa: E402
from ai_trader_optimizer.frontier.registry import Registry  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--out", type=Path, required=True)
out = ap.parse_args().out
reg = Registry(REGISTRY_PATH)
trials = [t for t in reg.trials(role="dev") if t["result"] is not None]
report, total, unverified = {}, 0, 0
for dataset in sorted({t["dataset"] for t in trials}):
    mine = [t for t in trials if t["dataset"] == dataset]
    series = {}
    for t in mine:
        series[t["trial"]] = lab._daily(dataset, "dev", t["trial"], t["result"].get("daily_sha256")).to_numpy(float)
    sr = np.array([stats.sharpe(x) for x in series.values()])
    n, var = len(mine), float(sr.var(ddof=1))
    rows = []
    for t in mine:
        x = series[t["trial"]]
        rows.append({"trial": t["trial"], "family": t["family"], "params": t["params"], "t_nw": round(stats.nw_tstat(x), 3),
                     "dsr_official": round(stats.deflated_sharpe(x, var, n), 4), "dsr_2a": round(stats.deflated_sharpe(x, 1.0 / len(x), n), 4)})
    best_dsr, best_t = max(rows, key=lambda r: r["dsr_2a"]), max(rows, key=lambda r: r["t_nw"])
    report[dataset] = {"trials": n, "days": len(x), "pass_official": sum(r["t_nw"] >= 2.5 and r["dsr_official"] >= 0.90 for r in rows),
                       "pass_2a": sum(r["t_nw"] >= 2.5 and r["dsr_2a"] >= 0.90 for r in rows), "t_at_least_2_5": sum(r["t_nw"] >= 2.5 for r in rows),
                       "best_dsr_2a": best_dsr, "best_t": best_t}
    total += n
report["_total"] = {"trials": total, "reserved_without_result": sum(1 for t in reg.trials() if t["result"] is None),
                    "pass_2a": sum(v["pass_2a"] for v in report.values()), "pass_official": sum(v["pass_official"] for v in report.values())}
out.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(json.dumps(report, ensure_ascii=False, indent=1))
