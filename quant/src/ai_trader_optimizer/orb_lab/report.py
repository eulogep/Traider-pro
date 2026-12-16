"""ORB Lab — descriptive report on trials ALREADY recorded (no new configuration): news contribution against its placebo,
short windows, degraded execution, feasibility with a small account.

    ATO_FRONTIER_DIR=... python -m ai_trader_optimizer.orb_lab.report --out quant/orb_lab/reports/etudes.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from ..frontier import stats
from ..frontier.registry import Registry
from . import lab

GOLD = "XAUUSD_M1_mqdemo"
WINDOWS = {"1 jour": 1, "2 jours": 2, "1 semaine": 5, "2 semaines": 10, "1 mois": 21, "3 mois": 63, "6 mois": 126, "1 an": 252, "5 ans": 10_000}
CAPITALS = (20, 50, 100, 250, 500, 1000, 2500, 5000, 10000)
EURUSD, MIN_OZ, MARGIN = 1.10, 1.0, 0.05      # assumptions: fixed rate; 0.01 lot = 1 ounce; 1:20 leverage (EU retail, gold)


def block_ci(x: np.ndarray, block: int = 10, draws: int = 2000, seed: int = 20261216) -> tuple[float, float]:
    """95 % interval of the mean, circular blocks of `block` days."""
    rng = np.random.default_rng(seed)
    n = len(x)
    idx = (rng.integers(0, n, (draws, n // block + 1))[:, :, None] + np.arange(block)).reshape(draws, -1)[:, :n] % n
    lo, hi = np.percentile(x[idx].mean(axis=1), [2.5, 97.5])
    return float(lo), float(hi)


def _kind(p: dict) -> str:
    return "réplique de l'article" if p["stop"] == "0.1" else "référence"


def news_contribution(trials: list[dict]) -> list[dict]:
    base = {(t["params"]["session"], _kind(t["params"])): t for t in trials if t["family"] == "orb_classic_XAU" and _is_base(t["params"])}
    rows = []
    for (session, kind), t in base.items():
        same = {x["params"]["news"]: x for x in trials if x["family"] == "orb_news_XAU" and x["params"]["session"] == session and _kind(x["params"]) == kind}
        if not same:
            continue
        d = {k: lab._daily(GOLD, x).to_numpy() for k, x in {"off": t, **same}.items()}
        def per_trade(x: dict) -> float:
            return round(x["result"]["total_r"] / max(x["result"]["metrics"]["trades"], 1), 4)
        row = {"session": session, "règle": kind, "r_par_trade": {"off": per_trade(t), **{k: per_trade(x) for k, x in same.items()}},
               "trades": {"off": t["result"]["metrics"]["trades"], **{k: x["result"]["metrics"]["trades"] for k, x in same.items()}}}
        for a, b in (("exclude", "placebo_exclude"), ("only", "placebo_only")):
            lo, hi = block_ci(d[a] - d[b])
            row[f"{a}_moins_placebo_pct_par_an"] = [round(v * 252 * 100, 2) for v in (float((d[a] - d[b]).mean()), lo, hi)]
        r = row["r_par_trade"]
        lo, hi = row["only_moins_placebo_pct_par_an"][1:]
        row["only_utile"] = bool(r["only"] > max(r["off"], r["placebo_only"]) and lo > 0)
        lo, hi = row["exclude_moins_placebo_pct_par_an"][1:]
        row["exclude_utile"] = bool(r["exclude"] > max(r["off"], r["placebo_exclude"]) and lo > 0)
        rows.append(row)
    return rows


def _is_base(p: dict) -> bool:
    plain = not (p["rvol"] or p["trend"] or p["vwap"] or p["vol"]) and p["entry"] == "touch"
    return plain and ((p["range_min"], p["direction"], p["stop"], p["target_r"]) in ((15, "both", "range", 2.0), (5, "candle", "0.1", 0.0)))


def short_windows(dataset: str, t: dict) -> dict:
    s = lab._daily(dataset, t)
    out = {}
    for name, n in WINDOWS.items():
        x = s.iloc[-n:]
        tr = pd.read_parquet(lab.RESULTS / dataset / f"{t['trial']}.trades.parquet")
        tr = tr[tr["exit_ts"] >= x.index[0]]
        out[name] = {"trades": int(len(tr)), "net_pct": round(float(x.sum()) * 100, 2), "max_dd_pct": round(stats.max_drawdown(x) * 100, 2),
                     "taux_gain": round(float((tr["r"] > 0).mean()), 3) if len(tr) else None}
    return out


def small_accounts(t: dict) -> list[dict]:
    """Gold, smallest lot: which trades can really be taken without exceeding the risk budget, and what is risked otherwise."""
    tr = pd.read_parquet(lab.RESULTS / GOLD / f"{t['trial']}.trades.parquet")
    tr = tr[tr["entry_ts"] >= "2024-01-01"]
    loss = tr["stop"].to_numpy(float) * MIN_OZ / EURUSD
    margin = tr["entry"].to_numpy(float) * MIN_OZ * MARGIN / EURUSD
    return [{"capital_eur": c, "trades_respectant_0_5_pct": round(float(((loss <= 0.005 * c) & (margin <= 0.5 * c)).mean()), 3),
             "trades_respectant_1_pct": round(float(((loss <= 0.01 * c) & (margin <= 0.5 * c)).mean()), 3),
             "risque_median_au_lot_minimal_pct": round(float(np.median(loss)) / c * 100, 2), "marge_mediane_pct_du_capital": round(float(np.median(margin)) / c * 100, 1)} for c in CAPITALS]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, required=True)
    out = ap.parse_args().out
    reg = Registry(lab.REGISTRY_PATH)
    trials = [t for t in reg.trials() if t["result"] is not None]
    gold = [t for t in trials if t["dataset"] == GOLD]
    report: dict = {"news": news_contribution(gold), "fenetres": {}, "execution_degradee": {}, "petit_capital": {}, "taux_de_reussite": {}}
    for dataset in sorted({t["dataset"] for t in trials}):
        ctx, bars = lab.prepare(dataset)
        two = [t["result"]["metrics"] for t in trials if t["dataset"] == dataset and t["params"]["target_r"] == 2.0 and t["result"]["metrics"]["trades"] >= 150]
        report["taux_de_reussite"][dataset] = {"configurations_a_2_pour_1": len(two), "median": round(float(np.median([m["win_rate"] for m in two])), 3), "max": max(m["win_rate"] for m in two)}
        for t in trials:
            if t["dataset"] == dataset and t["params"]["news"] == "off" and _is_base(t["params"]):
                name = f"{dataset} / {t['params']['session']} / {_kind(t['params'])}"
                report["fenetres"][name] = short_windows(dataset, t)
                report["execution_degradee"][name] = lab.execution_stress(ctx, bars, t["params"])
                if dataset == GOLD:
                    report["petit_capital"][name] = small_accounts(t)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
