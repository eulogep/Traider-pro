#!/usr/bin/env python3
"""Validation on 2025, then final on 2026, of the candidates of mt5/OPTIMIZATION_PLAN.md. Each stage runs ONCE per robot.

    python3 mt5/run_validation.py validation
    python3 mt5/run_validation.py final

Candidates are read from results/external/selection.json, never chosen here. The final of a robot opens only if its validation
succeeded. A run without a readable report was not seen: it can be redone. A run with a report can never be replayed.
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
RECORDS = OUT / "validation.jsonl"
SELECTION = OUT / "selection.json"
MAX_EQUITY_DD = 30.0
# Validation: same model as the selection, the plan names no other. Final: real ticks, as the plan requires for these two robots.
STAGES = {"validation": {"from": "2025.01.01", "to": "2025.12.31", "model": 0, "timeout": 3600},
          "final": {"from": "2026.01.01", "to": "2026.10.31", "model": 4, "timeout": 7200}}


def parse_config(text: str) -> dict[str, str]:
    return dict(item.split("=", 1) for item in text.split("_"))


def succeeded(s: dict | None, stops: int | None) -> bool:
    """The plan: no stop-out, equity drawdown at most 30 %, net above zero. A missing figure fails."""
    if s is None or stops is None or s.get("equity_dd_pct") is None or s.get("net") is None:
        return False
    return stops == 0 and s["equity_dd_pct"] <= MAX_EQUITY_DD and s["net"] > 0


def refusal(records: list[dict], robot: str, stage: str) -> str | None:
    """Why this run must not happen, or None."""
    seen = [r for r in records if r["robot"] == robot and r.get("summary")]
    if any(r["stage"] == stage for r in seen):
        return "déjà consulté : une seule fois par étape"
    if stage == "final" and not any(r["stage"] == "validation" and r["success"] for r in seen):
        return "validation absente ou non réussie : le final reste fermé"
    return None


def read_records() -> list[dict]:
    if not RECORDS.exists():
        return []
    return [json.loads(ln) for ln in RECORDS.read_text(encoding="utf-8").splitlines() if ln.strip()]


def main() -> None:
    from select_grid import stop_outs

    stage = sys.argv[1] if len(sys.argv) > 1 else ""
    if stage not in STAGES:
        sys.exit(f"Étapes : {', '.join(STAGES)}")
    spec = STAGES[stage]
    robots = json.loads(SELECTION.read_text(encoding="utf-8"))["robots"]
    for robot, sel in robots.items():
        if not sel.get("selected"):
            print(f"{robot} : aucun réglage sélectionné, rien à tester.")
            continue
        why = refusal(read_records(), robot, stage)
        if why:
            print(f"{robot} : {why}.")
            continue
        name = f"{stage}_{robot}"
        config = parse_config(sel["selected"])
        rec = {"robot": robot, "stage": stage, "config": config, "model": spec["model"], "from": spec["from"], "to": spec["to"], "name": name, "summary": None, "stop_outs": None, "success": False}
        t0 = time.time()
        try:
            run(robot, spec["from"], spec["to"], spec["model"], "M15", name, [f"{k}={v}" for k, v in config.items()], 10000, 100, spec["timeout"])
            out = subprocess.run([str(PY), "-W", "ignore", str(HERE / "summarize_external.py"), name], capture_output=True, text=True, cwd=HERE.parent / "quant", check=False)
            if out.returncode == 0:
                rec["summary"] = json.loads(out.stdout.strip().splitlines()[-1])
                rec["stop_outs"] = stop_outs(OUT / f"{name}.htm")
                rec["success"] = succeeded(rec["summary"], rec["stop_outs"])
            else:
                rec["error"] = out.stderr.strip()[-300:]
        except SystemExit as exc:
            rec["error"] = str(exc)
        rec["seconds"] = round(time.time() - t0)
        with RECORDS.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        s = rec["summary"] or {}
        print(f"{name} : réglage {config}, net {s.get('net')}, DD équité {s.get('equity_dd_pct')} %, PF {s.get('pf')}, trades {s.get('trades')}, stop-outs {rec['stop_outs']} : "
              f"{'réussi' if rec['success'] else 'non réussi'}{' (' + rec['error'] + ')' if rec.get('error') else ''}", flush=True)


if __name__ == "__main__":
    main()
