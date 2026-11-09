#!/usr/bin/env python3
"""What a robot DID, read from its MT5 report: frequency, clustering, lots, extreme losses, closes. Never why it did it:
the robots of the pilot trader are closed .ex5 files, nothing is decompiled or copied, and their algorithm stays unknown.

    cd quant && .venv/bin/python ../mt5/behaviour.py --year 2024
"""

from __future__ import annotations

import argparse
import json
import statistics
from collections import defaultdict
from pathlib import Path

from ai_trader_optimizer.ea_audit.analysis import END_OF_TEST, STOP_OUT
from ai_trader_optimizer.external_lab.mt5_report import read_members

RESULTS = Path(__file__).resolve().parent / "results"
EPS = 1e-9
CLOSE_LABELS = {"stop_out": "stop-out", "stop_loss": "stop", "take_profit": "objectif", "end_of_test": "fin de test",
                "robot_without_reason": "robot, sans motif écrit"}
UNKNOWN = ["la règle d'entrée et la règle de sortie", "l'effet d'un paramètre en dehors des réglages testés",
           "les filtres internes du robot", "son comportement sur un autre marché ou une autre période"]


def close_reason(comment: str) -> str:
    text = (comment or "").strip().lower()
    if STOP_OUT.match(text):
        return "stop_out"
    if END_OF_TEST.search(text):
        return "end_of_test"
    if text.startswith("sl"):
        return "stop_loss"
    if text.startswith("tp"):
        return "take_profit"
    return "robot_without_reason"


def behaviour(deals: list) -> dict:
    """Facts computed from the list of deals. A cluster is what stays open on one side between two returns to flat."""
    trading = sorted((d for d in deals if d.kind in ("buy", "sell")), key=lambda d: (d.time, d.seq))
    entries = [d for d in trading if d.direction in ("in", "inout")]
    exits = [d for d in trading if d.direction in ("out", "inout")]
    closes = dict.fromkeys(CLOSE_LABELS, 0)
    per_day: dict[str, float] = defaultdict(float)
    per_month: dict[str, float] = defaultdict(float)
    for d in exits:
        closes[close_reason(d.comment)] += 1
    for d in trading:
        per_day[d.time.date().isoformat()] += d.net
        per_month[d.time.strftime("%Y-%m")] += d.net

    open_lots = {1: 0.0, -1: 0.0}
    current = {1: None, -1: None}
    clusters: list[dict] = []
    last_entry = {}
    gaps: list[float] = []
    peak_open = 0.0
    for d in trading:
        buy = d.kind == "buy"
        if d.direction in ("in", "inout"):
            side = 1 if buy else -1
            if current[side] is None:
                current[side] = {"entries": 0, "net": 0.0}
                clusters.append(current[side])
            current[side]["entries"] += 1
            current[side]["net"] += d.net
            open_lots[side] += d.volume
            if side in last_entry:
                gaps.append((d.time - last_entry[side]).total_seconds() / 60.0)
            last_entry[side] = d.time
            peak_open = max(peak_open, open_lots[1] + open_lots[-1])
        if d.direction in ("out", "inout"):
            side = -1 if buy else 1  # a sell closes a long position
            open_lots[side] = max(0.0, open_lots[side] - d.volume)
            if current[side] is not None:
                current[side]["net"] += d.net
            if open_lots[side] <= EPS:
                current[side] = None

    volumes = [d.volume for d in entries]
    results = [d.net for d in exits]
    losses = sum(x for x in per_day.values() if x < 0)
    losing_days = sum(x < 0 for x in per_day.values())
    worst_day = min(per_day.items(), key=lambda kv: kv[1], default=(None, None))
    worst_month = min(per_month.items(), key=lambda kv: kv[1], default=(None, None))
    sizes = [c["entries"] for c in clusters]
    return {
        "frequency": {"entries": len(entries), "exits": len(exits), "active_days": len({d.time.date() for d in entries}),
                      "active_months": len({d.time.strftime("%Y-%m") for d in entries}),
                      "entries_per_active_month": round(len(entries) / max(1, len({d.time.strftime("%Y-%m") for d in entries})), 1),
                      "first": entries[0].time.isoformat()[:16] if entries else None, "last": entries[-1].time.isoformat()[:16] if entries else None},
        "clustering": {"clusters": len(clusters), "entries_per_cluster_median": statistics.median(sizes) if sizes else None,
                       "entries_per_cluster_max": max(sizes, default=None),
                       "share_entries_within_60_min_same_side": round(sum(g <= 60 for g in gaps) / len(gaps), 3) if gaps else None,
                       "median_minutes_between_same_side_entries": round(statistics.median(gaps), 1) if gaps else None},
        "lots": {"min": min(volumes, default=None), "median": statistics.median(volumes) if volumes else None, "max": max(volumes, default=None),
                 "max_open": round(peak_open, 2), "max_entry_over_min_entry": round(max(volumes) / min(volumes), 2) if volumes else None},
        "extremes": {"worst_trade": round(min(results), 2) if results else None, "best_trade": round(max(results), 2) if results else None,
                     "losing_days": losing_days, "worst_day": worst_day[0], "worst_day_net": round(worst_day[1], 2) if worst_day[1] is not None else None,
                     "worst_month": worst_month[0], "worst_month_net": round(worst_month[1], 2) if worst_month[1] is not None else None,
                     "worst_cluster_net": round(min((c["net"] for c in clusters), default=0.0), 2),
                     "worst_day_share_of_losing_days": round(worst_day[1] / losses, 3) if losses < 0 and worst_day[1] is not None else None},
        "closes": closes,
    }


def read_report(path: Path) -> list:
    return max(read_members(path.name, path.read_bytes())[0], key=lambda r: len(r.deals)).deals


def robots(year: str) -> list[tuple[str, Path]]:
    out = [("ATO Gold EA", RESULTS / "gold" / f"gold_base_{year}.htm"),
           ("Gold Grid V3.70, rapport de référence (3/0)", RESULTS / "external" / f"grid_v370_{year}_InpAutoLotsValue3_InpDDMode0.htm"),
           ("Gold Grid X V4.1, même valeur (3/0)", RESULTS / "external" / f"grid_x41_{year}_InpAutoLotsValue3_InpDDMode0.htm")]
    if year == "2024":  # the plan tests Gold EA on 2024 only, with the OHLC M1 model; 0.1/1.5/30 is the setting saved in the terminal
        out.append(("Gold EA, réglage enregistré (modèle 1)", RESULTS / "external" / "grid_gold_2024_InitialLotSize0p1_SteppedLotMultiplier1p5_MaxFloatingLossPercent30p0.htm"))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", default="2024")
    a = ap.parse_args()
    found = {}
    for label, path in robots(a.year):
        found[label] = behaviour(read_report(path)) if path.exists() else None
    (RESULTS / "gold").mkdir(parents=True, exist_ok=True)
    (RESULTS / "gold" / f"behaviour_{a.year}.json").write_text(json.dumps({"year": a.year, "observed": found, "unknown": UNKNOWN}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    labels = list(found)
    print(f"Comportement observé, {a.year} (rapports MT5). Résultat brut sans interprétation ; algorithmes inconnus : {' ; '.join(UNKNOWN)}.\n")
    print("| |" + "|".join(labels) + "|\n|---|" + "---|" * len(labels))

    def line(title: str, get) -> None:
        print(f"| {title} |" + "|".join("non disponible" if found[x] is None else str(get(found[x])) for x in labels) + "|")

    line("Entrées", lambda b: b["frequency"]["entries"])
    line("Entrées par mois actif", lambda b: b["frequency"]["entries_per_active_month"])
    line("Jours avec entrée", lambda b: b["frequency"]["active_days"])
    line("Série : entrées, médiane / max", lambda b: f"{b['clustering']['entries_per_cluster_median']} / {b['clustering']['entries_per_cluster_max']}")
    line("Entrées à moins de 60 min dans le même sens", lambda b: b["clustering"]["share_entries_within_60_min_same_side"])
    line("Lot d'entrée min / médian / max", lambda b: f"{b['lots']['min']} / {b['lots']['median']} / {b['lots']['max']}")
    line("Lots ouverts au maximum", lambda b: b["lots"]["max_open"])
    line("Pire trade", lambda b: b["extremes"]["worst_trade"])
    line("Pire série", lambda b: b["extremes"]["worst_cluster_net"])
    line("Jours de perte (clôtures)", lambda b: b["extremes"]["losing_days"])
    line("Pire jour", lambda b: f"{b['extremes']['worst_day']} : {b['extremes']['worst_day_net']}")
    line("Pire mois", lambda b: f"{b['extremes']['worst_month']} : {b['extremes']['worst_month_net']}")
    for key, title in CLOSE_LABELS.items():
        line(f"Clôtures : {title}", lambda b, k=key: b["closes"][k])


if __name__ == "__main__":
    main()
