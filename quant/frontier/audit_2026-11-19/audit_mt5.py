"""Audit of 2026-11-19 — part 3: every MetaTrader 5 Strategy Tester report of the project, read deal by deal.

    cd quant && PYTHONPATH=src .venv/bin/python frontier/audit_2026-11-19/audit_mt5.py

Read-only. Sources (none is modified):
  - commercial robots: <main copy>/mt5/results/external/*.htm and grid_selection.jsonl / validation.jsonl (summaries)
  - ATO Gold 0.1.1 and Pilot 0.3.1: <main copy>/mt5/results/gold/*.htm and the Pilot's hourly equity files
  - v0.2 S1/S2/S3: <worktree v02>/mt5/results/gold/*.htm ; v0.3 H1/H3: <worktree v03>/mt5/results/gold/*.htm
Every report is read with the project's own parser (external_lab.mt5_report). Money is in the report's currency
(USD), from its initial deposit. A "trade" is a closing deal, as MT5 counts it. Balance-based figures ignore floating
losses: the equity drawdown is taken from MT5's own summary, and from the Pilot's hourly equity file where it exists.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from ai_trader_optimizer.external_lab.mt5_report import read_members

OUT = Path(__file__).resolve().parent
DEV = Path("/Users/eulogemabiala/Desktop/Developer")
MAIN, V02, V03 = DEV / "traider pro" / "mt5" / "results", DEV / "traider-pro-v02" / "mt5" / "results", DEV / "traider-pro-v03" / "mt5" / "results"

RUNS = []  # (group, label, path)
for y in ("2023", "2024"):
    RUNS.append(("ATO Gold 0.1.1", f"ATO Gold EA 0.1.1, réglages par défaut, {y}", MAIN / "gold" / f"gold_base_{y}.htm"))
    RUNS.append(("ATO Gold Pilot 0.3.1", f"Pilot 0.3.1 (même stratégie), {y}", MAIN / "gold" / f"pilot_base_{y}.htm"))
for y in ("2025", "2026"):
    RUNS.append(("ATO Gold Pilot 0.3.0", f"Pilot 0.3.0, répétition en ticks réels, {y}", MAIN / "gold" / f"pilot_rehearsal_{y}.htm"))
for y in ("2020", "2021", "2022", "2023", "2024"):
    RUNS.append(("v0.2 S1 (EXP-0001)", f"S1 achat pendant l'Asie, {y}", V02 / "gold" / f"v02_s1_{y}.htm"))
for s, name in (("s2", "S2 repli dans la tendance (EXP-0002)"), ("s3", "S3 cassure du range asiatique (EXP-0003)")):
    for y in ("2023", "2024"):
        RUNS.append((f"v0.2 {name}", f"{name.split(' (')[0]}, {y}", V02 / "gold" / f"v02_{s}_{y}.htm"))
for h, name in (("h1", "H1 momentum lent (EXP-0004)"), ("h3", "H3 exposition gérée par la volatilité (EXP-0005)")):
    for y in ("2020", "2021", "2022", "2023", "2024"):
        RUNS.append((f"v0.3 {name}", f"{name.split(' (')[0]}, {y}", V03 / "gold" / f"v03_{h}_{y}.htm"))
for robot, name in (("v370", "Gold Grid Strategy V3.70 (Quantum Queen)"), ("x41", "Gold Grid X V4.1")):
    for y in ("2023", "2024"):
        RUNS.append((name, f"{name}, réglage de référence 3/0, {y}", MAIN / "external" / f"grid_{robot}_{y}_InpAutoLotsValue3_InpDDMode0.htm"))
    RUNS.append((name, f"{name}, réglage sélectionné 4/0, validation 2025", MAIN / "external" / f"validation_{robot}.htm"))
    RUNS.append((name, f"{name}, réglage sélectionné 4/0, final 2026-01 → 10", MAIN / "external" / f"final_{robot}.htm"))
for f in sorted((MAIN / "external").glob("grid_gold_2024_*.htm")):
    import re
    v = dict(re.findall(r"([A-Za-z]+?)(\d+p\d+)", f.stem.replace("grid_gold_2024_", "")))
    cfg = f"lot initial {v['InitialLotSize'].replace('p', ',')}, multiplicateur {v['SteppedLotMultiplier'].replace('p', ',')}, perte latente max {v['MaxFloatingLossPercent'].replace('p', ',')} %"
    RUNS.append(("Gold EA (commercial)", f"Gold EA, {cfg}, 2024 (modèle OHLC M1)", f))


def read(path: Path):
    rep = max(read_members(path.name, path.read_bytes())[0], key=lambda r: len(r.deals))
    return rep, sorted(rep.deals, key=lambda d: (d.time, d.seq))


def analyse(group: str, label: str, path: Path) -> tuple[dict, pd.Series, list[dict]]:
    rep, deals = read(path)
    deposit = next((d.profit for d in deals if d.kind == "balance"), None)
    closing = [d for d in deals if d.kind in ("buy", "sell") and d.direction in ("out", "inout")]
    res = np.array([d.profit + d.swap + d.commission for d in closing])
    period = rep.metadata.get("Period", "")
    start = pd.Timestamp(period.split("(")[1].split(" - ")[0].replace(".", "-")) if "(" in period else pd.Timestamp(deals[0].time.date())
    end = pd.Timestamp(period.split(" - ")[1].rstrip(")").replace(".", "-")) if "(" in period else pd.Timestamp(deals[-1].time.date())
    days = pd.bdate_range(start, end)
    pnl = pd.Series(res, index=pd.DatetimeIndex([pd.Timestamp(d.time).tz_localize(None).normalize() for d in closing])).groupby(level=0).sum() if len(res) else pd.Series(dtype=float)
    daily = pnl.reindex(days.union(pnl.index), fill_value=0.0).sort_index()
    bal = deposit + daily.cumsum()
    peak = bal.cummax()
    dd_bal = float(((peak - bal) / peak).max() * 100)
    under = bal < peak - 1e-9
    longest = cur = 0
    for u in under:
        cur = cur + 1 if u else 0
        longest = max(longest, cur)
    worst_n = cur_n = 0
    worst_sum = cur_sum = 0.0
    for v in res:
        cur_n, cur_sum = (cur_n + 1, cur_sum + v) if v < 0 else (0, 0.0)
        if cur_n > worst_n:
            worst_n, worst_sum = cur_n, cur_sum
    eq = rep.summary.get("equity_dd_maximal", {})
    lots = [d.volume for d in deals if d.kind in ("buy", "sell") and d.direction == "in"]
    stop_out = sum(1 for d in deals if d.direction in ("out", "inout") and ((d.comment or "").lower().startswith("so ") or "stop out" in (d.comment or "").lower()))
    so_days = sorted({str(pd.Timestamp(d.time).date()) for d in deals if d.direction in ("out", "inout") and (d.comment or "").lower().startswith("so ")})
    months = daily.resample("ME").sum()
    act = months[months != 0]
    row = {"groupe": group, "essai": label, "fichier": str(path), "periode": f"{start.date()} → {end.date()}", "capital_initial_usd": deposit,
           "capital_final_usd": round(deposit + res.sum(), 2), "net_usd": round(float(res.sum()), 2), "net_pct": round(float(res.sum()) / deposit * 100, 2),
           "trades": int(len(res)), "taux_reussite_pct": round(float((res > 0).mean()) * 100, 1) if len(res) else None,
           "profit_factor": round(float(res[res > 0].sum() / -res[res < 0].sum()), 3) if (res < 0).any() else None,
           "gain_moyen_usd": round(float(res[res > 0].mean()), 2) if (res > 0).any() else None,
           "perte_moyenne_usd": round(float(res[res < 0].mean()), 2) if (res < 0).any() else None,
           "esperance_usd": round(float(res.mean()), 2) if len(res) else None, "plus_forte_perte_usd": round(float(res.min()), 2) if len(res) else None,
           "plus_fort_gain_usd": round(float(res.max()), 2) if len(res) else None, "pire_serie_pertes": worst_n, "perte_pire_serie_usd": round(worst_sum, 2),
           "drawdown_solde_pct": round(dd_bal, 2), "drawdown_equite_mt5_pct": eq.get("pct"), "plus_longue_baisse_jours_ouvres": longest,
           "lots_max_par_ordre": max(lots) if lots else None, "clotures_stop_out": stop_out, "jours_stop_out": ",".join(so_days),
           "mois_avec_resultat": int(len(act)), "mois_positifs": int((act > 0).sum()), "meilleur_mois_usd": round(float(act.max()), 2) if len(act) else None,
           "pire_mois_usd": round(float(act.min()), 2) if len(act) else None, "meilleur_mois": str(act.idxmax().date()) if len(act) else None,
           "pire_mois": str(act.idxmin().date()) if len(act) else None, "qualite_historique": rep.metadata.get("History Quality")}
    hz = []
    for name, spec in (("1 jour", 1), ("1 semaine", "W-SUN"), ("1 mois", "ME"), ("3 mois", "QE")):
        p = daily.groupby(np.arange(len(daily))).sum() if spec == 1 else daily.resample(spec).sum()
        a = p[p != 0]
        hz.append({"groupe": group, "essai": label, "horizon": name, "periodes_avec_resultat": int(len(a)), "positives": int((a > 0).sum()),
                   "negatives": int((a < 0).sum()), "pct_positives": round(float((a > 0).mean()) * 100, 1) if len(a) else None,
                   "moyenne_usd": round(float(a.mean()), 2) if len(a) else None, "mediane_usd": round(float(a.median()), 2) if len(a) else None,
                   "meilleure_usd": round(float(a.max()), 2) if len(a) else None, "pire_usd": round(float(a.min()), 2) if len(a) else None})
    for n in (5, 21, 63):
        r = daily.rolling(n).sum().dropna()
        hz.append({"groupe": group, "essai": label, "horizon": f"glissant {n} jours ouvrés (corrélé)", "periodes_avec_resultat": int(len(r)),
                   "positives": int((r > 0).sum()), "negatives": int((r < 0).sum()), "pct_positives": round(float((r > 0).mean()) * 100, 1),
                   "moyenne_usd": round(float(r.mean()), 2), "mediane_usd": round(float(r.median()), 2), "meilleure_usd": round(float(r.max()), 2),
                   "pire_usd": round(float(r.min()), 2)})
    return row, bal, hz


def pilot_equity() -> list[dict]:
    """Floating results of the Pilot: hourly equity written by the robot itself (includes open positions)."""
    out = []
    for f in sorted((MAIN / "gold").glob("pilot_*_equity.csv")):
        if not any(k in f.stem for k in ("base", "rehearsal")):
            continue
        e = pd.read_csv(f, parse_dates=["time_server"], date_format="%Y.%m.%d %H:%M:%S")
        eq, bal = e["equity"], e["balance"]
        floating = eq - bal
        dd = ((eq.cummax() - eq) / eq.cummax()).max() * 100
        out.append({"fichier": f.name, "points_horaires": len(e), "equite_min_usd": round(float(eq.min()), 2), "equite_max_usd": round(float(eq.max()), 2),
                    "pire_perte_latente_usd": round(float(floating.min()), 2), "drawdown_equite_pct": round(float(dd), 2),
                    "equite_finale_usd": round(float(eq.iloc[-1]), 2)})
    return out


def deposits() -> list[dict]:
    """Initial deposit of EVERY report found in the three worktrees: is there any run started with about 50?"""
    out = []
    for root in (MAIN, V02, V03):
        for f in sorted(root.rglob("*.htm")):
            try:
                rep, _ = read(f)
            except Exception as exc:  # noqa: BLE001 — a report that cannot be read is listed, not skipped
                out.append({"fichier": str(f), "depot": None, "erreur": type(exc).__name__})
                continue
            out.append({"fichier": str(f), "depot": rep.metadata.get("Initial Deposit"), "devise": rep.summary.get("currency", {}).get("raw"),
                        "net": rep.summary.get("net_profit", {}).get("value")})
    return out


def main() -> None:
    rows, curves, hz = [], {}, []
    for group, label, path in RUNS:
        if not path.exists():
            rows.append({"groupe": group, "essai": label, "fichier": str(path), "erreur": "rapport absent"})
            continue
        r, bal, h = analyse(group, label, path)
        rows.append(r)
        hz += h
        curves[label] = {"dates": [str(i.date()) for i in bal.index[::5]], "solde_usd": [round(float(v), 2) for v in bal.iloc[::5]]}
    pd.DataFrame(rows).to_csv(OUT / "mt5_runs_performance.csv", index=False)
    pd.DataFrame(hz).to_csv(OUT / "mt5_runs_horizons.csv", index=False)
    (OUT / "mt5_balance_curves.json").write_text(json.dumps(curves, ensure_ascii=False) + "\n", encoding="utf-8")
    pd.DataFrame(pilot_equity()).to_csv(OUT / "pilot_equity_floating.csv", index=False)
    # every commercial configuration of the selection grid, figures from the project's reconciled summaries
    sel = [json.loads(x) for x in (MAIN / "external" / "grid_selection.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    val = [json.loads(x) for x in (MAIN / "external" / "validation.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    flat = []
    for e in sel + val:
        s = e.get("summary") or {}
        flat.append({"robot": e.get("robot"), "etape": e.get("stage", "sélection"), "reglage": json.dumps(e.get("config"), sort_keys=True),
                     "annee": e.get("year") or f"{e.get('from')} → {e.get('to')}", "net_usd": s.get("net"), "final_usd": s.get("final"), "trades": s.get("trades"),
                     "taux_reussite_pct": s.get("win_pct"), "profit_factor": s.get("pf"), "gain_moyen_usd": s.get("avg_win"), "perte_moyenne_usd": s.get("avg_loss"),
                     "drawdown_equite_pct": s.get("equity_dd_pct"), "positions_simultanees_max": s.get("max_positions"), "lots_max": s.get("max_lots"),
                     "verdict_audit": s.get("verdict"), "signaux": ",".join(s.get("flags") or []), "fin_anticipee": s.get("ends_early")})
    pd.DataFrame(flat).to_csv(OUT / "commercial_robots_all_configs.csv", index=False)
    dep = deposits()
    pd.DataFrame(dep).to_csv(OUT / "mt5_reports_deposits.csv", index=False)
    print(f"{len(rows)} rapports analysés ; {len(flat)} réglages commerciaux ; {len(dep)} rapports inventoriés")


if __name__ == "__main__":
    main()
