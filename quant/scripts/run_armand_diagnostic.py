#!/usr/bin/env python3
"""EXP-0015 — diagnostic of Armand V5.2: loss decomposition, pre-registered ablations, horizons, instruments.

    cd quant && PYTHONPATH=src .venv/bin/python scripts/run_armand_diagnostic.py

Protocol: trading-research-library/06_EXPERIMENTS/EXP-0015_armand_diagnostic_ablations.md (frozen before this
script was first run). Same data as EXP-0014. Writes docs/armand/results/diagnostic_<engine>/ and refuses to
overwrite it. Nothing here chooses a rule from the results: the list of runs is closed.
"""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from ai_trader_optimizer.armand.data import load_armand_datasets
from ai_trader_optimizer.armand.simulator import run_armand_backtest
from ai_trader_optimizer.armand.spec import (
    ARMAND_ENGINE_VERSION,
    ARMAND_SYMBOLS,
    default_instruments,
    original_v52_config,
)

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "docs" / "armand" / "results" / f"diagnostic_{ARMAND_ENGINE_VERSION}"
V521 = REPO / "docs" / "armand" / "results" / "armand-v5.2.1"
START, END = "2025-11-01T00:00:00Z", "2026-10-31T23:55:00Z"
UNIT = 10_000.0          # research unit: 4 % margin of 10 000 $, never compounded
BIG = 1e9                # bookkeeping capital, so that free margin never binds in the research unit
SEED, NBOOT = 20261125, 2000

# closed list of runs (EXP-0015, section 5); one change each versus B0
ABLATIONS: dict[str, tuple[str, dict]] = {
    "B0": ("référence (règles d'origine, taille fixe)", {}),
    "B1": ("biais H4 supprimé (direction = momentum M15)", {"h4_bias_threshold": 1e9}),
    "B2": ("momentum M15 supprimé (H4 neutre : pas de trade)", {"require_h4_non_neutral": True}),
    "B3": ("filtre de range M15 supprimé", {"m15_min_range_pct": 0.0}),
    "B4": ("POI supprimé (marché au prix du run)", {"entry_mode": "market_now"}),
    "B5": ("ordres limites supprimés (bande de marché seule)", {"entry_mode": "market_only"}),
    "B6": ("cadence 60 min", {"cadence_minutes": 60}),
    "B7": ("stop à −70 % de ROI (filtre A8 à 0, amendement)", {"sl_roi": 0.70, "min_net_rr": 0.0}),
    "B8": ("break-even supprimé", {"break_even_enabled": False}),
    "B9": ("TP partiel supprimé", {"tp1_close_fraction": 0.0}),
    "B10": ("TP final ramené au TP partiel : tout se ferme à +50 % (amendement)", {"close_all_at_tp1": True, "min_net_rr": 0.0}),
    "B11": ("direction inversée", {"direction_mode": "inverse"}),
    "B12": ("direction au hasard (placebo)", {"direction_mode": "random"}),
    "B13": ("ordre dans la bougie : borne optimiste", {"intrabar_policy": "optimistic"}),
}
HORIZONS_DAYS = (1, 2, 5, 7, 14, 30)


def zero_cost_instruments() -> dict:
    return {k: replace(v, maker_fee_bps=0.0, taker_fee_bps=0.0, liquidation_fee_bps=0.0, spread_bps=0.0, slippage_bps=0.0)
            for k, v in default_instruments().items()}


def calendar() -> pd.DatetimeIndex:
    return pd.date_range(START[:10], END[:10], freq="D")


def daily(trades: pd.DataFrame) -> pd.Series:
    """Non-compounded daily result in % of the research unit, booked at the close of each trade."""
    out = pd.Series(0.0, index=calendar())
    if len(trades):
        d = trades.groupby(pd.to_datetime(trades["closed_at"]).dt.tz_convert(None).dt.normalize())["net_pnl"].sum() / UNIT * 100
        out = out.add(d.reindex(out.index, fill_value=0.0), fill_value=0.0)
    return out


def boot_ci(x: np.ndarray, rng: np.random.Generator) -> tuple[float, float]:
    idx = rng.integers(0, len(x), size=(NBOOT, len(x)))
    m = x[idx].mean(axis=1)
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def max_dd(path: np.ndarray) -> float:
    cum = np.concatenate(([0.0], np.cumsum(path)))
    return float((np.maximum.accumulate(cum) - cum).max())


def clean_pnl(df: pd.DataFrame) -> pd.Series:
    """Result before transaction costs. Spread and slippage are INSIDE the execution prices, fees are booked apart,
    funding is a carry, not a transaction cost: clean = net + fees + spread + slippage − funding."""
    return df["net_pnl"] + df["fees_paid"] + df["spread_cost"] + df["slippage_cost"] - df["funding_pnl"]


def decomposition(name: str, df: pd.DataFrame) -> dict:
    c = clean_pnl(df)
    roi_clean = c / df["margin_allocated"] * 100
    roi_net = df["net_pnl"] / df["margin_allocated"] * 100
    costs = df["fees_paid"] + df["spread_cost"] + df["slippage_cost"] - df["funding_pnl"]
    return {
        "passage": name, "trades": int(len(df)),
        "profit_brut_avant_couts": round(float(c[c > 0].sum()), 2), "pertes_brutes_avant_couts": round(float(c[c < 0].sum()), 2),
        "resultat_sans_couts_de_transaction": round(float(c.sum()), 2), "commissions": round(float(df["fees_paid"].sum()), 2),
        "spread": round(float(df["spread_cost"].sum()), 2), "glissement": round(float(df["slippage_cost"].sum()), 2),
        "funding_recu_moins_paye": round(float(df["funding_pnl"].sum()), 2), "resultat_net": round(float(df["net_pnl"].sum()), 2),
        "esperance_par_trade_net": round(float(df["net_pnl"].mean()), 4), "esperance_par_trade_sans_couts": round(float(c.mean()), 4),
        "cout_moyen_par_trade": round(float(costs.mean()), 4),
        "roi_moyen_sur_marge_sans_couts_pct": round(float(roi_clean.mean()), 3), "roi_moyen_sur_marge_net_pct": round(float(roi_net.mean()), 3),
        "cout_moyen_en_roi_pct": round(float((roi_clean - roi_net).mean()), 3),
        "part_trades_gagnants_sans_couts_pct": round(float((c > 0).mean() * 100), 2), "part_trades_gagnants_nets_pct": round(float((df["net_pnl"] > 0).mean() * 100), 2),
    }


def double_count_check(df: pd.DataFrame) -> dict:
    """Independent check: without a partial TP, (exit − entry) × side × qty must equal net + fees − funding.
    It holds only if spread and slippage are counted once, inside the prices, and fees once."""
    x = df[(~df["tp1_executed"].astype(bool)) & (~df["is_liquidation"].astype(bool))]
    price_pnl = (x["exit_price"] - x["entry_price"]) * x["direction"] * x["initial_qty"]
    gap = (price_pnl - (x["net_pnl"] + x["fees_paid"] - x["funding_pnl"])).abs()
    tol = 1e-6 * x["entry_price"] * x["initial_qty"] + 0.02
    return {"trades_controles": int(len(x)), "ecart_max": round(float(gap.max()), 6) if len(x) else 0.0,
            "trades_hors_tolerance": int((gap > tol).sum())}


def run_metrics(trades: pd.DataFrame, d: pd.Series, rng: np.random.Generator, summary: dict) -> dict:
    if not len(trades):
        return {"trades": 0, "net_pct_unite": 0.0, "moyenne_journaliere_pct": 0.0, "ic95_moyenne_journaliere": [0.0, 0.0], "note": "aucun trade"}
    x = d.to_numpy()
    lo, hi = boot_ci(x, rng)
    wins, losses = trades.loc[trades["net_pnl"] > 0, "net_pnl"].sum(), -trades.loc[trades["net_pnl"] < 0, "net_pnl"].sum()
    return {
        "trades": int(len(trades)), "trades_par_jour": round(len(trades) / len(x), 2),
        "reussite_pct": round(float((trades["net_pnl"] > 0).mean() * 100), 2) if len(trades) else None,
        "net_pct_unite": round(float(x.sum()), 2), "moyenne_journaliere_pct": round(float(x.mean()), 4),
        "ic95_moyenne_journaliere": [round(lo, 4), round(hi, 4)],
        "roi_moyen_par_trade_pct": round(float((trades["net_pnl"] / trades["margin_allocated"]).mean() * 100), 3) if len(trades) else None,
        "profit_factor": round(float(wins / losses), 3) if losses > 0 else None, "dd_max_points": round(max_dd(x), 2),
        "liquidations": int(trades["is_liquidation"].astype(bool).sum()) if len(trades) else 0,
        "bougies_ambigues": summary.get("ambiguous_stop_and_target_bars"),
    }


def horizons(d: pd.Series, trades: pd.DataFrame) -> list[dict]:
    rows = []
    x = d.to_numpy()
    tday = pd.Series(0, index=d.index)
    if len(trades):
        cnt = trades.groupby(pd.to_datetime(trades["closed_at"]).dt.tz_convert(None).dt.normalize()).size()
        tday = tday.add(cnt.reindex(d.index, fill_value=0), fill_value=0)
    for n in HORIZONS_DAYS:
        k = len(x) // n
        blocks = x[: k * n].reshape(k, n)
        sums = blocks.sum(axis=1)
        dds = [max_dd(b) for b in blocks]
        roll = pd.Series(x).rolling(n).sum().dropna()
        rows.append({
            "jours": n, "blocs_non_chevauchants": int(k), "blocs_positifs_pct": round(float((sums > 0).mean() * 100), 1),
            "meilleur_pct": round(float(sums.max()), 2), "pire_pct": round(float(sums.min()), 2), "median_pct": round(float(np.median(sums)), 3),
            "dd_moyen_dans_le_bloc_points": round(float(np.mean(dds)), 2), "dd_max_dans_un_bloc_points": round(float(np.max(dds)), 2),
            "trades_moyens_par_bloc": round(float(tday.to_numpy()[: k * n].reshape(k, n).sum(axis=1).mean()), 1),
            "fenetres_glissantes": int(len(roll)), "glissantes_positives_pct": round(float((roll > 0).mean() * 100), 1),
            "meilleure_glissante_pct": round(float(roll.max()), 2), "fin_meilleure_glissante": str(d.index[int(roll.idxmax())].date()),
        })
    return rows


def best_windows(d: pd.Series, trades: pd.DataFrame, btc: pd.Series, n: int = 7, top: int = 5) -> list[dict]:
    roll = d.rolling(n).sum()
    chosen, out = [], []
    for end in roll.sort_values(ascending=False).index:
        if len(chosen) == top:
            break
        if any(abs((end - c).days) < n for c in chosen):
            continue
        chosen.append(end)
        start = end - pd.Timedelta(days=n - 1)
        closed = pd.to_datetime(trades["closed_at"]).dt.tz_convert(None)
        t = trades[(closed >= start) & (closed < end + pd.Timedelta(days=1))]
        by_sym = (t.groupby("symbol")["net_pnl"].sum() / UNIT * 100).round(2).sort_values(ascending=False).to_dict()
        b0, b1 = btc.asof(start), btc.asof(end + pd.Timedelta(days=1))
        out.append({"debut": str(start.date()), "fin": str(end.date()), "net_pct_unite": round(float(roll[end]), 2), "trades": int(len(t)),
                    "reussite_pct": round(float((t["net_pnl"] > 0).mean() * 100), 1) if len(t) else None,
                    "contribution_par_instrument_pct": by_sym, "btc_variation_pct": round(float((b1 / b0 - 1) * 100), 2)})
    return out


def instruments(trades: pd.DataFrame, regime: str) -> list[dict]:
    rows = []
    total_loss = trades.loc[trades["net_pnl"] < 0, "net_pnl"].sum()
    for sym in ARMAND_SYMBOLS:
        t = trades[trades["symbol"] == sym]
        d = daily(t)
        c = clean_pnl(t) if len(t) else pd.Series(dtype=float)
        weekly = d.resample("W").sum()
        x = d.to_numpy()
        tstat = float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))) if x.std(ddof=1) > 0 else 0.0
        rows.append({
            "regime": regime, "instrument": sym, "trades": int(len(t)),
            "gains_bruts_avant_couts_pct": round(float(c[c > 0].sum() / UNIT * 100), 2), "pertes_brutes_avant_couts_pct": round(float(c[c < 0].sum() / UNIT * 100), 2),
            "couts_transaction_pct": round(float((t["fees_paid"] + t["spread_cost"] + t["slippage_cost"]).sum() / UNIT * 100), 2),
            "funding_pct": round(float(t["funding_pnl"].sum() / UNIT * 100), 2), "net_pct_unite": round(float(x.sum()), 2),
            "dd_max_points": round(max_dd(x), 2), "semaines_positives_pct": round(float((weekly > 0).mean() * 100), 1),
            "reussite_pct": round(float((t["net_pnl"] > 0).mean() * 100), 1) if len(t) else None, "t_moyenne_journaliere": round(tstat, 2),
            "part_des_pertes_brutes_du_portefeuille_pct": round(float(t.loc[t["net_pnl"] < 0, "net_pnl"].sum() / total_loss * 100), 1) if total_loss < 0 else None,
        })
    return rows


def main() -> None:
    if OUT.exists() and any(OUT.iterdir()):
        raise SystemExit(f"{OUT} existe déjà : les résultats publiés ne sont jamais réécrits")
    OUT.mkdir(parents=True)
    rng = np.random.default_rng(SEED)
    datasets = load_armand_datasets(ARMAND_SYMBOLS)
    btc = datasets["BTC"].bars_5m["close"]
    btc.index = btc.index.tz_convert(None)
    result: dict = {"engine": ARMAND_ENGINE_VERSION, "protocol": "EXP-0015", "unit_usd": UNIT, "period": [START, END]}

    # 0. the engine reproduces the published 5.2.1 runs of EXP-0014 (the change of 5.2.2 cannot touch them)
    pub = json.loads((V521 / "exp_0014_armand_results.json").read_text(encoding="utf-8"))
    rep = run_armand_backtest(datasets, original_v52_config(), start=START, end=END, initial_capital=10_000.0)
    p = pub["primary_variants"]["V5.2-ORIG"]["summary"]
    result["reproduction_5_2_1"] = {"trades": [p["trades"], rep.summary["trades"]], "end_equity": [p["end_equity"], rep.summary["end_equity"]],
                                    "identique": p["trades"] == rep.summary["trades"] and abs(p["end_equity"] - rep.summary["end_equity"]) < 0.01}
    print("reproduction 5.2.1 :", result["reproduction_5_2_1"], flush=True)

    # 1. decomposition of the compounded runs of EXP-0014 (5.2.1), and the double-counting check
    dec, checks = [], {}
    for f in sorted(V521.glob("V5.2-*_trades.csv")):
        name = f.name.replace("_trades.csv", "")
        df = pd.read_csv(f)
        dec.append(decomposition(name + " (composé, 5.2.1)", df))
        checks[name] = double_count_check(df)
    result["controle_double_comptage"] = checks

    # 2. ablations in the research unit, nominal and without costs
    zero = zero_cost_instruments()
    runs, dailies, trades_by = {}, {}, {}
    for regime in ("nominal", "sans_couts"):
        for rid, (label, mods) in ABLATIONS.items():
            if regime == "sans_couts" and rid == "B13":
                continue
            cfg = replace(original_v52_config(), variant_id=f"{rid}-{regime}", sizing_capital=UNIT, **mods)
            if regime == "sans_couts":
                cfg = replace(cfg, enable_funding=False)
            rep = run_armand_backtest(datasets, cfg, start=START, end=END, initial_capital=BIG, instruments=zero if regime == "sans_couts" else None)
            t = pd.DataFrame(rep.trades)
            d = daily(t)
            key = f"{rid}|{regime}"
            runs[key] = {"id": rid, "composant": label, "regime": regime, **run_metrics(t, d, rng, rep.summary)}
            dailies[key], trades_by[key] = d, t
            if len(t):
                dec.append(decomposition(f"{rid} {regime} (taille fixe)", t))
            print(key, runs[key]["net_pct_unite"], runs[key]["ic95_moyenne_journaliere"], flush=True)
    for key, r in runs.items():
        base = dailies[f"B0|{r['regime']}"]
        diff = (dailies[key] - base).to_numpy()
        lo, hi = boot_ci(diff, rng)
        r["difference_moyenne_journaliere_vs_B0"] = round(float(diff.mean()), 4)
        r["ic95_difference"] = [round(lo, 4), round(hi, 4)]
        r["lecture"] = ("référence" if r["id"] == "B0" else "retrait améliore (composant nuisible)" if lo > 0
                        else "retrait dégrade (composant utile)" if hi < 0 else "indéterminé")
    result["ablations"] = list(runs.values())
    result["decomposition"] = dec

    # 3. horizons, best windows, instruments
    result["horizons_B0_nominal"] = horizons(dailies["B0|nominal"], trades_by["B0|nominal"])
    result["horizons_B12_placebo_nominal"] = horizons(dailies["B12|nominal"], trades_by["B12|nominal"])
    result["horizons_B0_sans_couts"] = horizons(dailies["B0|sans_couts"], trades_by["B0|sans_couts"])
    result["meilleures_fenetres_7j_B0"] = best_windows(dailies["B0|nominal"], trades_by["B0|nominal"], btc)
    result["meilleures_fenetres_7j_B12"] = best_windows(dailies["B12|nominal"], trades_by["B12|nominal"], btc)
    eq = pd.read_csv(V521 / "V5.2-ORIG_equity_daily.csv")
    r = eq["equity"].pct_change().dropna() * 100
    alive = r[eq["equity"].iloc[1:].to_numpy() > 100]
    result["compte_compose_5_2_1_jours_actifs"] = {"jours": int(len(alive)), "jours_positifs_pct": round(float((alive > 0).mean() * 100), 1),
                                                    "meilleur_jour_pct": round(float(alive.max()), 2), "pire_jour_pct": round(float(alive.min()), 2),
                                                    "median_pct": round(float(alive.median()), 2)}
    result["instruments"] = instruments(trades_by["B0|nominal"], "nominal") + instruments(trades_by["B0|sans_couts"], "sans_couts")

    pd.DataFrame(result["ablations"]).to_csv(OUT / "ablations.csv", index=False)
    pd.DataFrame(dec).to_csv(OUT / "decomposition.csv", index=False)
    pd.DataFrame(result["instruments"]).to_csv(OUT / "instruments.csv", index=False)
    pd.DataFrame(dailies).to_csv(OUT / "daily_pct_unite.csv")
    (OUT / "diagnostic.json").write_text(json.dumps(result, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    print(f"écrit : {OUT}")


if __name__ == "__main__":
    main()
