"""Descriptive ranking of 2026-11-19 — the best HISTORICAL compromise between six criteria, from recorded results only.

    cd quant && .venv/bin/python frontier/verification_2026-11-19/classement_compromis.py

Pool: trials positive at stressed cost, with at least 150 trades (all FX trials, which change positions monthly).
Six criteria, each turned into a percentile rank inside the pool (1 = best), then averaged with equal weights:
  rendement      net % per year at stressed cost                 (higher is better)
  régularité     share of months with a positive result          (higher)
  drawdown       maximum drawdown, points of capital             (lower)
  frais          net % at SEVERE cost                            (higher)
  paramètres     share of neighbouring settings that pass (plateau, from the screening)   (higher)
  court / long   the weaker of the two halves of the period, %   (higher: both halves positive is better)
At most one configuration per market × family, so that five variants of one idea do not fill the list.
WARNING: these rules were written on 2026-11-19, AFTER the results were seen. The ranking describes the past; it
has no inferential value, selects nothing for an account, and every configuration in it failed the protocol (0 candidates).
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

OUT = Path(__file__).resolve().parent
AUDIT = OUT.parent / "audit_2026-11-19"
CRITERIA = {"rendement": ("net_stressed_pct_per_year", True), "regularite": ("pct_months_positive", True), "drawdown": ("max_dd_pts", False),
            "frais": ("net_severe_pct", True), "parametres": ("plateau", True), "court_long": ("weaker_half_pct", True)}


def main() -> None:
    d = pd.read_csv(AUDIT / "performance_summary.csv")
    d["weaker_half_pct"] = d[["first_half_pct", "second_half_pct"]].min(axis=1)
    pool = d[(d.net_stressed_pct > 0) & ((d.trades_or_changes >= 150) | (d.dataset_id == "FX7_D_ecb"))].copy()
    for name, (col, up) in CRITERIA.items():
        pool[f"rang_{name}"] = pool[col].rank(pct=True, ascending=not up)
    pool["rang_moyen"] = pool[[f"rang_{n}" for n in CRITERIA]].mean(axis=1)
    pool = pool.sort_values("rang_moyen")
    best = pool.drop_duplicates(["dataset_id", "family"]).head(10)
    cols = ["trial", "dataset", "family_fr", "params", "rang_moyen", *[f"rang_{n}" for n in CRITERIA], "net_stressed_pct", "net_stressed_pct_per_year",
            "net_nominal_pct", "net_severe_pct", "pct_months_positive", "max_dd_pts", "plateau", "first_half_pct", "second_half_pct", "t_nw",
            "trades_or_changes", "years_positive", "criteria_failed"]
    best[cols].round(3).to_csv(OUT / "classement_compromis.csv", index=False)
    print(f"pool : {len(pool)} essais positifs ; une configuration par marché et famille")
    print(best[["trial", "dataset", "family_fr", "rang_moyen", "net_stressed_pct", "net_severe_pct", "pct_months_positive", "max_dd_pts", "plateau",
                "first_half_pct", "second_half_pct", "t_nw", "criteria_failed"]].round(2).to_string(index=False))


if __name__ == "__main__":
    main()
