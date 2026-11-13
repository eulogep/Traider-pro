"""Frontier lab — slow, position-based strategies on a daily PANEL of instruments (one fixing per day and per asset).

A position family returns, for every rebalancing date, a signed weight per instrument. The portfolio is ONE book
with FIXED 1/N capital per instrument (the independent audit showed what goes wrong otherwise): each instrument is
scaled to the same volatility target, the weight decided at a fixing applies from the next one, and costs are paid
on every change of weight plus a holding cost on the gross exposure.

What a daily fixing panel cannot say: fixings are indicative, not prices one could have traded at; the interest
differential (carry) of a currency position is not in a spot series. Both limits are written in the dataset spec.

The trials go through the same chained registry and the same judge (lab.evaluate) as every other family.
"""

from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from . import stats
from .data import REGISTRY_PATH, DataError, lab_dir, sha256_file, specs
from .lab import (
    PLACEBO_DRAWS,
    SCREEN_BUDGET,
    LabError,
    check_same_hypothesis,
    code_hash,
    committed_hypothesis,
    results_dir,
    series_hash,
)
from .registry import Registry, canonical, trial_id
from .strategies import grid

YEAR = 252
PAIRS = {"EURUSD": ("USD", None), "USDJPY": ("JPY", "USD"), "GBPUSD": ("USD", "GBP"), "AUDUSD": ("USD", "AUD"), "USDCAD": ("CAD", "USD"),
         "USDCHF": ("CHF", "USD"), "NZDUSD": ("USD", "NZD")}   # pair = EUR-per-first / EUR-per-second (None = 1)


def read_ecb_panel(path: Path) -> pd.DataFrame:
    """Seven dollar pairs from the ECB euro reference rates (1 EUR = x units of each currency), one row per fixing."""
    with zipfile.ZipFile(path) as z:
        raw = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])), na_values=["N/A"], index_col="Date", parse_dates=True).sort_index()
    out = pd.DataFrame({pair: raw[num] / (raw[den] if den else 1.0) for pair, (num, den) in PAIRS.items()}).dropna(how="any")
    out.index.name = "date"
    return out.astype(float)


def ingest_panel(dataset: str, path: Path, spec_path: Path | None = None) -> dict:
    spec = specs(spec_path)[dataset]
    if spec.get("format") != "ecb_eurofxref":
        raise DataError(f"format de panel inconnu : {spec.get('format')}")
    panel = read_ecb_panel(Path(path))
    if not panel.index.is_monotonic_increasing or panel.index.has_duplicates or (panel <= 0).any().any():
        raise DataError("panel incohérent : dates non croissantes, doublons ou prix non positifs")
    target = lab_dir() / "clean" / dataset
    target.mkdir(parents=True, exist_ok=True)
    manifest_path, digest = target / "manifest.json", sha256_file(Path(path))
    if manifest_path.exists() and json.loads(manifest_path.read_text(encoding="utf-8"))["source_sha256"] != digest:
        raise DataError(f"{dataset} déjà ingéré depuis une autre source : un panel ne se remplace pas")
    panel.to_parquet(target / "panel.parquet")
    jumps = int((np.abs(np.log(panel).diff()) > 0.05).sum().sum())
    manifest = {"dataset": dataset, "source": Path(path).name, "source_sha256": digest, "rows": int(len(panel)), "first": str(panel.index[0].date()),
                "last": str(panel.index[-1].date()), "instruments": list(panel.columns), "moves_over_5pct": jumps}
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return manifest


def load_panel(dataset: str, role: str, *, candidate: str | None = None, registry: Registry | None = None, spec_path: Path | None = None) -> tuple[pd.DataFrame, pd.Timestamp]:
    """Fixings from the first date to the END of `role`, and the first date of the role: what comes before only warms
    the indicators up. A sealed or stress role needs a frozen candidate and its unsealing, as for bars."""
    spec = specs(spec_path)[dataset]
    if role not in spec["splits"]:
        raise DataError(f"rôle inconnu pour {dataset} : {role}")
    if role in spec.get("sealed", []) or role == "stress":
        reg = registry or Registry(REGISTRY_PATH)
        frozen = reg.frozen(candidate) if candidate else None
        if frozen is None or frozen["dataset"] != dataset or candidate not in reg.unsealed(dataset, role):
            raise DataError(f"{dataset}/{role} est une période scellée : il faut un candidat gelé et son descellement dans le registre")
    start, end = (pd.Timestamp(x) for x in spec["splits"][role])
    if pd.Timestamp(spec["splits"]["dev"][0]) > start:
        raise DataError("les périodes d'un panel doivent se suivre dans le temps, DEV en premier")
    panel = pd.read_parquet(lab_dir() / "clean" / dataset / "panel.parquet")
    return panel[panel.index <= end], start


# ---------------------------------------------------------------- position families
def tsmom(panel: pd.DataFrame, *, lookback: int, vol_window: int, rebalance: int, target_vol: float = 0.10, max_leverage: float = 3.0) -> pd.DataFrame:
    """Time-series momentum (after Moskowitz, Ooi & Pedersen 2012): each instrument is held in the direction of its own
    return over `lookback` fixings, scaled to `target_vol` with its volatility over `vol_window` fixings, and the book
    is only changed every `rebalance` fixings. Weights are fractions of the capital given to that instrument."""
    ret = np.log(panel).diff()
    sign = np.sign(np.log(panel) - np.log(panel).shift(lookback))
    vol = ret.rolling(vol_window).std() * np.sqrt(YEAR)
    weight = (sign * (target_vol / vol).clip(upper=max_leverage)).where(vol > 0)
    keep = np.zeros(len(panel), dtype=bool)
    keep[::rebalance] = True
    return weight.where(pd.Series(keep, index=panel.index), axis=0).ffill().fillna(0.0)


POSITION_FAMILIES = {"tsmom": tsmom}


def book_returns(panel: pd.DataFrame, weights: pd.DataFrame, turn_cost: float, hold_cost_year: float) -> pd.Series:
    """Daily return of one book: 1/N of the capital per instrument, weights applied from the fixing AFTER the decision."""
    held = weights.shift(1).fillna(0.0)
    gross = held * panel.pct_change().fillna(0.0)
    costs = weights.diff().abs().fillna(weights.abs()).shift(1).fillna(0.0) * turn_cost + held.abs() * hold_cost_year / YEAR
    return (gross - costs).mean(axis=1)


def measure_positions(panel: pd.DataFrame, start: pd.Timestamp, spec: dict, fn: str, params: dict, seed: int) -> tuple[dict, pd.Series]:
    weights = POSITION_FAMILIES[fn](panel, **params)
    window = panel.index >= start
    daily = {s: book_returns(panel, weights, c["turn_bps"] / 1e4, c["hold_pct_year"] / 100.0)[window] for s, c in spec["costs"].items()}
    d = daily["stressed"]
    changes = int((np.sign(weights[window]).diff().abs() > 0).sum().sum())
    body = {"intents": changes, "position_changes": changes, "metrics": {**stats.metrics(d), "trades": changes}}
    for s in ("nominal", "severe"):
        body[s] = {"net_pct": round(float(daily[s].sum()) * 100.0, 4), "t_nw": round(stats.nw_tstat(daily[s].to_numpy()), 3)}
    cost = spec["costs"]["stressed"]
    # Placebo: same sizes and same rebalancing dates, a random side per instrument and per holding period.
    rng, size = np.random.default_rng(seed), weights.abs()
    periods = (size.diff().abs().sum(axis=1) > 0).cumsum().to_numpy()
    draws = np.empty(PLACEBO_DRAWS)
    for k in range(PLACEBO_DRAWS):
        flips = rng.choice([-1.0, 1.0], size=(periods.max() + 1, weights.shape[1]))[periods]
        draws[k] = float(book_returns(panel, size * flips, cost["turn_bps"] / 1e4, cost["hold_pct_year"] / 100.0)[window].sum())
    long_only = float(book_returns(panel, size, cost["turn_bps"] / 1e4, cost["hold_pct_year"] / 100.0)[window].sum())
    short_only = float(book_returns(panel, -size, cost["turn_bps"] / 1e4, cost["hold_pct_year"] / 100.0)[window].sum())
    body.update({"total_r": round(float(d.sum()) * 100.0, 4), "placebo_pct": round(float((draws < d.sum()).mean()) * 100.0, 2),
                 "all_long_r": round(long_only * 100.0, 4), "all_short_r": round(short_only * 100.0, 4),
                 "drift_r": round(max(long_only, short_only) * 100.0, 4), "units": "pourcentage du capital (pas des multiples de R)"})
    return body, d


def run_positions(path: Path, *, registry: Registry | None = None, spec_path: Path | None = None) -> list[dict]:
    """Every configuration of a committed position hypothesis on the DEV period of its panel."""
    hyp = committed_hypothesis(path)
    reg = registry or Registry(REGISTRY_PATH)
    fn, dataset, code = hyp["family"], hyp["dataset"], code_hash()
    family = hyp.get("label", fn)
    check_same_hypothesis(reg, family, dataset, hyp)
    done = {canonical(t["params"]): t for t in reg.trials(dataset=dataset, role="dev", family=family)}
    jobs = [(done[canonical(p)]["trial"] if canonical(p) in done else trial_id(family, dataset, "dev", p, "stressed", code), p)
            for p in grid(hyp["grid"]) if canonical(p) not in done or done[canonical(p)]["result"] is None]
    new = [j for j in jobs if canonical(j[1]) not in done]
    if len(done) + len(new) > SCREEN_BUDGET:
        raise LabError(f"budget dépassé pour {family} sur {dataset}")
    for tid, params in new:
        reg.append("reserve", {"trial": tid, "family": family, "fn": fn, "dataset": dataset, "role": "dev", "params": params, "scenario": "stressed",
                               "code": code, "hypothesis": hyp["id"], "hypothesis_sha256": hyp["_sha256"], "commit": hyp["_commit"], "kind": "positions"})
    if jobs:
        panel, start = load_panel(dataset, "dev", registry=reg, spec_path=spec_path)
        spec = specs(spec_path)[dataset]
        for tid, params in jobs:
            body, daily = measure_positions(panel, start, spec, fn, params, seed=int(tid[:8], 16))
            daily.to_frame("ret").to_parquet(results_dir(dataset, "dev") / f"{tid}.parquet")
            reg.append("result", {"trial": tid, **body, "daily_sha256": series_hash(daily)})
    return [t for t in reg.trials(dataset=dataset, role="dev", family=family) if t["result"] is not None]
