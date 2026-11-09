#!/usr/bin/env python3
"""Steps 1 and 2 of mt5/EXPLORATORY_DDVALUE.md: what does a non-zero InpDDValue change? 72 trials on 2023 and 2024, apart from the campaign.

    cd quant && .venv/bin/python -W ignore ../mt5/explore_ddvalue.py

Exploratory: no setting from this file is selected or validated. Results go to results/external/explore_ddvalue.jsonl. Resumable.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

from run_external_ea import OUT, run

HERE = Path(__file__).resolve().parent
PY = HERE.parent / "quant" / ".venv" / "bin" / "python"
RESULTS = OUT / "explore_ddvalue.jsonl"
GRID = OUT / "grid_selection.jsonl"
FIELDS = ("net", "trades", "pf", "equity_dd_pct", "max_lots", "last_deal", "flags")


def jobs() -> list[dict]:
    return [{"robot": robot, "year": year, "value": value, "mode": mode, "key": f"explore_{robot}_{year}_DDValue{value}_Mode{mode}"}
            for robot in ("v370", "x41") for year in ("2023", "2024") for value in (10, 20, 30) for mode in range(1, 7)]


def main() -> None:
    if not GRID.exists():
        sys.exit("Grille absente.")
    grid = {json.loads(ln)["key"]: json.loads(ln) for ln in GRID.read_text(encoding="utf-8").splitlines() if ln.strip()}
    done = {}
    if RESULTS.exists():
        done = {json.loads(ln)["key"]: json.loads(ln) for ln in RESULTS.read_text(encoding="utf-8").splitlines() if ln.strip()}
    for j in jobs():
        if j["key"] in done:
            continue
        rec = {**j, "summary": None}
        t0 = time.time()
        try:
            run(j["robot"], f"{j['year']}.01.01", f"{j['year']}.12.31", 0, "M15", j["key"], ["InpAutoLotsValue=3", f"InpDDMode={j['mode']}", f"InpDDValue={j['value']}"], 10000, 100, 1800)
            out = subprocess.run([str(PY), "-W", "ignore", str(HERE / "summarize_external.py"), j["key"]], capture_output=True, text=True, cwd=HERE.parent / "quant", check=False)
            rec["summary"] = json.loads(out.stdout.strip().splitlines()[-1]) if out.returncode == 0 else None
            if rec["summary"] is None:
                rec["error"] = out.stderr.strip()[-300:]
        except SystemExit as exc:
            rec["error"] = str(exc)
        rec["seconds"] = round(time.time() - t0)
        with RESULTS.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        done[j["key"]] = rec
    for robot in ("v370", "x41"):
        for year in ("2023", "2024"):
            base = grid[f"grid_{robot}_{year}_InpAutoLotsValue3_InpDDMode0"]["summary"]
            print(f"{robot} {year} référence InpDDValue=0 :", {k: base.get(k) for k in FIELDS})
            for j in jobs():
                if j["robot"] != robot or j["year"] != year:
                    continue
                s = done[j["key"]].get("summary")
                changed = bool(s) and any(s.get(k) != base.get(k) for k in ("net", "trades", "equity_dd_pct"))
                print(f"  valeur {j['value']} mode {j['mode']} :", ({k: s.get(k) for k in FIELDS} if changed else "identique à la référence") if s else done[j["key"]].get("error"))


if __name__ == "__main__":
    main()
