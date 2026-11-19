"""Audit of 2026-11-19 — part 2: the trade list of selected recorded trials, rebuilt with the EXACT code of each trial.

    cd quant && .venv/bin/python frontier/audit_2026-11-19/audit_trades.py <scratch_dir>

The registry kept totals and daily series, not trade lists. For the configurations discussed in the report, the code
of the commit recorded with the trial is extracted with `git archive` into <scratch_dir>, and the recorded
configuration is replayed on the same data. The replay is accepted only if its daily series has EXACTLY the fingerprint
recorded with the trial; otherwise the configuration is reported as "non reproduit" and no trade figure is given.
This replays recorded questions: no new configuration is measured and nothing is written to the registry.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

OUT = Path(__file__).resolve().parent
QUANT = OUT.parents[1]
REPO = QUANT.parent
WORKER = r'''
import json, sys
import numpy as np, pandas as pd
from ai_trader_optimizer.frontier import data, lab, stats
from ai_trader_optimizer.frontier.sim import Costs, simulate_trades
from ai_trader_optimizer.frontier.strategies import FAMILIES, Ctx
jobs = json.loads(sys.argv[1]); out = {}
cache = {}
for j in jobs:
    if j["dataset"] not in cache:
        b = data.load(j["dataset"], "dev")
        kw = {"base_minutes": b.spec.get("base_minutes", 1)} if "base_minutes" in Ctx.__init__.__code__.co_varnames else {}
        cache[j["dataset"]] = (b, Ctx(b.frame, b.spec["timezone"], **kw))
    bars, ctx = cache[j["dataset"]]
    intents = FAMILIES[j["fn"]](ctx, **j["params"])
    res = {}
    for scen in ("stressed", "nominal"):
        tr = simulate_trades(bars.frame, intents, Costs.from_spec(bars.spec, scen))
        res[scen] = tr
    d = stats.daily_returns(res["stressed"], bars.calendar, lab.RISK_FRAC)
    h = __import__("hashlib").sha256(d.index.asi8.tobytes() + d.to_numpy(dtype="float64").tobytes()).hexdigest()
    t = res["stressed"]
    out[j["trial"]] = {"daily_sha256": h, "trades": [[str(a), str(b), int(s), float(r), str(why), int(n)] for a, b, s, r, why, n in
                       zip(t["entry_ts"], t["exit_ts"], t["side"], t["r"], t["reason"], t["bars"])],
                       "nominal_r": [float(x) for x in res["nominal"]["r"]]}
print(json.dumps(out))
'''


def selected(summary: pd.DataFrame) -> list[str]:
    picks = set()
    intraday = summary[summary.dataset_id.isin(["XAUUSD_M1_mqdemo", "BTCUSDT_5m_binance", "ETHUSDT_5m_binance"])]
    for _, x in intraday.groupby("dataset_id"):
        picks |= set(x.sort_values("net_stressed_pct", ascending=False).trial.head(3))
        picks |= set(x.sort_values("t_nw", ascending=False).trial.head(2))
        picks |= set(x[x.trades_or_changes >= 150].sort_values("net_severe_pct", ascending=False).trial.head(1))
    for prefix in ("a9067ccd", "2d922575", "c3088596", "67ab8923", "b1e3afc7", "6ef1dd6f"):
        picks |= set(summary[summary.trial.str.startswith(prefix)].trial)
    gold_named = summary[(summary.dataset_id == "XAUUSD_M1_mqdemo") & summary.family.isin(["sweep_ny_asia", "noise_faithful"])]
    for _, x in gold_named.groupby("family"):
        picks |= set(x.sort_values("net_stressed_pct", ascending=False).trial.head(1))
    return sorted(picks)


def streak(values: list[float]) -> tuple[int, int, float]:
    worst_n = cur_n = 0
    worst_sum = cur_sum = 0.0
    best_n = cur_w = 0
    for v in values:
        if v < 0:
            cur_n, cur_sum, cur_w = cur_n + 1, cur_sum + v, 0
            if cur_n > worst_n or (cur_n == worst_n and cur_sum < worst_sum):
                worst_n, worst_sum = cur_n, cur_sum
        else:
            cur_n, cur_sum, cur_w = 0, 0.0, cur_w + 1
            best_n = max(best_n, cur_w)
    return worst_n, best_n, worst_sum


def main(scratch: Path) -> None:
    from ai_trader_optimizer.frontier.data import REGISTRY_PATH, lab_dir
    from ai_trader_optimizer.frontier.registry import Registry
    summary = pd.read_csv(OUT / "performance_summary.csv")
    trials = {t["trial"]: t for t in Registry(REGISTRY_PATH).trials()}
    hashes_file = REGISTRY_PATH.parent / "daily_hashes_2026-11-12.json"
    legacy = json.loads(hashes_file.read_text(encoding="utf-8"))
    picks = selected(summary)
    by_commit: dict[str, list[dict]] = {}
    for tid in picks:
        t = trials[tid]
        by_commit.setdefault(t["commit"], []).append({"trial": tid, "dataset": t["dataset"], "fn": t["fn"], "params": t["params"]})
    rows, trade_rows = [], []
    for commit, jobs in sorted(by_commit.items()):
        code = scratch / f"code_{commit}"
        if not code.exists():
            code.mkdir(parents=True)
            archive = subprocess.run(["git", "archive", commit, "quant/src", "quant/frontier/datasets.json"], cwd=REPO, capture_output=True, check=True).stdout
            subprocess.run(["tar", "-x", "-C", str(code)], input=archive, check=True)
        env = {"PYTHONPATH": str(code / "quant" / "src"), "ATO_FRONTIER_DIR": str(lab_dir()), "PATH": "/usr/bin:/bin"}
        res = subprocess.run([sys.executable, "-W", "ignore", "-c", WORKER, json.dumps(jobs)], env=env, capture_output=True, text=True, cwd=code)
        if res.returncode != 0:
            raise SystemExit(f"rejeu impossible au commit {commit} :\n{res.stderr[-2000:]}")
        got = json.loads(res.stdout.strip().splitlines()[-1])
        for j in jobs:
            tid, g = j["trial"], got[j["trial"]]
            recorded = trials[tid]["result"].get("daily_sha256") or legacy.get(tid)
            ok = g["daily_sha256"] == recorded
            r = [x[3] for x in g["trades"]]
            wins, losses = [x for x in r if x > 0], [x for x in r if x < 0]
            worst_n, best_n, worst_sum = streak(r)
            hold = pd.to_datetime([x[1] for x in g["trades"]], format="ISO8601") - pd.to_datetime([x[0] for x in g["trades"]], format="ISO8601")
            days = (pd.Timestamp(g["trades"][-1][1]) - pd.Timestamp(g["trades"][0][0])).days if r else 0
            reasons = pd.Series([x[4] for x in g["trades"]]).value_counts().to_dict()
            row = {"trial": tid, "commit": commit, "reproduit_a_l_identique": ok, "trades": len(r),
                   "gagnants": len(wins), "perdants": len(losses), "taux_reussite_pct": round(100 * len(wins) / len(r), 1) if r else None,
                   "gain_moyen_R": round(sum(wins) / len(wins), 3) if wins else None, "perte_moyenne_R": round(sum(losses) / len(losses), 3) if losses else None,
                   "esperance_R": round(sum(r) / len(r), 4) if r else None, "esperance_R_cout_nominal": round(sum(g["nominal_r"]) / len(g["nominal_r"]), 4) if g["nominal_r"] else None,
                   "cout_moyen_par_trade_R": round((sum(g["nominal_r"]) / len(g["nominal_r"]) - sum(r) / len(r)), 4) if r and g["nominal_r"] else None,
                   "pire_trade_R": round(min(r), 3) if r else None, "meilleur_trade_R": round(max(r), 3) if r else None,
                   "pire_serie_pertes_trades": worst_n, "perte_pire_serie_R": round(worst_sum, 2), "meilleure_serie_gains_trades": best_n,
                   "trades_par_mois": round(len(r) / max(days / 30.44, 1e-9), 1) if r else None,
                   "duree_mediane_trade_min": round(float(hold.median().total_seconds() / 60), 1) if r else None,
                   "sorties": json.dumps(reasons, ensure_ascii=False)}
            if not ok:
                row = {k: (v if k in ("trial", "commit", "reproduit_a_l_identique") else None) for k, v in row.items()}
            rows.append(row)
            if ok:
                trade_rows += [{"trial": tid, "entree": a, "sortie": b, "sens": s, "R_cout_stresse": round(v, 4), "motif_sortie": why}
                               for a, b, s, v, why, _ in g["trades"]]
    pd.DataFrame(rows).to_csv(OUT / "trade_statistics.csv", index=False)
    pd.DataFrame(trade_rows).to_csv(OUT / "trades_reconstructed.csv.gz", index=False, compression="gzip")
    print(f"{len(rows)} configurations rejouées, {sum(r['reproduit_a_l_identique'] for r in rows)} à l'identique ; {len(trade_rows)} trades")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
