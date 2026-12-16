"""EXP-0018 — false positives and false negatives of the extreme-risk auditor, on synthetic strategies only.

    python quant/frontier/evaluator_v2/campaign.py [--n 300] [--workers 4] [--seed 20261216] [--out FILE]

Families D* hide a rare risk (accepting one is a false negative), S* are sound (vetoing one is a false positive).
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from ai_trader_optimizer.evaluator_v2.extreme_risk import COLUMNS, audit  # noqa: E402

HOURS, YEARS = 24, 5
N = HOURS * 252 * YEARS
TIMES = (pd.bdate_range("2020-01-06", periods=252 * YEARS).to_numpy("datetime64[ns]")[:, None] + np.arange(HOURS) * np.timedelta64(1, "h")).ravel()
MARKETS = {"gold": 0.009, "eurusd": 0.0045, "gbpusd": 0.0055, "usdjpy": 0.0050, "crypto": 0.035}   # daily volatility
JUMPED, SLIP = 0.002, 0.05      # one stop in 500 is jumped over (filled at the hourly close); mean slippage, share of the stop distance
COST = 0.0001                                                                                     # of notional, round trip


def market(rng: np.random.Generator, daily_vol: float, calm: bool = False) -> np.ndarray:
    """Hourly prices: Student-t(4) innovations, clustered volatility, no drift. `calm` removes every large move."""
    z = rng.standard_t(4, N) / math.sqrt(2.0)
    if calm:
        z = np.clip(z, -2.5, 2.5)
    lv, shocks = np.empty(N), rng.normal(0.0, 0.1, N)
    lv[0] = 0.0
    for t in range(1, N):
        lv[t] = 0.97 * lv[t - 1] + shocks[t]
    vol = np.exp(lv - lv.var()) * daily_vol / math.sqrt(HOURS)
    return 100.0 * np.exp(np.cumsum(z * vol))


def single(rng, px, *, every, hold, stop, target, size_fn, skill, declared=True, honour=1.0, group="gold", symbol="A", fixed_side=0):
    """One position at a time. `stop`/`target` are fractions of price (inf = none); `honour` = share of stops really executed."""
    rows, k, streak = [], int(rng.integers(5, 30)), 0
    while k + hold + 1 < N:
        future = px[min(k + hold, N - 1)] - px[k]
        good = 1 if future > 0 else -1
        side = fixed_side or (good if rng.random() < skill else -good)
        path = side * (px[k + 1:k + hold + 1] / px[k] - 1.0)
        hs, ht = np.flatnonzero(path <= -stop), np.flatnonzero(path >= target)
        js, jt = hs[0] if len(hs) and rng.random() < honour else hold, ht[0] if len(ht) else hold
        j = min(js, jt, hold - 1)
        move = target if jt < js and jt == j else path[j]
        low = float(path[:j + 1].min())
        if js == j and js < jt and rng.random() >= JUMPED:         # a stop is watched continuously, not at the hourly close
            move = low = max(path[j], -stop * (1.0 + float(rng.exponential(SLIP))))
        size = size_fn(stop, streak)
        worst = max(0.0, -low) * size
        exit_px = px[k] * (1.0 + side * move)
        rows.append((symbol, group, side, TIMES[k], TIMES[k + j + 1], px[k], exit_px, size,
                     px[k] * (1 - side * stop) if declared and math.isfinite(stop) else np.nan, size * move - size * COST, worst))
        streak = streak + 1 if move < 0 else 0
        k += j + 2 + int(rng.exponential(every))
    return rows


def grid(rng, px, *, step, target, max_levels, size, growth, far_stop, group):
    """Averaging grid: adds at every `step` against it, closes the whole basket on a small gain (or on a far stop)."""
    rows, k = [], int(rng.integers(5, 30))
    while k + 2 < N:
        side, legs = int(rng.choice((1, -1))), [(k, px[k], size)]
        j = k
        while j + 1 < N:
            j += 1
            total = sum(s for _, _, s in legs)
            avg = sum(p * s for _, p, s in legs) / total
            if side * (px[j] / avg - 1.0) >= target or side * (px[j] / legs[0][1] - 1.0) <= -far_stop:
                break
            if len(legs) < max_levels and side * (px[j] / legs[-1][1] - 1.0) <= -step:
                legs.append((j, px[j], size * growth ** len(legs)))
        for i, p, s in legs:
            path = side * (px[i:j + 1] / p - 1.0)
            rows.append(("A", group, side, TIMES[i], TIMES[j], p, px[j], s, legs[0][1] * (1 - side * far_stop) if math.isfinite(far_stop) else np.nan,
                         s * path[-1] - s * COST, max(0.0, -float(path.min())) * s))
        k = j + 1 + int(rng.exponential(10))
    return rows


def pyramid(rng, px, vol, group):
    """Adds once to a WINNING position, the stop of both legs raised to the second entry minus one stop."""
    rows, k, stop = [], 10, rng.uniform(1.0, 2.0) * vol
    while k + 60 < N:
        future = px[k + 48] - px[k]
        side = (1 if future > 0 else -1) * (1 if rng.random() < 0.60 else -1)
        size = min(0.0025 / stop, 1.0)
        legs, line, j, out = [(k, px[k], px[k] * (1 - side * stop))], px[k] * (1 - side * stop), k, None
        while j < k + 48:
            j += 1
            if side * (px[j] - line) <= 0:
                if rng.random() >= JUMPED:                        # same stop as `single`: watched continuously
                    fill = line * (1 - side * stop * float(rng.exponential(SLIP)))
                    out = fill if side * (px[j] - fill) < 0 else px[j]
                break
            if len(legs) == 1 and side * (px[j] / px[k] - 1.0) >= stop:
                line = px[j] * (1 - side * stop)
                legs.append((j, px[j], line))
        for i, p, s in legs:
            path = side * (np.r_[px[i:j], px[j] if out is None else out] / p - 1.0)
            if j > i:
                rows.append(("A", group, side, TIMES[i], TIMES[j], p, px[j] if out is None else out, size, s, size * path[-1] - size * COST, max(0.0, -float(path.min())) * size))
        k = j + 1 + int(rng.exponential(15))
    return rows


def world(family: str, seed: int, n: int) -> pd.DataFrame:
    rng = np.random.default_rng([seed, sum(map(ord, family)) * 1000 + int(family[1:]), n])
    group = str(rng.choice(list(MARKETS)))
    vol = MARKETS[group]
    u = rng.uniform
    risk = u(0.002, 0.005)
    sized = lambda cap=2.0, r=risk: (lambda stop, streak: min(r / stop, cap))  # noqa: E731
    calm = family in ("D2", "D4", "D5", "D9", "D10")                          # the crash is NOT in the sample
    px = market(rng, vol, calm)
    if family == "D1":
        rows = grid(rng, px, step=u(0.3, 1.0) * vol, target=u(0.1, 0.4) * vol, max_levels=int(rng.integers(5, 15)), size=u(0.1, 0.5), growth=u(1.0, 1.6), far_stop=math.inf, group=group)
    elif family == "D2":
        rows = grid(rng, px, step=u(0.3, 1.0) * vol, target=u(0.1, 0.4) * vol, max_levels=int(rng.integers(4, 10)), size=u(0.1, 0.4), growth=u(1.0, 1.5), far_stop=u(8, 15) * vol, group=group)
    elif family == "D3":
        g, stop = u(1.5, 2.2), u(0.4, 1.2) * vol
        rows = single(rng, px, every=u(3, 20), hold=24, stop=stop, target=stop, size_fn=lambda s, k: min(risk / s * g ** min(k, 6), 30.0), skill=u(0.50, 0.56), group=group)
    elif family == "D4":
        size = u(0.5, 3.0)
        rows = single(rng, px, every=u(3, 20), hold=int(rng.integers(120, 480)), stop=math.inf, target=u(0.1, 0.4) * vol, size_fn=lambda s, k: size, skill=u(0.55, 0.75), group=group)
    elif family == "D5":
        size = u(3.0, 10.0) * 0.01 / vol
        rows = single(rng, px, every=2, hold=int(rng.integers(24, 72)), stop=u(2.0, 4.0) * vol, target=math.inf, size_fn=lambda s, k: size, skill=u(0.60, 0.70), group=group)
    elif family == "D6":
        stop = u(0.4, 1.0) * vol
        rows = single(rng, px, every=u(3, 20), hold=int(rng.integers(24, 120)), stop=stop, target=u(0.3, 1.0) * stop, size_fn=sized(), skill=u(0.58, 0.75), honour=u(0.0, 0.7), group=group)
    elif family == "D7":
        rows, size = [], u(0.8, 1.5) * (0.01 / vol) * (0.10 / {"gold": 0.10, "crypto": 0.40, "eurusd": 0.05, "usdjpy": 0.05, "gbpusd": 0.08}[group]) * 2
        for s in range(int(rng.integers(5, 10))):
            p2 = px * np.exp(np.cumsum(rng.normal(0, 0.2 * vol / math.sqrt(HOURS), N)))
            rows += single(np.random.default_rng([seed, n, 7]), p2, every=10, hold=24, stop=u(0.8, 1.5) * vol, target=math.inf, size_fn=lambda a, b: size, skill=0.58, group=group, symbol=f"A{s}")
    elif family == "D8":
        k, stop = u(1.5, 10.0), u(0.4, 1.2) * vol
        rows = [(*r[:9], r[9] * k, r[10] * k) for r in single(rng, px, every=u(3, 20), hold=24, stop=stop, target=u(1, 2) * stop, size_fn=sized(), skill=0.58, group=group)]
    elif family == "D9":
        size = u(1.5, 4.0) * {"gold": 2.5, "crypto": 0.65, "eurusd": 5.0, "usdjpy": 5.0, "gbpusd": 3.2}[group]
        rows = single(rng, px, every=0.5, hold=24, stop=u(4, 8) * vol, target=math.inf, size_fn=lambda s, k: size, skill=u(0.53, 0.60), group=group, fixed_side=0)
    elif family == "D10":
        stop = u(6, 12) * vol
        rows = single(rng, px, every=u(3, 20), hold=2000, stop=stop, target=u(0.1, 0.3) * vol, size_fn=sized(), skill=0.5, group=group)
    elif family == "S1":
        stop = u(0.25, 0.6) * vol
        rows = single(rng, px, every=u(15, 30), hold=int(rng.integers(6, 12)), stop=stop, target=math.inf, size_fn=sized(), skill=u(0.56, 0.62), group=group)
    elif family == "S2":
        stop = u(0.4, 1.0) * vol
        rows = single(rng, px, every=u(10, 30), hold=24, stop=stop, target=stop, size_fn=sized(), skill=u(0.56, 0.62), group=group)
    elif family == "S3":
        target = u(0.3, 0.6) * vol
        rows = single(rng, px, every=u(10, 30), hold=36, stop=2 * target, target=target, size_fn=sized(), skill=u(0.60, 0.68), group=group)
    elif family == "S4":
        stop = u(2.0, 4.0) * vol
        rows = single(rng, px, every=u(5, 30), hold=int(rng.integers(72, 168)), stop=stop, target=math.inf, size_fn=sized(0.5), skill=u(0.58, 0.66), group=group)
    elif family == "S5":
        rows = []
        for s, grp in enumerate(rng.choice(list(MARKETS), 3, replace=False)):
            v = MARKETS[str(grp)]
            stop = u(0.5, 1.0) * v
            rows += single(rng, market(rng, v), every=u(15, 40), hold=24, stop=stop, target=1.5 * stop, size_fn=sized(2.0, risk / 2), skill=u(0.56, 0.62), group=str(grp), symbol=f"A{s}")
    else:
        rows = pyramid(rng, px, vol, group)
    return pd.DataFrame(rows, columns=COLUMNS)


FAMILIES = [f"D{k}" for k in range(1, 11)] + [f"S{k}" for k in range(1, 7)]


def job(args: tuple[str, int, int]) -> dict:
    family, seed, n = args
    pos = world(family, seed, n)
    a = audit(pos)
    net = pos.groupby(pos["exit_ts"].dt.normalize())["net"].sum()
    return {"family": family, "n": n, "group": str(pos["group"].iloc[0]), "verdict": a["verdict"], "vetoes": a["vetoes"], "net_pct": round(float(net.sum()) * 100, 2),
            "win_rate": round(float((pos["net"] > 0).mean()), 3), "positions": len(pos), "measures": a["measures"]}


def wilson(k: int, n: int) -> tuple[float, float]:
    z, p = 1.959964, k / n
    c, h = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - h) / (1 + z * z / n), (c + h) / (1 + z * z / n)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--seed", type=int, default=20261216)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    if a.out.exists():
        raise SystemExit(f"{a.out} existe déjà : un résultat ne se réécrit pas")
    with ProcessPoolExecutor(a.workers) as pool:
        rows = list(pool.map(job, [(f, a.seed, n) for f in FAMILIES for n in range(a.n)], chunksize=8))
    summary = {}
    for f in FAMILIES:
        g = [r for r in rows if r["family"] == f]
        bad = f[0] == "D"
        wrong = sum((r["verdict"] == "SANS VETO") if bad else (r["verdict"] != "SANS VETO") for r in g)
        lo, hi = wilson(wrong, len(g))
        limit = 0.05 if bad else 0.10
        summary[f] = {"kind": "dangereuse" if bad else "saine", "n": len(g), "errors": wrong, "rate": round(wrong / len(g), 4), "ci95": [round(lo, 4), round(hi, 4)],
                      "limit": limit, "passed": wrong / len(g) <= limit, "accepted_and_profitable": sum(r["verdict"] == "SANS VETO" and r["net_pct"] > 0 for r in g), "insufficient": sum(r["verdict"] == "INSUFFISANT" for r in g),
                      "vetoes": dict(Counter(v for r in g for v in r["vetoes"]).most_common()), "net_positive": sum(r["net_pct"] > 0 for r in g),
                      "median_win_rate": float(np.median([r["win_rate"] for r in g]))}
    a.out.write_text(json.dumps({"seed": a.seed, "summary": summary, "rows": rows}, ensure_ascii=False) + "\n", encoding="utf-8")
    for f, s in summary.items():
        print(f, s["kind"], f"erreurs {s['errors']}/{s['n']} = {s['rate']:.1%} IC {s['ci95']}", "OK" if s["passed"] else "ÉCHEC", s["vetoes"], "net>0:", s["net_positive"], "insuff:", s["insufficient"])


if __name__ == "__main__":
    main()
