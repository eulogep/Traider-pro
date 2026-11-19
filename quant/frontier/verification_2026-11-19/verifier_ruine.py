"""Verification of 2026-11-19 — what do "−100 % or worse" results mean, and what would a real account have done?

    cd quant && .venv/bin/python frontier/verification_2026-11-19/verifier_ruine.py

Finding being checked: 199 recorded trials end at −100 % of the initial capital or worse. The lab simulator
(`frontier/sim.py`, `stats.daily_returns`) is a RESEARCH measure, by design (PROTOCOL.md):
  - every trade risks 0.5 % of the INITIAL capital, whatever the account has become (no compounding);
  - there is no account: no margin, no margin call, no stop-out, and trading never stops when the capital is gone.
So "−406 %" means 812 R lost at a fixed size of 0.5 % of the initial capital, not a loss a real account can make. This script does NOT
change any recorded result. From each trial's recorded daily series (fingerprint checked) it derives three account
views, all approximations at daily granularity, labelled as such:
  A. fixed size, as recorded, with ruin when the cumulative loss reaches 100 % (the account is empty: trading stops);
  B. size proportional to the CURRENT equity (0.5 % of equity at risk per trade): equity_t = equity_{t-1} × (1 + r_t);
  C. B plus the robot's rule: halt for good when the drawdown from the peak reaches 10 % (ATO Frontier default).
Outputs: ruine_par_essai.csv (one line per trial) and ruine_synthese.json.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
AUDIT = OUT.parent / "audit_2026-11-19"


def views(r: np.ndarray, dates: pd.DatetimeIndex) -> dict:
    cum = np.cumsum(r)
    ruin = np.flatnonzero(cum <= -1.0)
    eq = np.cumprod(1.0 + np.maximum(r, -1.0))
    peak = np.maximum.accumulate(np.maximum(eq, 1.0))
    dd = 1.0 - eq / peak
    halt = np.flatnonzero(dd >= 0.10)
    h = int(halt[0]) if len(halt) else None
    active = np.flatnonzero(r != 0)
    return {
        "net_fixed_pct": round(float(cum[-1]) * 100, 2),
        "ruin_fixed_date": str(dates[ruin[0]].date()) if len(ruin) else "",
        "share_of_period_after_ruin": round(1 - ruin[0] / len(r), 3) if len(ruin) else 0.0,
        "active_days_after_ruin": int((active > ruin[0]).sum()) if len(ruin) else 0,
        "net_compounded_pct": round((float(eq[-1]) - 1) * 100, 2),
        "max_dd_compounded_pct": round(float(dd.max()) * 100, 2),
        "worst_day_pct": round(float(r.min()) * 100, 3),
        "halt10_date": str(dates[h].date()) if h is not None else "",
        "net_at_halt10_pct": round((float(eq[h]) - 1) * 100, 2) if h is not None else round((float(eq[-1]) - 1) * 100, 2),
        "net_after_halt10_would_have_been_pct": round((float(eq[-1]) / float(eq[h]) - 1) * 100, 2) if h is not None else 0.0,
    }


def main() -> None:
    from ai_trader_optimizer.frontier import lab
    from ai_trader_optimizer.frontier.data import REGISTRY_PATH
    from ai_trader_optimizer.frontier.registry import Registry
    summary = pd.read_csv(AUDIT / "performance_summary.csv")
    trials = {t["trial"]: t for t in Registry(REGISTRY_PATH).trials()}
    rows = []
    for _, s in summary.iterrows():
        t = trials[s.trial]
        d = lab._daily(t["dataset"], t["role"], t["trial"], t["result"].get("daily_sha256"))   # fingerprint checked
        rows.append({"trial": s.trial, "dataset_id": s.dataset_id, "family": s.family, "units": s.units,
                     "net_stressed_pct_recorded": s.net_stressed_pct, **views(d.to_numpy(float), d.index)})
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "ruine_par_essai.csv", index=False)
    ruined = df[df.ruin_fixed_date != ""]
    positive = df[df.net_stressed_pct_recorded > 0]
    syn = {
        "essais": len(df),
        "recorded_le_minus_100": int((df.net_stressed_pct_recorded <= -100).sum()),
        "A_ruines_taille_fixe": len(ruined),
        "A_part_mediane_de_la_periode_apres_la_ruine": float(ruined.share_of_period_after_ruin.median()) if len(ruined) else None,
        "B_pire_jour_pct_min": float(df.worst_day_pct.min()),
        "B_compose_final_pct_min": float(df.net_compounded_pct.min()),
        "B_compose_final_pct_median_des_ruines": float(ruined.net_compounded_pct.median()) if len(ruined) else None,
        "B_jamais_a_zero": bool((df.net_compounded_pct > -100).all()),
        "C_arretes_par_drawdown_10": int((df.halt10_date != "").sum()),
        "C_parmi_les_296_positifs_arretes_avant_la_fin": int((positive.halt10_date != "").sum()),
        "C_positifs_arretes_qui_auraient_fini_positifs": int(((positive.halt10_date != "") & (positive.net_compounded_pct > 0)).sum()),
        "C_ruines_arretes_avant_la_ruine": int((ruined.halt10_date != "").sum()) if len(ruined) else 0,
        "C_perte_mediane_a_l_arret_des_ruines_pct": float(ruined.net_at_halt10_pct.median()) if len(ruined) else None,
    }
    (OUT / "ruine_synthese.json").write_text(json.dumps(syn, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(syn, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
