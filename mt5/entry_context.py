#!/usr/bin/env python3
"""The market state around the first entry of each basket of a robot, against every other minute of the same hours and side.
Observations only. Development years only: 2025 and 2026 bars are refused here.

    python3 mt5/run_tester.py export --from 2023.01.01 --to 2023.12.31
    python3 mt5/run_tester.py export --from 2024.01.01 --to 2024.12.31
    cd quant && .venv/bin/python -W ignore ../mt5/entry_context.py

Forward results ask: without any adding or averaging, what would the first entry alone have earned after a fixed delay? The
spread of the bar is charged. It is the minimum of the minute on this server, so these figures are optimistic.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from analyse_commercial import ROBOTS, baskets
from behaviour import read_report

RESULTS = Path(__file__).resolve().parent / "results"
POINT = 0.01
DEV_YEARS = ("2023", "2024")
HORIZONS = (5, 15, 60, 240)


def bars_path(year: str) -> Path:
    if year not in DEV_YEARS:
        sys.exit(f"{year} : année réservée, jamais utilisée pour construire une hypothèse.")
    return RESULTS / f"export_XAUUSD_M1_{year}0101_{year}1231.csv"


def load_bars(year: str) -> pd.DataFrame:
    df = pd.read_csv(bars_path(year), sep="\t")
    df.columns = [c.strip("<>").lower() for c in df.columns]
    df.index = pd.to_datetime(df["date"] + " " + df["time"], format="%Y.%m.%d %H:%M:%S")
    return df[["open", "high", "low", "close", "spread"]].astype(float)


def rsi(close: pd.Series, period: int) -> pd.Series:
    delta = close.diff()
    up = delta.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
    down = (-delta.clip(upper=0)).ewm(alpha=1 / period, adjust=False).mean()
    return 100.0 - 100.0 / (1.0 + up / down.replace(0.0, np.nan))


def context(bars: pd.DataFrame) -> pd.DataFrame:
    """Every value at minute t uses bars closed BEFORE t: a robot deciding at t could have known it."""
    c = bars["close"]
    out = pd.DataFrame(index=bars.index)
    done = c.shift(1)
    out["ret15"] = done - done.shift(15)
    out["ret60"] = done - done.shift(60)
    m15 = c.resample("15min", label="right", closed="right").last().dropna()
    h1 = c.resample("1h", label="right", closed="right").last().dropna()
    h4 = c.resample("4h", label="right", closed="right").last().dropna()
    high = bars["high"].resample("1h", label="right", closed="right").max().dropna()
    low = bars["low"].resample("1h", label="right", closed="right").min().dropna()
    tr = pd.concat([high - low, (high - h1.shift(1)).abs(), (low - h1.shift(1)).abs()], axis=1).max(axis=1)
    atr = tr.rolling(14).mean()

    def align(series: pd.Series) -> pd.Series:
        # a bar labelled L contains the minute L, known only at L + 1: hence the shift
        return series.reindex(bars.index, method="ffill").shift(1)

    out["rsi_m15"] = align(rsi(m15, 14))
    out["atr_h1"] = align(atr)
    out["gap_ema_h1"] = done - align(h1.ewm(span=20, adjust=False).mean())
    ema_h4 = h4.ewm(span=50, adjust=False).mean()
    out["trend_h4"] = align(np.sign(h4 - ema_h4))
    out["in_channel"] = (done - align(low.rolling(20).min())) / (align(high.rolling(20).max()) - align(low.rolling(20).min()))
    return out


def forward(bars: pd.DataFrame, side: np.ndarray, at: np.ndarray, horizon: int) -> np.ndarray:
    """Result in $ per ounce of entering at the open of minute `at`, leaving at the open `horizon` minutes later, spread charged once."""
    last = len(bars) - 1
    exit_at = np.minimum(at + horizon, last)
    cost = bars["spread"].to_numpy()[at] * POINT
    opens = bars["open"].to_numpy()
    return (opens[exit_at] - opens[at]) * side - cost


def stats(values: np.ndarray) -> dict:
    values = values[~np.isnan(values)]
    if not len(values):
        return {"n": 0}
    sd = float(values.std(ddof=1)) if len(values) > 1 else 0.0
    return {"n": int(len(values)), "mean": round(float(values.mean()), 3), "median": round(float(np.median(values)), 3),
            "hit_pct": round(100.0 * float((values > 0).mean()), 1), "t": round(float(values.mean()) / (sd / math.sqrt(len(values))), 2) if sd else None}


def first_entries(deals: list, bars: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    at, side = [], []
    index = bars.index
    for b in baskets(deals):
        e = b["entries"][0]
        i = index.searchsorted(pd.Timestamp(e.time.replace(tzinfo=None)).floor("min"))
        if i < len(index):
            at.append(i)
            side.append(b["side"])
    return np.array(at, dtype=int), np.array(side, dtype=float)


def describe(ctx: pd.DataFrame, at: np.ndarray, side: np.ndarray) -> dict:
    row = ctx.iloc[at]
    return {"ret15_with_side": stats(row["ret15"].to_numpy() * side), "ret60_with_side": stats(row["ret60"].to_numpy() * side),
            "rsi_m15_buys": stats(row["rsi_m15"].to_numpy()[side > 0]), "rsi_m15_sells": stats(row["rsi_m15"].to_numpy()[side < 0]),
            "gap_ema_h1_in_atr_with_side": stats((row["gap_ema_h1"] / row["atr_h1"]).to_numpy() * side),
            "channel_position_buys": stats(row["in_channel"].to_numpy()[side > 0]), "channel_position_sells": stats(row["in_channel"].to_numpy()[side < 0]),
            "with_h4_trend_pct": round(100.0 * float(np.nanmean(row["trend_h4"].to_numpy() * side > 0)), 1), "buys_pct": round(100.0 * float((side > 0).mean()), 1)}


def baseline_positions(bars: pd.DataFrame, at: np.ndarray, side: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Every minute of the hours and weekdays used by this robot, on the same mix of sides: the comparison a chance entry would give."""
    hours = set(bars.index[at].hour)
    mask = np.isin(bars.index.hour, sorted(hours)) & (bars.index.dayofweek < 5)
    where = np.flatnonzero(mask)
    rng = np.random.default_rng(20261108)  # fixed: the comparison must not change between two readings
    chosen = np.sort(rng.choice(where, size=min(20_000, len(where)), replace=False))
    sides = np.where(rng.random(len(chosen)) < float((side > 0).mean()), 1.0, -1.0)
    return chosen, sides


def main() -> None:
    wanted = {"V3.70 (3/0), 2023": "2023", "V3.70 (3/0), 2024": "2024", "X V4.1 (3/0), 2023": "2023", "X V4.1 (3/0), 2024": "2024", "Gold EA (0,1/1,5/30), 2024": "2024",
              "ATO Gold EA v0.1.0, 2023": "2023", "ATO Gold EA v0.1.0, 2024": "2024"}
    paths = dict(ROBOTS)
    cache: dict[str, tuple[pd.DataFrame, pd.DataFrame]] = {}
    result = {}
    for label, year in wanted.items():
        if year not in cache:
            bars = load_bars(year)
            cache[year] = (bars, context(bars))
        bars, ctx = cache[year]
        at, side = first_entries(read_report(paths[label]), bars)
        base_at, base_side = baseline_positions(bars, at, side)
        result[label] = {"entries": len(at), "hours": sorted({int(h) for h in bars.index[at].hour}), "context": describe(ctx, at, side), "context_chance": describe(ctx, base_at, base_side),
                         "forward": {str(h): stats(forward(bars, side, at, h)) for h in HORIZONS}, "forward_chance": {str(h): stats(forward(bars, base_side, base_at, h)) for h in HORIZONS}}
        r = result[label]
        print(f"\n=== {label} : {r['entries']} premières entrées, achats {r['context']['buys_pct']} %, dans le sens H4 {r['context']['with_h4_trend_pct']} % (hasard : {r['context_chance']['with_h4_trend_pct']} %)")
        for k in ("ret15_with_side", "ret60_with_side", "gap_ema_h1_in_atr_with_side", "rsi_m15_buys", "rsi_m15_sells", "channel_position_buys", "channel_position_sells"):
            print(f"  {k}: {r['context'][k]}  | hasard {r['context_chance'][k]}")
        for h in HORIZONS:
            print(f"  après {h} min : {r['forward'][str(h)]}  | hasard {r['forward_chance'][str(h)]}")
    drift = {y: {"open": cache[y][0]["open"].iloc[0], "close": cache[y][0]["close"].iloc[-1]} for y in cache}
    print("\nPrix de l'or, ouverture et clôture de l'année :", drift)
    (RESULTS / "gold" / "entry_context.json").write_text(json.dumps({"robots": result, "drift": drift}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
