#!/usr/bin/env python3
"""Market regimes of XAUUSD on the EXPLORATION years only, and the commercial robots' baskets by regime. Observations, no strategy is run.

    cd quant && .venv/bin/python -W ignore ../mt5/regimes_v03.py

Every feature of day t uses closed bars up to day t and describes what could be known for day t+1. 2017-2019 and 2025-2026 are refused:
they are kept for selection and validation (mt5/V03_PROTOCOL.md). Each figure here is one more look at the same data: it can suggest
a hypothesis, never support it.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from analyse_commercial import baskets, describe
from behaviour import read_report

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
EXTERNAL = RESULTS / "external"
EXPLORATION = ("2020", "2021", "2022", "2023", "2024")
ER_TREND, ER_RANGE, VOL_HIGH, RATIO_UP, RATIO_DOWN = 0.30, 0.15, 0.80, 1.30, 0.80  # round values, fixed before reading any result


def load_exploration(year: str) -> pd.DataFrame:
    if year not in EXPLORATION:
        sys.exit(f"{year} : hors des années d'exploration {EXPLORATION}.")
    df = pd.read_csv(RESULTS / f"export_XAUUSD_M1_{year}0101_{year}1231.csv", sep="\t")
    df.columns = [c.strip("<>").lower() for c in df.columns]
    df.index = pd.to_datetime(df["date"] + " " + df["time"], format="%Y.%m.%d %H:%M:%S")
    return df[["open", "high", "low", "close", "spread"]].astype(float)


def daily(m1: pd.DataFrame) -> pd.DataFrame:
    d = m1.resample("1D").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    return d[d.index.dayofweek < 5]


def trailing_rank(window: np.ndarray) -> float:
    """Share of the known values at or below the last one. Warm-up gaps are not values: counting them would cap the rank."""
    known = window[~np.isnan(window)]
    return float((known <= window[-1]).mean())


def features(d: pd.DataFrame) -> pd.DataFrame:
    out = d.copy()
    c = d["close"]
    tr = pd.concat([d["high"] - d["low"], (d["high"] - c.shift()).abs(), (d["low"] - c.shift()).abs()], axis=1).max(axis=1)
    out["atr5"], out["atr20"], out["atr60"] = tr.rolling(5).mean(), tr.rolling(20).mean(), tr.rolling(60).mean()
    out["er20"] = (c - c.shift(20)).abs() / c.diff().abs().rolling(20).sum()
    out["atr_pct"] = out["atr20"] / c
    out["vol_rank"] = out["atr_pct"].rolling(252, min_periods=60).apply(trailing_rank, raw=True)
    out["vol_ratio"] = out["atr5"] / out["atr60"]
    out["dir20"] = np.sign(c - c.shift(20))
    out["next_ret"] = c.shift(-1) - c
    out["next_range"] = (d["high"] - d["low"]).shift(-1)
    return out


def regime(row: pd.Series) -> str | None:
    if any(pd.isna(row[k]) for k in ("er20", "vol_rank", "dir20")):
        return None
    if row["vol_rank"] >= VOL_HIGH:
        return "forte_volatilite"
    if row["er20"] >= ER_TREND:
        return "tendance_hausse" if row["dir20"] > 0 else "tendance_baisse"
    if row["er20"] < ER_RANGE:
        return "range"
    return "intermediaire"


def stat(x: pd.Series) -> dict:
    x = x.dropna()
    if len(x) < 2 or x.std() == 0:
        return {"n": len(x)}
    return {"n": len(x), "mean": round(float(x.mean()), 3), "t": round(float(x.mean() / (x.std() / math.sqrt(len(x)))), 2), "hit": round(100 * float((x > 0).mean()), 1)}


def run_lengths(labels: pd.Series) -> dict:
    groups = (labels != labels.shift()).cumsum()
    runs = labels.groupby(groups).agg(["first", "size"])
    return {k: round(float(v["size"].mean()), 1) for k, v in runs.groupby("first")}


def variance_ratio(returns: pd.Series, k: int) -> float | None:
    r = returns.dropna()
    if len(r) < k * 10 or r.var() == 0:
        return None
    return round(float(r.rolling(k).sum().dropna().var() / (k * r.var())), 3)


def main() -> None:
    m1 = pd.concat(load_exploration(y) for y in EXPLORATION)
    m1 = m1[~m1.index.duplicated()].sort_index()
    f = features(daily(m1))
    f["regime"] = f.apply(regime, axis=1)
    f = f[f["regime"].notna()]
    out: dict = {"years": EXPLORATION, "thresholds": {"er_trend": ER_TREND, "er_range": ER_RANGE, "vol_high_rank": VOL_HIGH}, "days": len(f)}

    out["share_by_year_pct"] = {str(y): {k: round(100 * float(v), 1) for k, v in g["regime"].value_counts(normalize=True).items()} for y, g in f.groupby(f.index.year)}
    out["mean_run_days"] = run_lengths(f["regime"])
    out["next_day_return_usd"] = {k: stat(g["next_ret"]) for k, g in f.groupby("regime")}
    out["next_day_return_in_atr"] = {k: stat(g["next_ret"] / g["atr20"]) for k, g in f.groupby("regime")}
    out["next_day_range_in_atr"] = {k: round(float((g["next_range"] / g["atr20"]).mean()), 3) for k, g in f.groupby("regime")}

    # volatility: persistence and transitions
    abs_ret = f["close"].pct_change().abs()
    out["abs_return_autocorr"] = {str(k): round(float(abs_ret.autocorr(k)), 3) for k in (1, 5, 21)}
    out["return_autocorr"] = {str(k): round(float(f["close"].pct_change().autocorr(k)), 3) for k in (1, 5, 21)}
    f["forward5_range_vs_atr60"] = (f["high"].rolling(5).max().shift(-5) - f["low"].rolling(5).min().shift(-5)) / f["atr60"]
    out["after_vol_ratio"] = {name: {"days": int(mask.sum()), "forward5_range_in_atr60": round(float(f.loc[mask, "forward5_range_vs_atr60"].mean()), 3), "share_days_pct": round(100 * float(mask.mean()), 1)}
                              for name, mask in (("contraction", f["vol_ratio"] <= RATIO_DOWN), ("normal", (f["vol_ratio"] > RATIO_DOWN) & (f["vol_ratio"] < RATIO_UP)), ("expansion", f["vol_ratio"] >= RATIO_UP))}

    # reversion or persistence, per regime: variance ratio of H1 and M15 returns on the days that follow each regime
    h1 = m1["close"].resample("1h").last().dropna().diff()
    m15 = m1["close"].resample("15min").last().dropna().diff()
    next_day = f["regime"].copy()
    next_day.index = next_day.index + pd.tseries.offsets.BDay(1)
    day_of = lambda s: pd.Series(s.index.normalize(), index=s.index).map(next_day)  # noqa: E731
    h1_reg, m15_reg = day_of(h1), day_of(m15)
    out["variance_ratio"] = {k: {"h1_k4": variance_ratio(h1[h1_reg == k], 4), "h1_k24": variance_ratio(h1[h1_reg == k], 24), "m15_k4": variance_ratio(m15[m15_reg == k], 4)} for k in sorted(f["regime"].unique())}

    # slow momentum: past return against the following month, overlapping and therefore never counted as independent
    c = f["close"]
    out["slow_momentum"] = {f"past_{n}d": {"same_sign_pct": round(100 * float((np.sign(c - c.shift(n)) == np.sign(c.shift(-21) - c))[c.shift(n).notna() & c.shift(-21).notna()].mean()), 1),
                                           "mean_signed_next21_usd": round(float((np.sign(c - c.shift(n)) * (c.shift(-21) - c)).mean()), 2)} for n in (21, 63, 126, 252)}
    out["long_only_next21_usd"] = round(float((c.shift(-21) - c).mean()), 2)

    # shocks: an abnormal M15 move, then the signed following hour
    sd = m15.rolling(96 * 20).std().shift(1)
    z = m15 / sd
    opens = m1["open"].resample("15min").first().reindex(m15.index)
    fwd = opens.shift(-5) - opens.shift(-1)  # entering at the next bar, leaving one hour later
    out["after_shock"] = {f"z>={t}": {"events": int((z.abs() >= t).sum()), "continuation_usd": stat((np.sign(z) * fwd)[z.abs() >= t])} for t in (3, 5)}

    # time of day: volatility and recorded spread, in server hours
    hourly = m1.groupby(m1.index.hour)
    out["by_hour"] = {str(h): {"range_usd": round(float((g["high"] - g["low"]).mean()), 3), "spread_min_usd": round(float(g["spread"].median()) * 0.01, 3)} for h, g in hourly}
    out["atr20_usd_by_year"] = {str(y): round(float(g["atr20"].median()), 2) for y, g in f.groupby(f.index.year)}
    out["year_buy_hold"] = {}
    for y in EXPLORATION:
        g = m1[m1.index.year == int(y)]["close"]
        peak = g.cummax()
        out["year_buy_hold"][y] = {"return_pct": round(100 * float(g.iloc[-1] / g.iloc[0] - 1), 2), "max_drawdown_pct": round(100 * float(((peak - g) / peak).max()), 2)}

    # commercial baskets by the regime known when they opened (no reserved bars used)
    regime_known = f["regime"].copy()
    regime_known.index = regime_known.index + pd.tseries.offsets.BDay(1)
    atr_known = f["atr20"].copy()
    atr_known.index = atr_known.index + pd.tseries.offsets.BDay(1)
    robots = {"V3.70 3/0": "grid_v370_{}_InpAutoLotsValue3_InpDDMode0.htm", "X41 3/0": "grid_x41_{}_InpAutoLotsValue3_InpDDMode0.htm"}
    out["commercial"] = {}
    for label, pattern in robots.items():
        rows = []
        for y in ("2023", "2024"):
            for b in baskets(read_report(EXTERNAL / pattern.format(y))):
                if not b["exits"]:
                    continue
                r = describe(b)
                day = pd.Timestamp(r["open"][:10])
                rows.append({"regime": regime_known.get(day), "net": r["net"], "depth": r["depth"], "adverse_atr": r["adverse"] / atr_known.get(day, np.nan), "buy": r["side"] == "buy"})
        t = pd.DataFrame(rows)
        by = t.groupby("regime", dropna=False)
        out["commercial"][label] = {str(k): {"baskets": len(g), "net": round(float(g["net"].sum()), 2), "net_per_basket": round(float(g["net"].mean()), 2), "depth_7plus": int((g["depth"] >= 7).sum()), "max_adverse_atr": round(float(g["adverse_atr"].max()), 2), "buys_pct": round(100 * float(g["buy"].mean()), 1)} for k, g in by}

    # how often may a fatal basket happen before gains are gone: from the setting that was selected, on each period, without compounding across periods
    selected = {"V3.70 4/0": ("grid_v370_{}_InpAutoLotsValue4_InpDDMode0.htm", "validation_v370.htm", "final_v370.htm"), "X41 4/0": ("grid_x41_{}_InpAutoLotsValue4_InpDDMode0.htm", "validation_x41.htm", "final_x41.htm")}
    out["tail"] = {}
    for label, (grid, val, fin) in selected.items():
        paths = {"2023": grid.format("2023"), "2024": grid.format("2024"), "2025": val, "2026": fin}
        per = {}
        for period, name in paths.items():
            rows = [describe(b) for b in baskets(read_report(EXTERNAL / name)) if b["exits"]]
            nets = [r["net"] for r in rows]
            wins = [x for x in nets if x > 0]
            worst = min(nets)
            per[period] = {"baskets": len(nets), "net": round(sum(nets), 2), "mean_win": round(sum(wins) / len(wins), 2), "worst": round(worst, 2), "wins_to_repay_worst": round(-worst / (sum(wins) / len(wins)), 1) if worst < 0 else None, "max_lots": round(max(r["lots"] for r in rows), 2)}
        out["tail"][label] = per

    (RESULTS / "gold" / "regimes_v03.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
