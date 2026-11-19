"""Audit of 2026-11-19 — part 4: equity charts (plain SVG, no plotting library) and technical_readiness.json.

    cd quant && PYTHONPATH=src .venv/bin/python frontier/audit_2026-11-19/build_charts.py
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from ai_trader_optimizer.frontier import lab
from ai_trader_optimizer.frontier.data import REGISTRY_PATH
from ai_trader_optimizer.frontier.registry import Registry

OUT = Path(__file__).resolve().parent
CHARTS = OUT / "graphiques"


def svg(series: list[tuple[str, pd.Series, str]], title: str, unit: str, path: Path, zero: float | None = 0.0) -> None:
    w, h, ml, mr, mt, mb = 900, 360, 70, 20, 40, 40
    lo = min(float(s.min()) for _, s, _ in series)
    hi = max(float(s.max()) for _, s, _ in series)
    if zero is not None:
        lo, hi = min(lo, zero), max(hi, zero)
    pad = (hi - lo) * 0.05 or 1.0
    lo, hi = lo - pad, hi + pad
    t0 = min(s.index[0] for _, s, _ in series)
    t1 = max(s.index[-1] for _, s, _ in series)
    span = (t1 - t0).total_seconds() or 1.0
    x = lambda t: ml + (w - ml - mr) * (t - t0).total_seconds() / span  # noqa: E731
    y = lambda v: mt + (h - mt - mb) * (hi - v) / (hi - lo)  # noqa: E731
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" font-family="sans-serif" font-size="12">',
             f'<rect width="{w}" height="{h}" fill="white"/>', f'<text x="{ml}" y="22" font-size="15" font-weight="bold">{title}</text>']
    for i in range(6):
        v = lo + (hi - lo) * i / 5
        parts.append(f'<line x1="{ml}" x2="{w - mr}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="#e5e5e5"/>')
        parts.append(f'<text x="{ml - 6}" y="{y(v) + 4:.1f}" text-anchor="end" fill="#555">{v:,.0f}{unit}</text>'.replace(",", " "))
    if zero is not None:
        parts.append(f'<line x1="{ml}" x2="{w - mr}" y1="{y(zero):.1f}" y2="{y(zero):.1f}" stroke="#888" stroke-dasharray="4 3"/>')
    for year in range(t0.year, t1.year + 2):
        t = pd.Timestamp(f"{year}-01-01")
        if t0 <= t <= t1:
            parts.append(f'<line x1="{x(t):.1f}" x2="{x(t):.1f}" y1="{mt}" y2="{h - mb}" stroke="#f0f0f0"/><text x="{x(t):.1f}" y="{h - mb + 16}" text-anchor="middle" fill="#555">{year}</text>')
    for k, (label, s, color) in enumerate(series):
        pts = " ".join(f"{x(t):.1f},{y(float(v)):.1f}" for t, v in s.items())
        parts.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="1.6"/>')
        parts.append(f'<rect x="{ml + 10}" y="{mt + 6 + 16 * k}" width="12" height="3" fill="{color}"/><text x="{ml + 28}" y="{mt + 11 + 16 * k}">{label}</text>')
    parts.append("</svg>")
    path.write_text("\n".join(parts) + "\n", encoding="utf-8")


def main() -> None:
    CHARTS.mkdir(exist_ok=True)
    trials = {t["trial"]: t for t in Registry(REGISTRY_PATH).trials() if t["result"]}
    def cum(prefix: str) -> pd.Series:
        tid = next(k for k in trials if k.startswith(prefix))
        t = trials[tid]
        return lab._daily(t["dataset"], "dev", tid, t["result"].get("daily_sha256")).cumsum() * 100.0
    svg([("ETH, cassure du range d'ouverture (d9deabff)", cum("d9deabff"), "#c0392b"),
         ("ETH, balayage fin de New York (b1e3afc7)", cum("b1e3afc7"), "#2471a3"),
         ("BTC, Bollinger (c3088596)", cum("c3088596"), "#7d3c98")],
        "Crypto : gain cumulé au coût stressé, % du capital initial (simulation, DEV)", " %", CHARTS / "crypto_meilleures.svg")
    svg([("Or, momentum Asie → Londres (a9067ccd)", cum("a9067ccd"), "#b9770e"),
         ("Or, cassure du range d'ouverture (66d4ad23)", cum("66d4ad23"), "#c0392b"),
         ("Portefeuille, bande de bruit (22bd26c0)", cum("22bd26c0"), "#1e8449")],
        "Or et portefeuille : gain cumulé au coût stressé, % du capital initial (simulation, DEV)", " %", CHARTS / "or_et_portefeuille.svg")
    curves = json.loads((OUT / "mt5_balance_curves.json").read_text(encoding="utf-8"))
    def bal(key_part: str) -> pd.Series:
        k = next(k for k in curves if key_part in k)
        return pd.Series(curves[k]["solde_usd"], index=pd.to_datetime(curves[k]["dates"]))
    svg([("Gold Grid V3.70, réglage 4/0 : 2025", bal("V3.70 (Quantum Queen), réglage sélectionné 4/0, validation"), "#1e8449"),
         ("Gold Grid V3.70, même réglage : 2026", bal("V3.70 (Quantum Queen), réglage sélectionné 4/0, final"), "#c0392b")],
        "Robot commercial Gold Grid V3.70 : solde en USD, dépôt 10 000 (Strategy Tester)", " $", CHARTS / "gold_grid_v370_2025_2026.svg", zero=10_000)
    svg([(f"Pilot 0.3.x, {y}", bal(lbl), c) for y, lbl, c in (("2023", "Pilot 0.3.1 (même stratégie), 2023", "#c0392b"), ("2024", "Pilot 0.3.1 (même stratégie), 2024", "#b9770e"),
                                                              ("2025", "Pilot 0.3.0, répétition en ticks réels, 2025", "#2471a3"), ("2026", "Pilot 0.3.0, répétition en ticks réels, 2026", "#1e8449"))],
        "ATO Gold Pilot : solde en USD, dépôt 10 000 chaque année (Strategy Tester)", " $", CHARTS / "ato_gold_pilot.svg", zero=10_000)
    print("graphiques :", sorted(p.name for p in CHARTS.glob("*.svg")))


if __name__ == "__main__":
    main()
