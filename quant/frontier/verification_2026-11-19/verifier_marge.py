"""Verification of 2026-11-19 — margin and leverage implied by the lab's fixed-risk sizing.

    cd quant && .venv/bin/python frontier/verification_2026-11-19/verifier_marge.py <scratch_dir>

The lab sizes every trade so that the stop costs 0.5 % of the capital, and has no margin model. A real account caps
the notional: leverage of the broker (1:100 assumed for the check, 1:20 for EU retail gold, 1:2 for EU retail crypto)
and the robot's own limits (gross exposure 6 × equity, margin 50 % of equity). For the 22 configurations already
replayed identically by the audit (same code, same fingerprint), this script replays them again with the code of
their commit and records, for every trade, notional / capital = 0.005 × entry / stop distance. Nothing is written to
the registry; no new configuration is measured.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

OUT = Path(__file__).resolve().parent
AUDIT = OUT.parent / "audit_2026-11-19"
QUANT = OUT.parents[1]
REPO = QUANT.parent
sys.path.insert(0, str(AUDIT))
import audit_trades  # noqa: E402

WORKER = audit_trades.WORKER.replace(
    'out[j["trial"]] = {"daily_sha256": h, "trades"',
    'out[j["trial"]] = {"lev": [float(0.005 * e / s) for e, s in zip(t["entry"], t["stop"])], "daily_sha256": h, "trades"')


def main(scratch: Path) -> None:
    from ai_trader_optimizer.frontier.data import REGISTRY_PATH, lab_dir
    from ai_trader_optimizer.frontier.registry import Registry
    stats = pd.read_csv(AUDIT / "trade_statistics.csv")
    trials = {t["trial"]: t for t in Registry(REGISTRY_PATH).trials()}
    legacy = json.loads((REGISTRY_PATH.parent / "daily_hashes_2026-11-12.json").read_text(encoding="utf-8"))
    by_commit: dict[str, list[dict]] = {}
    for tid in stats.trial:
        t = trials[tid]
        by_commit.setdefault(t["commit"], []).append({"trial": tid, "dataset": t["dataset"], "fn": t["fn"], "params": t["params"]})
    rows = []
    for commit, jobs in sorted(by_commit.items()):
        code = scratch / f"code_{commit}"
        if not code.exists():
            code.mkdir(parents=True)
            archive = subprocess.run(["git", "archive", commit, "quant/src", "quant/frontier/datasets.json"], cwd=REPO, capture_output=True, check=True).stdout
            subprocess.run(["tar", "-x", "-C", str(code)], input=archive, check=True)
        env = {"PYTHONPATH": str(code / "quant" / "src"), "ATO_FRONTIER_DIR": str(lab_dir()), "PATH": "/usr/bin:/bin"}
        res = subprocess.run([sys.executable, "-W", "ignore", "-c", WORKER, json.dumps(jobs)], env=env, capture_output=True, text=True, cwd=code)
        if res.returncode != 0:
            raise SystemExit(res.stderr[-2000:])
        got = json.loads(res.stdout.strip().splitlines()[-1])
        for j in jobs:
            g, tid = got[j["trial"]], j["trial"]
            ok = g["daily_sha256"] == (trials[tid]["result"].get("daily_sha256") or legacy.get(tid))
            lev = pd.Series(g["lev"])
            rows.append({"trial": tid, "dataset": j["dataset"], "reproduit_a_l_identique": ok, "trades": len(lev),
                         "notionnel_median_x_capital": round(lev.median(), 2), "notionnel_p95_x_capital": round(lev.quantile(.95), 2),
                         "notionnel_max_x_capital": round(lev.max(), 2),
                         "pct_trades_au_dela_de_6x_limite_robot": round(100 * (lev > 6).mean(), 1),
                         "pct_trades_au_dela_de_20x_levier_UE_or": round(100 * (lev > 20).mean(), 1),
                         "pct_trades_au_dela_de_2x_levier_UE_crypto": round(100 * (lev > 2).mean(), 1),
                         "pct_trades_au_dela_de_100x": round(100 * (lev > 100).mean(), 1)})
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "marge_par_configuration.csv", index=False)
    print(df.to_string(index=False))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
