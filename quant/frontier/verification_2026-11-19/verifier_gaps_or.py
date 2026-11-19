"""Verification of 2026-11-19 — what ATO Gold Pilot's 10 % drawdown limit guarantees when the price jumps.

    cd quant && .venv/bin/python frontier/verification_2026-11-19/verifier_gaps_or.py

The Pilot (mt5/experts/ATO_Gold_Pilot.mq5, AtoGoldCore.mqh, read only) allows an entry only if equity minus the
trade's planned loss AT ITS STOP stays above the floor (peak × 0.90), holds one position at a time, and closes
everything on the first quote where the equity drawdown reaches 10 %. A stop is executed at the first price beyond it:
if the price jumps over the stop, the loss exceeds the plan. This script measures, on the lab's XAUUSD M1 data
(DEV period 2020-2024, already used), every jump between two consecutive M1 bars, in units of the Pilot's stop
distance (2 × ATR(14) of H1 bars at that time), and converts it into the drawdown that the last allowed trade could
reach: 10 % + 0.5 % × jump / stop distance (worst case: the jump starts exactly at the stop).
Approximation: M1 bars, not ticks (a jump inside a minute is not seen); spread widening is not included.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent


def main() -> None:
    from ai_trader_optimizer.frontier import data
    f = data.load("XAUUSD_M1_mqdemo", "dev").frame
    h1 = f.resample("1h").agg({"high": "max", "low": "min", "close": "last"}).dropna()
    tr = np.maximum(h1.high, h1.close.shift()) - np.minimum(h1.low, h1.close.shift())
    stop = (2.0 * tr.rolling(14).mean()).shift(1)                       # known before the hour starts
    stop_at = stop.reindex(f.index, method="ffill")
    prev_close, gap_min = f.close.shift(), (f.index.to_series().diff().dt.total_seconds() / 60).to_numpy()
    jump = (f.open - prev_close).abs()
    rows = pd.DataFrame({"jump": jump, "stop": stop_at, "pause_min": gap_min}).dropna()
    rows["ratio"] = rows.jump / rows.stop
    kinds = {"toutes les minutes": rows, "reprise après la pause quotidienne (30 min à 6 h)": rows[(rows.pause_min > 30) & (rows.pause_min < 360)],
             "reprise après le week-end (> 24 h)": rows[rows.pause_min > 1440]}
    out = {}
    for name, x in kinds.items():
        q = x.ratio.quantile([0.5, 0.99, 0.999]).round(3).to_dict()
        worst = x.ratio.idxmax()
        out[name] = {"cas": int(len(x)), "saut_median_en_stops": q[0.5], "p99": q[0.99], "p999": q[0.999], "max": round(float(x.ratio.max()), 3),
                     "date_du_max": str(worst), "saut_max_usd": round(float(x.jump.loc[worst]), 2),
                     "drawdown_possible_pire_cas_pct": round(10 + 0.5 * float(x.ratio.max()), 2),
                     "cas_au_dela_d_un_stop": int((x.ratio > 1).sum())}
    (OUT / "gaps_or_pilot.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
