"""Frontier lab — one rule, ONE setting, several assets at once.

A portfolio trial applies the same configuration to every component dataset and averages their daily returns over
the assets that trade that day (each one sized at the normalised risk). It adds no freedom: nothing is tuned per
asset. Its result is recorded in the chained registry under the portfolio's own dataset name, so the trial count,
the Reality Check and the criteria D1-D8 of the protocol apply to it exactly as to a single asset.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from . import stats
from .data import REGISTRY_PATH, load
from .lab import (
    PLACEBO_DRAWS,
    SCREEN_BUDGET,
    LabError,
    check_same_hypothesis,
    code_hash,
    committed_hypothesis,
    measure_detail,
    results_dir,
    series_hash,
)
from .registry import Registry, canonical, trial_id
from .strategies import Ctx, grid

_ASSETS: list = []


def combine(parts: list[dict]) -> tuple[dict, pd.Series]:
    """Portfolio body and daily returns (stressed) from the per-asset details of one configuration."""
    daily = {s: pd.concat([p["daily"][s] for p in parts], axis=1).mean(axis=1, skipna=True).fillna(0.0).sort_index()
             for s in ("stressed", "nominal", "severe")}
    trades = pd.concat([p["trades"] for p in parts], ignore_index=True)
    body = {"intents": int(sum(p["body"]["intents"] for p in parts)), "metrics": stats.metrics(daily["stressed"], trades)}
    for s in ("nominal", "severe"):
        body[s] = {"net_pct": round(float(daily[s].sum()) * 100.0, 4), "t_nw": round(stats.nw_tstat(daily[s].to_numpy()), 3)}
    draws, actual = np.sum([p["draws"] for p in parts], axis=0), float(sum(p["actual_r"] for p in parts))
    body.update({k: round(float(sum(p["body"][k] for p in parts)), 4) for k in ("total_r", "all_long_r", "all_short_r", "drift_r")})
    body["placebo_pct"] = round(float((draws < actual).mean()) * 100.0, 2) if len(trades) else 0.0
    body["components"] = {p["dataset"]: {"net_pct": p["body"]["metrics"]["net_pct"], "t_nw": p["body"]["metrics"]["t_nw"],
                                         "trades": p["body"]["metrics"].get("trades", 0)} for p in parts}
    return body, daily["stressed"]


def _work(job: tuple[str, str, dict, str, str]) -> tuple[str, dict]:
    tid, fn, params, name, role = job
    parts = []
    for n, (bars, ctx) in enumerate(_ASSETS):
        parts.append({**measure_detail(ctx, bars, fn, params, seed=int(tid[:8], 16) + n), "dataset": bars.dataset})
    body, daily = combine(parts)
    daily.to_frame("ret").to_parquet(results_dir(name, role) / f"{tid}.parquet")
    return tid, {**body, "daily_sha256": series_hash(daily)}


def run_portfolio(path: Path, *, role: str = "dev", workers: int = 1, registry: Registry | None = None) -> list[dict]:
    """Every configuration of a committed portfolio hypothesis (it lists its component `datasets`)."""
    hyp = committed_hypothesis(path)
    if role != "dev":
        raise LabError("un portefeuille ne se mesure ici que sur DEV : les périodes scellées passent par un candidat gelé")
    reg = registry or Registry(REGISTRY_PATH)
    fn, name, code = hyp["family"], hyp["dataset"], code_hash()
    family = hyp.get("label", fn)
    check_same_hypothesis(reg, family, name, hyp)
    done = {canonical(t["params"]): t for t in reg.trials(dataset=name, role=role, family=family)}
    jobs = []
    for params in grid(hyp["grid"]):
        known = done.get(canonical(params))
        if known is not None and known["result"] is not None:
            continue
        jobs.append((known["trial"] if known else trial_id(family, name, role, params, "stressed", code), fn, params, name, role))
    new = [j for j in jobs if canonical(j[2]) not in done]
    if len(done) + len(new) > SCREEN_BUDGET:
        raise LabError(f"budget dépassé pour {family} sur {name}")
    for tid, _, params, _, _ in new:
        reg.append("reserve", {"trial": tid, "family": family, "fn": fn, "dataset": name, "role": role, "params": params, "scenario": "stressed",
                               "code": code, "hypothesis": hyp["id"], "hypothesis_sha256": hyp["_sha256"], "commit": hyp["_commit"],
                               "components": hyp["datasets"]})
    if jobs:
        _ASSETS.clear()
        for ds in hyp["datasets"]:
            bars = load(ds, role, registry=reg)
            _ASSETS.append((bars, Ctx(bars.frame, bars.spec["timezone"], base_minutes=bars.spec.get("base_minutes", 1))))
        if workers > 1:
            import multiprocessing
            from concurrent.futures import ProcessPoolExecutor
            with ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context("fork")) as pool:
                outputs = list(pool.map(_work, jobs, chunksize=2))
        else:
            outputs = [_work(j) for j in jobs]
        for tid, body in outputs:
            reg.append("result", {"trial": tid, **body})
    return [t for t in reg.trials(dataset=name, role=role, family=family) if t["result"] is not None]


__all__ = ["combine", "run_portfolio", "PLACEBO_DRAWS"]
