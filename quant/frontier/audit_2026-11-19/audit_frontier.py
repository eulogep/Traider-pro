"""Audit of 2026-11-19 — part 1: every recorded Frontier trial, re-read from the chained registry and its daily series.

    cd quant && PYTHONPATH=src .venv/bin/python frontier/audit_2026-11-19/audit_frontier.py

Read-only: nothing is re-measured, nothing is written to the registry. Every figure comes from
  - quant/frontier/registry/trials.jsonl (result of each trial: totals at nominal / stressed / severe costs, trades,
    win rate, profit factor, exits, by-year), chain verified on read;
  - quant/data/frontier/results/<dataset>/dev/<trial>.parquet (daily return at STRESSED costs, fraction of the
    initial capital, non-compounded, booked on the exit day), fingerprint verified on read;
  - the judgement files of quant/frontier/reports (criteria D1-D8 of the original protocol).
Units are the original ones: % of the initial capital, at 0.5 % of capital risked per trade (intraday families) or
10 % target volatility per instrument (FX trend family). No capital in euros or dollars is assumed.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from ai_trader_optimizer.frontier import lab
from ai_trader_optimizer.frontier.data import REGISTRY_PATH
from ai_trader_optimizer.frontier.registry import Registry

OUT = Path(__file__).resolve().parent
REPORTS = REGISTRY_PATH.parents[1] / "reports"
JUDGEMENTS = {"XAUUSD_M1_mqdemo": "2026-11-13_XAUUSD_dev_criblage_2.json", "BTCUSDT_5m_binance": "2026-11-13_BTCUSDT_dev_criblage_2.json",
              "ETHUSDT_5m_binance": "2026-11-13_ETHUSDT_dev_criblage_2.json", "PF3_XAU_BTC_ETH": "2026-11-12_PF3_dev_criblage_1.json",
              "FX7_D_ecb": "2026-11-13_FX7_dev_tendance_1.json"}
SHORT = {"XAUUSD_M1_mqdemo": "Or", "BTCUSDT_5m_binance": "BTC", "ETHUSDT_5m_binance": "ETH", "PF3_XAU_BTC_ETH": "Portefeuille or+BTC+ETH",
         "FX7_D_ecb": "Change, 7 paires"}
FAMILY_FR = {"orb_sessions": "Cassure du range d'ouverture", "sweep_ny_asia": "Balayage fin de New York pendant l'Asie (EXP-0008 / RL-0002)",
             "sweep_asia_london": "Balayage du range asiatique par Londres (RL-0001)", "sweep_london_ny": "Balayage de Londres par New York",
             "sweep_prevday": "Balayage des extrêmes de la veille", "imom_settle": "Momentum intrajournalier, fixation COMEX",
             "imom_close": "Momentum intrajournalier, fin de séance", "imom_asia_london": "Momentum Asie → Londres",
             "imom_london_ny": "Momentum Londres → New York", "tod_windows": "Fenêtres horaires fixes", "noise_band": "Bande de bruit, adaptation à stop fixe",
             "noise_faithful": "Bande de bruit, règle publiée", "meanrev_rsi2": "Retour à la moyenne RSI(2)", "meanrev_boll": "Retour à la moyenne Bollinger",
             "tsmom_fx": "Suivi de tendance (momentum en série temporelle)"}
CRIT_FR = {"D1": "trop peu de trades", "D2": "significativité insuffisante (t < 2,5 ou Sharpe déflaté < 0,90)", "D3": "instable dans le temps",
           "D4": "pas mieux que le hasard ou que la dérive", "D5": "réglage isolé (voisins de grille faibles)", "D6": "échec du walk-forward",
           "D7": "perd au coût sévère", "D8": "drawdown > 12 % ou pire jour < −3 %"}
# Non-overlapping horizons. Integers = blocks of N consecutive trading days of the series; strings = calendar periods.
HORIZONS = [("1 jour", 1), ("2 jours", 2), ("5 jours de bourse", 5), ("1 semaine", "W-SUN"), ("2 semaines", "2W-SUN"), ("1 mois", "M"),
            ("3 mois", "Q"), ("6 mois", "6M"), ("1 an", "Y"), ("période entière", None)]
ROLLING = [("2 jours", 2), ("5 jours de bourse", 5), ("1 mois (21 j.)", 21), ("3 mois (63 j.)", 63), ("6 mois (126 j.)", 126), ("1 an (252 j.)", 252)]


def load_trials() -> tuple[list[dict], dict[str, pd.Series], dict[str, dict]]:
    reg = Registry(REGISTRY_PATH)
    trials = [t for t in reg.trials() if t["result"] is not None]
    daily = {t["trial"]: lab._daily(t["dataset"], t["role"], t["trial"], t["result"].get("daily_sha256")) for t in trials}  # fingerprint checked
    rows = {}
    for name in JUDGEMENTS.values():
        for r in json.loads((REPORTS / name).read_text(encoding="utf-8"))["rows"]:
            rows[r["trial"]] = r
    missing = [t["trial"] for t in trials if t["trial"] not in rows]
    if missing:
        raise SystemExit(f"{len(missing)} essais sans jugement enregistré")
    return trials, daily, rows


def periods(d: pd.Series, spec) -> pd.Series:
    if spec is None:
        return pd.Series([d.sum()], index=[d.index[-1]])
    if isinstance(spec, int):
        return d.groupby(np.arange(len(d)) // spec).sum()
    if spec == "6M":
        return d.groupby([d.index.year, (d.index.month - 1) // 6]).sum()
    return d.resample(spec.replace("M", "ME").replace("Q", "QE").replace("Y", "YE") if spec in ("M", "Q", "Y") else spec).sum()


def drawdown(d: pd.Series) -> dict:
    """Depth (points of % of initial capital), duration of the longest stay under a previous peak, recovery."""
    cum = d.cumsum() * 100.0
    peak = cum.cummax().clip(lower=0.0)
    under = cum < peak - 1e-12
    depth = float((peak - cum).max()) if len(cum) else 0.0
    longest, start, run_start = pd.Timedelta(0), None, None
    for ts, u in under.items():
        if u and run_start is None:
            run_start = ts
        if not u and run_start is not None:
            if ts - run_start > longest:
                longest, start = ts - run_start, run_start
            run_start = None
    open_run = run_start is not None
    if open_run and cum.index[-1] - run_start > longest:
        longest, start = cum.index[-1] - run_start, run_start
    trough = (peak - cum).idxmax() if depth > 0 else None
    episodes = int(((peak - cum) >= 2.0).astype(int).diff().clip(lower=0).sum())
    return {"max_dd_pts": round(depth, 3), "max_dd_trough": None if trough is None else str(trough.date()),
            "longest_underwater_days": int(longest.days), "longest_underwater_start": None if start is None else str(start.date()),
            "ends_underwater": bool(under.iloc[-1]) if len(under) else False, "dd_episodes_over_2pts": episodes,
            "final_pct": round(float(cum.iloc[-1]), 3) if len(cum) else 0.0}


def horizon_table(d: pd.Series) -> list[dict]:
    out = []
    for label, spec in HORIZONS:
        p = periods(d, spec) * 100.0
        active = p[p != 0]
        out.append({"horizon": label, "type": "non chevauchantes", "periods": int(len(p)), "with_result": int(len(active)),
                    "positive": int((p > 0).sum()), "negative": int((p < 0).sum()), "flat": int((p == 0).sum()),
                    "pct_positive_of_active": round(float((active > 0).mean()) * 100, 1) if len(active) else None,
                    "mean_pct": round(float(p.mean()), 4), "median_pct": round(float(p.median()), 4),
                    "best_pct": round(float(p.max()), 3), "worst_pct": round(float(p.min()), 3),
                    "best_period": str(p.idxmax()), "worst_period": str(p.idxmin())})
    for label, n in ROLLING:
        if len(d) < n:
            continue
        r = d.rolling(n).sum().dropna() * 100.0
        out.append({"horizon": label, "type": "glissantes (corrélées, non indépendantes)", "periods": int(len(r)), "with_result": int((r != 0).sum()),
                    "positive": int((r > 0).sum()), "negative": int((r < 0).sum()), "flat": int((r == 0).sum()),
                    "pct_positive_of_active": round(float((r[r != 0] > 0).mean()) * 100, 1) if (r != 0).any() else None,
                    "mean_pct": round(float(r.mean()), 4), "median_pct": round(float(r.median()), 4), "best_pct": round(float(r.max()), 3),
                    "worst_pct": round(float(r.min()), 3), "best_period": f"fin {r.idxmax().date()}", "worst_period": f"fin {r.idxmin().date()}"})
    return out


def streaks(signs: np.ndarray) -> tuple[int, int]:
    best_w = best_l = cur_w = cur_l = 0
    for s in signs:
        cur_w, cur_l = (cur_w + 1, 0) if s > 0 else (0, cur_l + 1) if s < 0 else (cur_w, cur_l)
        best_w, best_l = max(best_w, cur_w), max(best_l, cur_l)
    return best_w, best_l


def main() -> None:
    trials, daily, judged = load_trials()
    summary, dds, reasons = [], [], []
    for t in trials:
        r, m, j, d = t["result"], t["result"]["metrics"], judged[t["trial"]], daily[t["trial"]]
        years = max((d.index[-1] - d.index[0]).days / 365.25, 1e-9)
        months = periods(d, "M") * 100
        wk_w, wk_l = streaks(np.sign(periods(d, "W-SUN").to_numpy()))
        dd = drawdown(d)
        failed = [k for k, v in j["checks"].items() if not v]
        roll63 = d.rolling(63).sum() * 100 if len(d) >= 63 else pd.Series(dtype=float)
        roll21 = d.rolling(21).sum() * 100 if len(d) >= 21 else pd.Series(dtype=float)
        row = {"trial": t["trial"], "dataset": SHORT[t["dataset"]], "dataset_id": t["dataset"], "family": t["family"], "family_fr": FAMILY_FR.get(t["family"], t["family"]),
               "hypothesis": t.get("hypothesis"), "params": json.dumps(t["params"], ensure_ascii=False, sort_keys=True), "code_commit": t.get("commit"),
               "period_start": str(d.index[0].date()), "period_end": str(d.index[-1].date()), "years": round(years, 2),
               "units": r.get("units", "% du capital initial ; 0,5 % risqué par trade"),
               "trades_or_changes": m.get("trades"), "win_rate_pct": None if m.get("win_rate") is None or "units" in r else round(m["win_rate"] * 100, 1),
               "profit_factor": m.get("profit_factor"), "mean_r_per_trade": m.get("mean_r") if "units" not in r else None,
               "net_nominal_pct": r["nominal"]["net_pct"], "net_stressed_pct": m["net_pct"], "net_severe_pct": r["severe"]["net_pct"],
               "net_stressed_pct_per_year": round(m["net_pct"] / years, 3), "t_nw": m["t_nw"], "sharpe_ann": m["sharpe_ann"], "dsr_protocol": j["dsr"],
               "dsr_exploratory_null_variance": j.get("dsr_null_variance"), "placebo_pct": r["placebo_pct"], "plateau": j.get("plateau"),
               "max_dd_pts": dd["max_dd_pts"], "worst_day_pct": m["worst_day_pct"], "years_positive": f"{m['years_positive']}/{m['years']}",
               "months_with_result": int((months != 0).sum()), "months_positive": int((months > 0).sum()),
               "pct_months_positive": round(float((months[months != 0] > 0).mean()) * 100, 1) if (months != 0).any() else None,
               "longest_losing_weeks": wk_l, "longest_winning_weeks": wk_w,
               "best_21d_pct": round(float(roll21.max()), 3) if len(roll21.dropna()) else None, "worst_21d_pct": round(float(roll21.min()), 3) if len(roll21.dropna()) else None,
               "best_63d_pct": round(float(roll63.max()), 3) if len(roll63.dropna()) else None, "best_63d_end": str(roll63.idxmax().date()) if len(roll63.dropna()) else None,
               "first_half_pct": m["first_half_pct"], "second_half_pct": m["second_half_pct"],
               "candidate_protocol": j["candidate"], "criteria_failed": ",".join(failed), "criteria_passed": j["passed"]}
        summary.append(row)
        dds.append({"trial": t["trial"], "dataset": SHORT[t["dataset"]], "family": t["family"], **dd})
        for c in failed:
            reasons.append({"trial": t["trial"], "dataset": SHORT[t["dataset"]], "family": t["family"], "criterion": c, "meaning": CRIT_FR[c],
                            "net_stressed_pct": m["net_pct"], "positive_stressed": m["net_pct"] > 0})
    s = pd.DataFrame(summary)
    s.to_csv(OUT / "performance_summary.csv", index=False)
    pd.DataFrame(dds).to_csv(OUT / "drawdown_analysis.csv", index=False)
    pd.DataFrame(reasons).to_csv(OUT / "rejection_reasons.csv", index=False)

    # ---- global table by market and family
    g = []
    for (ds, fam), x in s.groupby(["dataset", "family"], sort=True):
        failed_counts = pd.Series([c for v in x["criteria_failed"] for c in v.split(",") if c]).value_counts()
        g.append({"marché": ds, "famille": FAMILY_FR.get(fam, fam), "configurations": len(x), "positives_avant_couts": "non calculable",
                  "positives_cout_nominal": int((x.net_nominal_pct > 0).sum()), "positives_cout_stresse": int((x.net_stressed_pct > 0).sum()),
                  "positives_cout_severe": int((x.net_severe_pct > 0).sum()), "negatives_cout_stresse": int((x.net_stressed_pct < 0).sum()),
                  "pct_positives_stresse": round(float((x.net_stressed_pct > 0).mean()) * 100, 1),
                  "meilleur_net_stresse_pct": round(float(x.net_stressed_pct.max()), 2), "median_net_stresse_pct": round(float(x.net_stressed_pct.median()), 2),
                  "meilleur_t": round(float(x.t_nw.max()), 2), "candidats": int(x.candidate_protocol.sum()),
                  "causes_principales": "; ".join(f"{c} ({n})" for c, n in failed_counts.head(3).items())})
    G = pd.DataFrame(g)
    G.to_csv(OUT / "global_by_market_family.csv", index=False)
    tot = s.groupby("dataset").agg(configurations=("trial", "size"), pos_nominal=("net_nominal_pct", lambda v: int((v > 0).sum())),
                                   pos_stressed=("net_stressed_pct", lambda v: int((v > 0).sum())), pos_severe=("net_severe_pct", lambda v: int((v > 0).sum())),
                                   best_net=("net_stressed_pct", "max"), median_net=("net_stressed_pct", "median"), best_t=("t_nw", "max"),
                                   candidates=("candidate_protocol", "sum"), period_start=("period_start", "min"), period_end=("period_end", "max"))
    tot.to_csv(OUT / "global_by_market.csv")

    # ---- rankings A-F (descriptive, never advice). Annualised % so that periods of different lengths compare.
    base = s[s.trades_or_changes >= 150].copy()
    base_fx = s[s.dataset_id == "FX7_D_ecb"]
    pool = pd.concat([base, base_fx]).drop_duplicates("trial")
    rk = []
    def take(name, df, key, asc, why, n=10):
        for i, (_, r) in enumerate(df.sort_values(key, ascending=asc).head(n).iterrows(), 1):
            rk.append({"classement": name, "rang": i, "trial": r.trial, "marché": r.dataset, "famille": r.family_fr, "params": r.params,
                       "valeur": r[key], "mesure": why, "net_stresse_pct": r.net_stressed_pct, "net_par_an_pct": r.net_stressed_pct_per_year,
                       "t": r.t_nw, "dd_max_pts": r.max_dd_pts, "net_severe_pct": r.net_severe_pct, "criteres_echoues": r.criteria_failed,
                       "eligible_compte": "non"})
    take("A — plus profitables (net stressé par an)", pool, "net_stressed_pct_per_year", False, "% du capital par an, coût stressé")
    take("B — pertes maximales les plus faibles (net stressé > 0)", pool[pool.net_stressed_pct > 0], "max_dd_pts", True, "drawdown maximal, points de %")
    take("C — les plus régulièrement positives (≥ 24 mois actifs)", pool[pool.months_with_result >= 24], "pct_months_positive", False, "% de mois positifs")
    take("D — les plus résistantes aux coûts (net au coût sévère)", pool, "net_severe_pct", False, "% du capital au coût sévère")
    take("E — meilleur score statistique (t de Newey-West)", pool, "t_nw", False, "t")
    short = pool[(pool.net_stressed_pct <= 0) & pool.best_63d_pct.notna()]
    take("F — bonnes sur 3 mois, perdantes sur toute la période", short, "best_63d_pct", False, "meilleure fenêtre de 63 jours, % ; total ≤ 0")
    pd.DataFrame(rk).to_csv(OUT / "strategies_ranking.csv", index=False)

    # ---- short-term winners, long-term losers
    st = {}
    for ds, x in s.groupby("dataset"):
        neg = x[x.net_stressed_pct < 0]
        st[ds] = {"configurations": len(x), "negatives_total": len(neg), "negatives_with_a_positive_month": int((neg.months_positive > 0).sum()),
                  "negatives_with_a_63d_window_over_2pct": int((neg.best_63d_pct >= 2).sum()),
                  "negatives_with_a_63d_window_over_5pct": int((neg.best_63d_pct >= 5).sum()),
                  "positive_first_half_negative_total": int(((x.first_half_pct > 0) & (x.net_stressed_pct < 0)).sum()),
                  "negative_first_half_positive_total": int(((x.first_half_pct < 0) & (x.net_stressed_pct > 0)).sum())}
    (OUT / "short_vs_long.json").write_text(json.dumps(st, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    # ---- horizon tables for the configurations that matter (selection written in the report)
    pick = sorted(set(rk_t for rk_t in pd.DataFrame(rk).trial) | set(SELECTED))
    roll_rows = []
    for tid in pick:
        t = next(x for x in trials if x["trial"] == tid)
        for h in horizon_table(daily[tid]):
            roll_rows.append({"trial": tid, "dataset": SHORT[t["dataset"]], "family": t["family"], "params": json.dumps(t["params"], sort_keys=True), **h})
    pd.DataFrame(roll_rows).to_csv(OUT / "rolling_performance.csv", index=False)
    # chronology (quarterly cumulative) for the selected configurations
    chrono = {}
    for tid in pick:
        q = periods(daily[tid], "Q") * 100
        chrono[tid] = {"quarters": [str(i.date()) for i in q.index], "quarter_pct": [round(float(v), 3) for v in q], "cumulative_pct": [round(float(v), 3) for v in q.cumsum()]}
    (OUT / "chronology_quarterly.json").write_text(json.dumps(chrono, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(s)} essais ; {len(pick)} configurations détaillées ; fichiers écrits dans {OUT}")
    print(tot.to_string())


SELECTED = ["a9067ccd", "2d922575", "c3088596", "67ab8923", "b1e3afc7", "6ef1dd6f", "22bd26c0"]


if __name__ == "__main__":
    reg_ids = {t["trial"] for t in Registry(REGISTRY_PATH).trials()}
    SELECTED[:] = [next(x for x in reg_ids if x.startswith(p)) for p in SELECTED]
    main()
    del math
