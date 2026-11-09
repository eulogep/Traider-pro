#!/usr/bin/env python3
"""Applies the criteria of mt5/OPTIMIZATION_PLAN.md to the recorded trials, without changing them. Reads files only.

    cd quant && .venv/bin/python -W ignore ../mt5/select_grid.py

A robot gets a selection only when all its planned trials are recorded with a report. A selection stays a candidate: it
says nothing about 2025 or 2026, and only the validation and the final of the plan can do that.
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

from behaviour import close_reason
from run_grid import RESULTS, key, plan

from ai_trader_optimizer.external_lab.mt5_report import read_members

OUT = RESULTS.parent / "selection.json"
DEPOSIT = 10_000.0
# the five criteria of the plan, unchanged
MAX_EQUITY_DD = 30.0
MIN_PF = 1.10
MIN_TRADES = 50


def stop_outs(path: Path) -> int:
    rep = max(read_members(path.name, path.read_bytes())[0], key=lambda r: len(r.deals))
    return sum(1 for d in rep.deals if d.kind in ("buy", "sell") and d.direction in ("out", "inout") and close_reason(d.comment) == "stop_out")


def failures(s: dict | None, stops: int | None) -> list[str]:
    """Why one trial fails the plan. Anything missing fails: an absent figure is never read as a pass."""
    if s is None:
        return ["essai_sans_rapport"]
    out = []
    if stops is None or stops > 0:
        out.append("stop_out")
    if s.get("equity_dd_pct") is None or s["equity_dd_pct"] > MAX_EQUITY_DD:
        out.append("drawdown_equite")
    if s.get("net") is None or s["net"] <= 0:
        out.append("net")
    if s.get("pf") is None or s["pf"] < MIN_PF:
        out.append("profit_factor")
    if s.get("trades") is None or s["trades"] < MIN_TRADES:
        out.append("trades")
    return out


def score(s: dict) -> float:
    return 100.0 * s["net"] / DEPOSIT / s["equity_dd_pct"] if s["equity_dd_pct"] else float("-inf")


def signature(periods: dict[str, dict]) -> tuple:
    """Two settings with the same signature did the same thing on every selection period, as far as the reports show."""
    return tuple((y, s["net"], s["trades"], s["equity_dd_pct"], s["pf"]) for y, s in sorted(periods.items()))


def select(configs: dict[str, dict[str, tuple[dict | None, int | None]]]) -> dict:
    """configs: {config: {year: (summary, stop-outs)}}. The plan ranks on the highest minimum of return % / equity drawdown %."""
    rejected: Counter[str] = Counter()
    eligible = {}
    for name, periods in configs.items():
        why = sorted({w for s, stops in periods.values() for w in failures(s, stops)})
        if why:
            rejected.update(why)
        else:
            eligible[name] = {y: s for y, (s, _) in periods.items()}
    if not eligible:
        return {"eligible": 0, "rejected_by": dict(rejected), "selected": None, "same_behaviour": []}
    rank = {name: min(score(s) for s in periods.values()) for name, periods in eligible.items()}
    best = max(rank.values())
    first = min(name for name, v in rank.items() if v == best)  # identical figures: see the tie rule in the plan
    tied = sorted(n for n, v in rank.items() if v == best and signature(eligible[n]) == signature(eligible[first]))
    others = sorted(n for n, v in rank.items() if v == best and n not in tied)
    return {"eligible": len(eligible), "rejected_by": dict(rejected), "selected": None if others else first, "score": round(best, 4),
            "same_behaviour": tied, "unresolved_tie": others, "periods": eligible[first],
            "ranking": sorted(((round(v, 4), n) for n, v in rank.items()), reverse=True)[:10]}


def main() -> None:
    records = {}
    for ln in RESULTS.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            rec = json.loads(ln)
            records[rec["key"]] = rec
    jobs = plan()
    configs: dict[str, dict] = defaultdict(lambda: defaultdict(dict))
    missing: Counter[str] = Counter()
    for j in jobs:
        k = key(j)
        name = "_".join(f"{a}={b}" for a, b in j["config"].items())
        rec = records.get(k)
        if rec is None:
            missing[j["robot"]] += 1
            continue
        s = rec.get("summary")
        report = RESULTS.parent / f"{k}.htm"
        configs[j["robot"]][name][j["year"]] = (s, stop_outs(report) if s and report.exists() else None)
    result = {"trials_expected": len(jobs), "trials_recorded": len(records), "robots": {}}
    for robot in ("v370", "x41", "gold"):
        tested = configs[robot]
        if missing[robot]:
            result["robots"][robot] = {"complete": False, "missing_trials": missing[robot], "selected": None}
            print(f"{robot} : {missing[robot]} essais manquants, aucune sélection.")
            continue
        out = {"complete": True, "configurations": len(tested), **select(tested)}
        result["robots"][robot] = out
        print(f"\n{robot} : {out['eligible']} configurations éligibles sur {out['configurations']} ; rejets par critère : {out['rejected_by']}")
        if out["selected"]:
            print(f"  sélection (candidate, ni validée ni rentable) : {out['selected']}, score {out['score']}, même comportement : {len(out['same_behaviour'])} réglages")
            for y, s in sorted(out["periods"].items()):
                print(f"  {y} : net {s['net']}, DD équité {s['equity_dd_pct']} %, PF {s['pf']}, trades {s['trades']}, lots max {s['max_lots']}")
        elif out.get("unresolved_tie"):
            print(f"  égalité non résolue : {out['unresolved_tie']}")
        else:
            print("  aucun réglage testé ne convient")
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
