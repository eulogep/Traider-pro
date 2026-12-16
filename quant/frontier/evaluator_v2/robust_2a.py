"""EXP-0019 — block-based deflated test (see PROTOCOLE_2A_ROBUSTE.md). Synthetic data only.

    python quant/frontier/evaluator_v2/robust_2a.py select  --out FILE
    python quant/frontier/evaluator_v2/robust_2a.py confirm --blocks 60 --out FILE
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from ai_trader_optimizer.frontier import stats  # noqa: E402

T = 1260


def student_sf(t: float, dof: int) -> float:
    """P(Student > t), by Simpson integration on the angle (exact enough far in the tail: checked against tables)."""
    a = math.atan2(t, math.sqrt(dof))
    x = np.linspace(a, math.pi / 2, 4001)
    y = np.cos(x) ** (dof - 1)
    c = math.exp(math.lgamma((dof + 1) / 2) - math.lgamma(dof / 2)) / math.sqrt(math.pi)
    return c * float((y[0] + y[-1] + 4 * y[1:-1:2].sum() + 2 * y[2:-1:2].sum()) * (x[1] - x[0]) / 3)


def critical_t(blocks: int, n_trials: int, level: float = 0.90) -> float:
    """Smallest block t-statistic accepted: the gate is a threshold on t, found once by bisection."""
    g = stats.EULER_GAMMA
    bar = (1 - g) * stats.norm_ppf(1 - 1 / n_trials) + g * stats.norm_ppf(1 - 1 / (n_trials * math.e)) + stats.norm_ppf(level)
    p = 1.0 - stats.norm_cdf(bar)
    lo, hi = 0.0, 60.0
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if student_sf(mid, blocks - 1) > p else (lo, mid)
    return hi


def block_t(x: np.ndarray, blocks: int) -> np.ndarray:
    """t-statistics of the rows of `x` from `blocks` consecutive block means (the remainder of the days goes to the first blocks)."""
    edges = np.linspace(0, x.shape[1], blocks + 1).round().astype(int)
    m = np.add.reduceat(x, edges[:-1], axis=1) / np.diff(edges)
    sd = m.std(axis=1, ddof=1)
    return np.where(sd > 0, m.mean(axis=1) / np.where(sd > 0, sd, 1) * math.sqrt(blocks), 0.0)


def nw_t(x: np.ndarray) -> np.ndarray:
    """Row-wise version of stats.nw_tstat."""
    n = x.shape[1]
    e = x - x.mean(axis=1, keepdims=True)
    lags = int(math.floor(4.0 * (n / 100.0) ** (2.0 / 9.0)))
    v = (e * e).mean(axis=1)
    for k in range(1, lags + 1):
        v = v + 2 * (1 - k / (lags + 1)) * (e[:, k:] * e[:, :-k]).sum(axis=1) / n
    return np.where(v > 0, x.mean(axis=1) / np.sqrt(np.where(v > 0, v, 1) / n), 0.0)


def generate(kind: str, par: float, n: int, rng: np.random.Generator) -> np.ndarray:
    e = rng.standard_normal((n, T))
    if kind == "ar":
        for t in range(1, T):
            e[:, t] = par * e[:, t - 1] + math.sqrt(1 - par * par) * e[:, t]
    elif kind in ("regime_common", "regime_own"):
        k = 1 if kind == "regime_common" else n
        state = np.cumprod(np.where(rng.random((k, T)) < 1 - par, -1, 1), axis=1) * rng.choice((-1, 1), (k, 1))
        e = e + 2 / math.sqrt(252) * state
    elif kind == "break":
        e = e + 2 / math.sqrt(252) * np.where(np.arange(T) < T // 2, 1, -1) * rng.choice((-1, 1), (n, 1))
    elif kind == "costs":
        e = e - rng.exponential(0.9, (n, 1)) / math.sqrt(252) * (np.arange(n) > 0)[:, None]
    elif kind == "t3":
        e = rng.standard_t(3, (n, T)) / math.sqrt(3)
    elif kind == "sparse":
        e = e * (rng.random((n, T)) < par)
    return e


def job(a: tuple) -> np.ndarray:
    kind, par, n, sharpe, blocks, seed, w0, count = a
    out = np.zeros((len(blocks), 2), dtype=int)
    crit = [critical_t(b, n) for b in blocks]
    for w in range(w0, w0 + count):
        rng = np.random.default_rng([seed, w, n, int(sharpe * 10), int(par * 1000), sum(map(ord, kind))])
        x = generate(kind, par, n, rng)
        x[0] += sharpe / math.sqrt(252)
        ok = nw_t(x) >= 2.5
        for i, b in enumerate(blocks):
            hit = ok & (block_t(x, b) >= crit[i])
            out[i] += (int(hit.any()), int(hit[0]))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=("select", "confirm"))
    ap.add_argument("--blocks", type=int)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    if a.out.exists():
        raise SystemExit("un résultat ne se réécrit pas")
    if a.stage == "select":
        blocks, seed, worlds = (20, 60, 120), 5001, 1000
        cells = [("iid", 0, 378, 0), ("ar", .1, 378, 0), ("ar", .2, 378, 0), ("regime_common", .98, 378, 0), ("regime_own", .98, 378, 0),
                 ("costs", 0, 378, 0), ("t3", 0, 378, 0), ("iid", 0, 378, 2)]
    else:
        blocks, seed, worlds = (a.blocks,), 7001, 2000
        cells = [("regime_own", .95, 378, 0), ("regime_own", .99, 378, 0), ("regime_common", .99, 378, 0), ("ar", .15, 378, 0), ("regime_own", .98, 50, 0),
                 ("regime_own", .98, 1532, 0), ("sparse", .05, 378, 0), ("break", 0, 378, 0), ("iid", 0, 378, 2)]
    rows = []
    with ProcessPoolExecutor(a.workers) as pool:
        for kind, par, n, s in cells:
            parts = list(pool.map(job, [(kind, par, n, s, blocks, seed, w, 50) for w in range(0, worlds, 50)]))
            total = np.sum(parts, axis=0)
            for i, b in enumerate(blocks):
                k = int(total[i][1] if s else total[i][0])
                rows.append({"cell": kind, "par": par, "n": n, "sharpe": s, "blocks": b, "worlds": worlds, "hits": k, "rate": k / worlds})
                print(rows[-1], flush=True)
    a.out.write_text(json.dumps({"stage": a.stage, "seed": seed, "critical_t": {b: critical_t(b, 378) for b in blocks}, "rows": rows}, indent=1) + "\n")


if __name__ == "__main__":
    main()
