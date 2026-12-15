"""EXP-0016: calibration of four selection gates on SYNTHETIC worlds (see PROTOCOL.md, committed before this file).

Reads no market data and opens no network connection. Usage, from quant/:
    PYTHONPATH=src python frontier/calibration_2026-12/calibrate.py speed   # timing only, prints no rate
    PYTHONPATH=src python frontier/calibration_2026-12/calibrate.py run     # 26 cells, 1,000 worlds each
"""

from __future__ import annotations

import os

for _v in ("VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import csv
import gzip
import hashlib
import json
import math
import sys
import time
from itertools import combinations
from multiprocessing import get_context
from pathlib import Path

import numpy as np

from ai_trader_optimizer.frontier import stats

HERE = Path(__file__).resolve().parent
SEED, T, YEAR = 20261215, 1260, 252
FAMILIES = [30] + [29] * 12
M = sum(FAMILIES)
FAM = np.repeat(np.arange(len(FAMILIES)), FAMILIES)
SCENARIOS = ["S1", "S2", "S3", "S4", "S5", "S6"]
EDGES = [0.0, 1.0, 1.5, 2.0, 3.0]
WORLDS, BUDGET_S = 1000, 6 * 3600
MIN_T, MIN_DSR, MAX_PBO, RC_LEVEL, N_BOOT, BLOCK, SPLITS = 2.5, 0.90, 0.05, 0.05, 500, 10.0, 16
GATES = ["G0", "G1", "G2", "G3"]
COSTS = {"S3", "S4", "S5"}
COMBOS = np.zeros((math.comb(SPLITS, SPLITS // 2), SPLITS))
for _i, _c in enumerate(combinations(range(SPLITS), SPLITS // 2)):
    COMBOS[_i, list(_c)] = 1.0


# ---------------------------------------------------------------- worlds
def true_sharpes(scen: str, edge: float, rng: np.random.Generator) -> np.ndarray:
    """Annualised NET Sharpe of every trial: never positive in a null world."""
    if scen in COSTS:
        out = -rng.exponential(0.9, len(FAMILIES))[FAM] * rng.uniform(0.5, 1.5, M)
    else:
        out = np.zeros(M)
    if edge > 0:
        out[FAM == 0] = edge * (1.0 - np.arange(FAMILIES[0]) / FAMILIES[0])
    return out


def _mix(draw, rho_family: float, rho_common: float = 0.0) -> np.ndarray:
    """Unit-variance innovations with the given correlation inside a family (the common part is included in it)."""
    x = math.sqrt(1.0 - rho_family) * draw((T, M))
    if rho_family > rho_common:
        x += math.sqrt(rho_family - rho_common) * draw((T, len(FAMILIES)))[:, FAM]
    if rho_common > 0:
        x += math.sqrt(rho_common) * draw((T, 1))
    return x


def world(scen: str, edge: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """(T, M) daily returns of theoretical variance 1, and the true annualised Sharpe ratios."""
    sr = true_sharpes(scen, edge, rng)
    mu = sr / math.sqrt(YEAR)

    def student(size):
        return rng.standard_t(4, size) / math.sqrt(2.0)

    if scen == "S1":
        return _mix(rng.standard_normal, 0.0) + mu, sr
    if scen in ("S2", "S3"):
        return _mix(rng.standard_normal, 0.6) + mu, sr
    if scen == "S4":
        jump, q, p = 6.0, 0.01, 0.4
        extra = jump ** 2 * q * (1 - q)
        base = 0.6 * (1 + extra) - extra  # so that the shock INCLUDED, the correlation inside a family is 0.6
        hit = (rng.random((T, len(FAMILIES))) < q)[:, FAM]
        x = (_mix(student, base) - jump * (hit - q)) / math.sqrt(1 + extra)
        active = (rng.random((T, len(FAMILIES))) < p)[:, FAM]
        scale = np.sqrt(np.maximum(1 - mu ** 2 * (1 / p - 1), 0.0) / p)  # an extreme cost leaves no noise (deviation 1)
        return active * (scale * x + mu / p), sr
    if scen == "S5":
        phi_h, sd_h, phi = 0.97, 0.1, 0.1
        var_h = sd_h ** 2 / (1 - phi_h ** 2)
        eta, h = rng.standard_normal(T), np.empty(T)
        h[0] = math.sqrt(var_h) * eta[0]
        for t in range(1, T):
            h[t] = phi_h * h[t - 1] + sd_h * eta[t]
        e = _mix(student, 0.6, 0.2) * np.exp(h - var_h)[:, None]
        for t in range(1, T):
            e[t] = phi * e[t - 1] + math.sqrt(1 - phi ** 2) * e[t]
        return e + mu, sr
    if scen == "S6":  # witness: steady gains, rare crash shared by the family, zero expectation
        q, share = 1 / 1500, 0.97
        size = math.sqrt(share / (q * (1 - q)))
        crash = (rng.random((T, len(FAMILIES))) < q)[:, FAM]
        return math.sqrt(1 - share) * _mix(rng.standard_normal, 0.6) - size * (crash - q), sr
    raise ValueError(scen)


# ---------------------------------------------------------------- gates
def nw_all(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Newey-West t and standard error of every column; same formula as stats.nw_tstat."""
    n = len(x)
    e = x - x.mean(axis=0)
    lags = int(math.floor(4.0 * (n / 100.0) ** (2.0 / 9.0)))
    v = np.einsum("ij,ij->j", e, e) / n
    for k in range(1, lags + 1):
        v += 2.0 * (1.0 - k / (lags + 1.0)) * np.einsum("ij,ij->j", e[k:], e[:-k]) / n
    se = np.sqrt(np.where(v > 0, v, np.inf) / n)
    return x.mean(axis=0) / se, se


def sharpes(x: np.ndarray) -> np.ndarray:
    return x.mean(axis=0) / x.std(axis=0, ddof=1)


def pbo(x: np.ndarray) -> float:
    """CSCV (Bailey, Borwein, López de Prado, Zhu, algorithm 2.3) with the Sharpe ratio; trailing days that do not fill a block are dropped."""
    size = len(x) // SPLITS
    blocks = x[: size * SPLITS].reshape(SPLITS, size, -1)
    s1, s2 = blocks.sum(axis=1), (blocks ** 2).sum(axis=1)
    n, low = size * SPLITS // 2, 0

    def sr(a, b):
        mean = a / n
        return mean / np.sqrt((b - n * mean ** 2) / (n - 1))

    for part in np.array_split(COMBOS, 6):
        a, b = part @ s1, part @ s2
        inside, outside = sr(a, b), sr(s1.sum(axis=0) - a, s2.sum(axis=0) - b)
        rows = np.arange(len(part))
        chosen = outside[rows, inside.argmax(axis=1)]
        rank = (outside <= chosen[:, None]).sum(axis=1)
        low += int((rank / (x.shape[1] + 1) <= 0.5).sum())
    return low / len(COMBOS)


def rc_pvalues(x: np.ndarray, t: np.ndarray, se: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Studentised Reality Check: for each trial, share of bootstrap maxima of the centred t at or above its t."""
    idx = stats.stationary_bootstrap_indices(len(x), N_BOOT, BLOCK, rng)
    w = np.zeros((N_BOOT, len(x)))
    np.add.at(w, (np.arange(N_BOOT)[:, None], idx), 1.0)
    worst = np.sort(((w @ x / len(x) - x.mean(axis=0)) / se).max(axis=1))
    return 1.0 - np.searchsorted(worst, t, side="left") / N_BOOT


def dsr(x: np.ndarray, cols: np.ndarray, var_sr: float) -> np.ndarray:
    return np.array([stats.deflated_sharpe(x[:, k], var_sr, x.shape[1]) for k in cols])


def gates(x: np.ndarray, rng: np.random.Generator) -> dict[str, np.ndarray]:
    """Indices of the trials accepted by each gate."""
    t, se = nw_all(x)
    sr = sharpes(x)
    strong = np.flatnonzero(t >= MIN_T)
    best = int(sr.argmax())
    p = rc_pvalues(x, t, se, rng)
    return {"G0": strong[dsr(x, strong, float(sr.var(ddof=1))) >= MIN_DSR],
            "G1": strong[dsr(x, strong, 1.0 / len(x)) >= MIN_DSR],
            "G2": np.array([best]) if t[best] >= MIN_T and pbo(x) <= MAX_PBO else np.array([], dtype=int),
            "G3": strong[p[strong] <= RC_LEVEL]}


# ---------------------------------------------------------------- campaign
def one(job: tuple[int, int, int]) -> dict:
    si, ei, k = job
    rng = np.random.default_rng(np.random.SeedSequence([SEED, si, ei, k]))
    x, true = world(SCENARIOS[si], EDGES[ei], rng)
    if not np.isfinite(x).all():
        raise ValueError(f"monde non fini : {job}")
    sr = sharpes(x) * math.sqrt(YEAR)
    row = {"scenario": SCENARIOS[si], "edge": EDGES[ei], "world": k, "max_sharpe": round(float(sr.max()), 4)}
    for g, ok in gates(x, rng).items():
        good = ok[true[ok] > 0]
        row[f"{g}_true"], row[f"{g}_null"] = len(good), len(ok) - len(good)
        top = int(ok[sr[ok].argmax()]) if len(ok) else -1
        row[f"{g}_top_true_sr"] = round(float(true[top]), 4) if len(ok) else ""
        row[f"{g}_top_obs_sr"] = round(float(sr[top]), 4) if len(ok) else ""
    return row


def wilson(k: int, n: int, z: float = 1.959964) -> list[float]:
    p, d = k / n, 1 + z * z / n
    mid, half = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, mid - half), 4), round(min(1.0, mid + half), 4)]


def summarise(rows: list[dict], complete: bool, seconds: float) -> dict:
    cells = {}
    for s in SCENARIOS:
        for e in EDGES:
            sub = [r for r in rows if r["scenario"] == s and r["edge"] == e]
            if not sub:
                continue
            for g in GATES:
                hit = sum(r[f"{g}_true"] > 0 for r in sub)
                false = sum(r[f"{g}_null"] > 0 for r in sub)
                tops = [r for r in sub if r[f"{g}_top_true_sr"] != ""]
                cells[f"{s}|{e:g}|{g}"] = {
                    "worlds": len(sub), "detect": hit / len(sub), "detect_ci": wilson(hit, len(sub)),
                    "false": false / len(sub), "false_ci": wilson(false, len(sub)),
                    "top_true_sr": round(float(np.mean([r[f"{g}_top_true_sr"] for r in tops])), 3) if tops else None,
                    "top_obs_sr": round(float(np.mean([r[f"{g}_top_obs_sr"] for r in tops])), 3) if tops else None}
    verdict = {}
    if complete:
        for g in GATES:
            f = {s: cells[f"{s}|0|{g}"] for s in SCENARIOS[:5]}
            d = {s: cells[f"{s}|2|{g}"] for s in SCENARIOS[:5]}
            verdict[g] = {"success": all(c["false"] <= 0.05 for c in f.values()) and all(c["detect"] >= 0.5 for c in d.values()),
                          "worst_false": max(c["false"] for c in f.values()), "min_detect_at_2": min(c["detect"] for c in d.values()),
                          "borderline": [f"faux {s}" for s, c in f.items() if c["false_ci"][0] <= 0.05 <= c["false_ci"][1]]
                          + [f"détection {s}" for s, c in d.items() if c["detect_ci"][0] <= 0.5 <= c["detect_ci"][1]]}
    return {"experiment": "EXP-0016", "complete": complete, "seconds": round(seconds), "seed": SEED, "worlds_per_cell": WORLDS,
            "code_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16],
            "stats_sha256": hashlib.sha256(Path(stats.__file__).read_bytes()).hexdigest()[:16],
            "numpy": np.__version__, "verdict": verdict, "cells": cells}


def jobs() -> list[tuple[int, int, int]]:
    cells = [(si, ei) for si in range(5) for ei in range(len(EDGES))] + [(5, 0)]
    return [(si, ei, k) for k in range(WORLDS) for si, ei in cells]


def main(argv: list[str]) -> int:
    if argv == ["speed"]:
        start = time.time()
        for si in range(6):
            one((si, 0, 10 ** 6))  # a world outside the campaign; nothing about its outcome is printed
        per = (time.time() - start) / 6
        print(f"{per:.2f} s par monde ; environ {per * len(jobs()) / 8 / 60:.0f} min sur 8 processus")
        return 0
    if argv != ["run"]:
        print(__doc__)
        return 2
    out = HERE / "results"
    if (out / "summary.json").exists():
        raise SystemExit("un passage est déjà publié : il ne se réécrit pas")
    out.mkdir(exist_ok=True)
    start, rows, todo = time.time(), [], jobs()
    with get_context("spawn").Pool(8) as pool:
        for r in pool.imap(one, todo, chunksize=26):
            rows.append(r)
            if time.time() - start > BUDGET_S:
                pool.terminate()
                break
    complete = len(rows) == len(todo)
    with gzip.open(out / "worlds.csv.gz", "wt", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    res = summarise(rows, complete, time.time() - start)
    (out / "summary.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("terminé" if complete else "INCOMPLET", len(rows), "mondes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
