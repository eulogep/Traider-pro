#!/usr/bin/env python3
"""Runs the selection grid of mt5/OPTIMIZATION_PLAN.md. Resumable: finished configurations are skipped.

    caffeinate -i python3 mt5/run_grid.py > mt5/results/grid.log 2>&1

Launched with the system Python; each report is summarised by the project's venv (mt5/summarize_external.py).
"""

from __future__ import annotations

import itertools
import json
import subprocess
import time
from pathlib import Path

from run_external_ea import OUT, run

HERE = Path(__file__).resolve().parent
PY = HERE.parent / "quant" / ".venv" / "bin" / "python"
RESULTS = OUT / "grid_selection.jsonl"
YEARS = {"2023": ("2023.01.01", "2023.12.31"), "2024": ("2024.01.01", "2024.12.31")}


def plan() -> list[dict]:
    jobs = []
    for robot in ("v370", "x41"):
        for lots, dd in itertools.product(range(7), range(7)):
            for year, (a, b) in YEARS.items():
                jobs.append({"robot": robot, "config": {"InpAutoLotsValue": lots, "InpDDMode": dd}, "year": year,
                             "from": a, "to": b, "model": 0, "timeout": 1200})
    for lot, mult, flo in itertools.product((0.1, 0.4), (1.0, 1.5), (30.0, 90.0)):
        jobs.append({"robot": "gold", "config": {"InitialLotSize": lot, "SteppedLotMultiplier": mult, "MaxFloatingLossPercent": flo},
                     "year": "2024", "from": YEARS["2024"][0], "to": YEARS["2024"][1], "model": 1, "timeout": 5400})
    return jobs


def key(j: dict) -> str:
    cfg = "_".join(f"{k}{v}" for k, v in j["config"].items()).replace(".", "p")
    return f"grid_{j['robot']}_{j['year']}_{cfg}"


def main() -> None:
    done = set()
    if RESULTS.exists():
        done = {json.loads(ln)["key"] for ln in RESULTS.read_text().splitlines() if ln.strip()}
    jobs = plan()
    print(f"{len(jobs)} essais prévus, {len(done)} déjà faits", flush=True)
    for n, j in enumerate(jobs, 1):
        k = key(j)
        if k in done:
            continue
        t0 = time.time()
        rec = {"key": k, **j}
        try:
            run(j["robot"], j["from"], j["to"], j["model"], "M15", k, [f"{a}={b}" for a, b in j["config"].items()],
                10000, 100, j["timeout"])
            out = subprocess.run([str(PY), "-W", "ignore", str(HERE / "summarize_external.py"), k], capture_output=True, text=True,
                                 cwd=HERE.parent / "quant", check=False)
            rec["summary"] = json.loads(out.stdout.strip().splitlines()[-1]) if out.returncode == 0 else None
            if rec["summary"] is None:
                rec["error"] = out.stderr.strip()[-300:]
        except SystemExit as exc:
            rec["error"] = str(exc)
            subprocess.run(["pkill", "-f", r"MetaTrader 5.terminal64\.exe"], check=False)
            time.sleep(4)
            subprocess.run(["pkill", "-f", r"metatester64\.exe"], check=False)
            time.sleep(6)
        rec["seconds"] = round(time.time() - t0)
        with RESULTS.open("a") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(f"{n}/{len(jobs)} {k} {rec['seconds']} s", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
