#!/usr/bin/env python3
"""What three closed robots visibly did, basket by basket, from their MT5 reports. Observations only: their code is not
read, and a pattern here says what happened, never why the robot did it.

    cd quant && .venv/bin/python -W ignore ../mt5/analyse_commercial.py

A basket is everything open on one side between two returns to flat. Development years only, plus the 2026 reference report
of V3.70, whose collapse was already known before the plan: it describes an extreme loss and sets no parameter.
"""

from __future__ import annotations

import json
import statistics
from collections import defaultdict
from pathlib import Path

from behaviour import close_reason, read_report

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
EXTERNAL = RESULTS / "external"
FIXTURE = HERE.parent / "quant" / "tests" / "fixtures" / "mt5" / "Gold_Grid_V370_MT5_Baseline_2026.html"
EPS = 1e-9
DEPTHS = (("1", 1, 1), ("2-3", 2, 3), ("4-6", 4, 6), ("7+", 7, 10_000))
GOLD = "grid_gold_2024_InitialLotSize{}_SteppedLotMultiplier{}_MaxFloatingLossPercent{}.htm"
ROBOTS = [("ATO Gold EA v0.1.0, 2023", RESULTS / "gold" / "v0.1.0" / "gold_base_2023.htm"),
          ("ATO Gold EA v0.1.0, 2024", RESULTS / "gold" / "v0.1.0" / "gold_base_2024.htm"),
          ("V3.70 (3/0), 2023", EXTERNAL / "grid_v370_2023_InpAutoLotsValue3_InpDDMode0.htm"),
          ("V3.70 (3/0), 2024", EXTERNAL / "grid_v370_2024_InpAutoLotsValue3_InpDDMode0.htm"),
          ("V3.70 (6/6), 2024", EXTERNAL / "grid_v370_2024_InpAutoLotsValue6_InpDDMode6.htm"),
          ("X V4.1 (3/0), 2023", EXTERNAL / "grid_x41_2023_InpAutoLotsValue3_InpDDMode0.htm"),
          ("X V4.1 (3/0), 2024", EXTERNAL / "grid_x41_2024_InpAutoLotsValue3_InpDDMode0.htm"),
          ("Gold EA (0,1/1,0/30), 2024", EXTERNAL / GOLD.format("0p1", "1p0", "30p0")),
          ("Gold EA (0,1/1,5/30), 2024", EXTERNAL / GOLD.format("0p1", "1p5", "30p0")),
          ("V3.70 de référence, 2026, déjà connu", FIXTURE)]


def baskets(deals: list) -> list[dict]:
    """One record per basket. Both sides are followed independently, since hedged positions are possible on this account."""
    out = []
    current: dict[int, dict | None] = {1: None, -1: None}
    open_lots = {1: 0.0, -1: 0.0}
    for d in sorted((x for x in deals if x.kind in ("buy", "sell")), key=lambda x: (x.time, x.seq)):
        buy = d.kind == "buy"
        if d.direction in ("in", "inout"):
            side = 1 if buy else -1
            if current[side] is None:
                current[side] = {"side": side, "entries": [], "exits": [], "net": 0.0}
                out.append(current[side])
            current[side]["entries"].append(d)
            current[side]["net"] += d.net
            open_lots[side] += d.volume
        if d.direction in ("out", "inout"):
            side = -1 if buy else 1
            basket = current[side]
            if basket is None:
                continue
            basket["exits"].append(d)
            basket["net"] += d.net
            open_lots[side] = max(0.0, open_lots[side] - d.volume)
            if open_lots[side] <= EPS:
                current[side] = None
                open_lots[side] = 0.0
    return out


def describe(b: dict) -> dict:
    """Prices in $ per ounce. Adverse: how far price had moved against the first entry when the last entry was taken."""
    entries, exits, side = b["entries"], b["exits"], b["side"]
    lots = sum(e.volume for e in entries)
    average = sum(e.volume * e.price for e in entries) / lots
    out_lots = sum(e.volume for e in exits)
    exit_price = sum(e.volume * e.price for e in exits) / out_lots if out_lots else None
    steps = [(entries[i].price - entries[i + 1].price) * side for i in range(len(entries) - 1)]
    ratios = [entries[i + 1].volume / entries[i].volume for i in range(len(entries) - 1)]
    return {"side": "buy" if side > 0 else "sell", "open": entries[0].time.isoformat()[:16], "close": exits[-1].time.isoformat()[:16] if exits else None,
            "hours": round((exits[-1].time - entries[0].time).total_seconds() / 3600.0, 2) if exits else None, "depth": len(entries), "lots": round(lots, 2),
            "first_lot": entries[0].volume, "last_lot": entries[-1].volume, "steps": steps, "ratios": ratios, "net": round(b["net"], 2),
            "adverse": round((entries[0].price - entries[-1].price) * side, 2),
            "captured_from_average": round((exit_price - average) * side, 2) if exit_price is not None else None,
            "same_instant_exit": len({e.time for e in exits}) == 1, "open_hour": entries[0].time.hour, "reasons": sorted({close_reason(e.comment) for e in exits})}


def median(values: list[float]) -> float | None:
    return round(statistics.median(values), 2) if values else None


def analyse(deals: list) -> dict:
    rows = [describe(b) for b in baskets(deals)]
    done = [r for r in rows if r["close"]]
    total = sum(r["net"] for r in done)
    by_side, by_depth, by_hour, by_month = defaultdict(list), {}, defaultdict(float), defaultdict(float)
    for r in done:
        by_side[r["side"]].append(r["net"])
        by_hour[r["open_hour"]] += r["net"]
        by_month[r["close"][:7]] += r["net"]
    for label, low, high in DEPTHS:
        chosen = [r for r in done if low <= r["depth"] <= high]
        by_depth[label] = {"baskets": len(chosen), "net": round(sum(r["net"] for r in chosen), 2), "losers": sum(r["net"] < 0 for r in chosen),
                           "median_hours": median([r["hours"] for r in chosen]), "median_adverse": median([r["adverse"] for r in chosen]), "worst": round(min((r["net"] for r in chosen), default=0.0), 2)}
    steps = [s for r in done for s in r["steps"]]
    ratios = [x for r in done for x in r["ratios"]]
    worst = sorted(done, key=lambda r: r["net"])[:3]
    months = sorted(by_month.values())
    return {"baskets": len(done), "net": round(total, 2), "winners_pct": round(100.0 * sum(r["net"] > 0 for r in done) / max(1, len(done)), 1),
            "side": {k: {"baskets": len(v), "net": round(sum(v), 2), "losers": sum(x < 0 for x in v)} for k, v in sorted(by_side.items())},
            "depth": by_depth, "median_hours": median([r["hours"] for r in done]), "median_captured": median([r["captured_from_average"] for r in done if r["captured_from_average"] is not None]),
            "share_adding_against": round(sum(s > 0 for s in steps) / len(steps), 3) if steps else None, "median_step": median(steps),
            "ratio_median": median(ratios), "ratio_max": round(max(ratios), 2) if ratios else None, "same_instant_exit_pct": round(100.0 * sum(r["same_instant_exit"] for r in done) / max(1, len(done)), 1),
            "worst": [{k: r[k] for k in ("side", "open", "close", "hours", "depth", "lots", "adverse", "net", "reasons")} for r in worst],
            "worst_share_of_gains": round(-worst[0]["net"] / max(1e-9, sum(r["net"] for r in done if r["net"] > 0)), 3) if worst else None,
            "best_hours": sorted(((round(v, 2), h) for h, v in by_hour.items()), reverse=True)[:4], "worst_hours": sorted((round(v, 2), h) for h, v in by_hour.items())[:4],
            "months_positive": f"{sum(x > 0 for x in months)}/{len(months)}"}


def main() -> None:
    found = {label: analyse(read_report(path)) for label, path in ROBOTS if path.exists()}
    missing = [label for label, path in ROBOTS if not path.exists()]
    (RESULTS / "gold" / "commercial_analysis.json").write_text(json.dumps({"observed": found, "missing": missing}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for label, a in found.items():
        print(f"\n=== {label} : {a['baskets']} paniers, net {a['net']}, gagnants {a['winners_pct']} %, mois positifs {a['months_positive']}")
        print(f"  côté {a['side']}")
        print(f"  durée médiane {a['median_hours']} h ; gain médian depuis le prix moyen {a['median_captured']} $ ; ajouts contre le prix {a['share_adding_against']}, pas médian {a['median_step']} $ ; ratio de lots médian {a['ratio_median']}, max {a['ratio_max']} ; sortie en un instant {a['same_instant_exit_pct']} %")
        for k, v in a["depth"].items():
            print(f"  profondeur {k} : {v}")
        print(f"  pire panier / gains : {a['worst_share_of_gains']}")
        for w in a["worst"]:
            print(f"    {w}")
        print(f"  meilleures heures {a['best_hours']} ; pires {a['worst_hours']}")
    if missing:
        print("\nAbsents :", missing)


if __name__ == "__main__":
    main()
