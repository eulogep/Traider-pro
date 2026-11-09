#!/usr/bin/env python3
"""Tableau de suivi d'une session d'ATO Gold Pilot : capital, positions, P&L, ordres, erreurs. Lit les fichiers de la session, ne touche à rien.

    cd quant && .venv/bin/python -W ignore ../mt5/session_report.py pilot_base_2024

Écrit results/gold/<nom>_report.html, autonome et sans réseau. Tout vient du journal, de la courbe de capital et du rapport MT5 s'il existe.
"""

from __future__ import annotations

import csv
import html
import json
import sys
from collections import Counter
from pathlib import Path

OUT = Path(__file__).resolve().parent / "results" / "gold"
STATUS_LINE = "Techniquement fonctionnel. Rentabilité NON démontrée. Ceci n'est ni une validation, ni une promesse de gain."
VERDICTS = {"AUCUN_TRADE": "aucun trade, ce n'est pas un succès", "AUCUN_TRADE_ATTENDU": "aucun trade, comme l'exige ce scénario", "RAPPORT_ILLISIBLE": "rapport MT5 illisible, résultat non établi",
            "FONCTIONNEL_NON_RENTABLE": "techniquement fonctionnel, non rentable sur la période évaluée", "FONCTIONNEL_RESULTAT_POSITIF": "techniquement fonctionnel, résultat simulé positif sur cette période (ni validation, ni promesse)"}


def rows_of(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="latin-1", newline="") as f:
        return list(csv.DictReader(f))


def money(x: float | None) -> str:
    return "—" if x is None else f"{x:+,.2f}".replace(",", " ").replace(".", ",")


def plain(x: float | None) -> str:
    return "—" if x is None else f"{x:,.2f}".replace(",", " ").replace(".", ",")


def number(x: object) -> str:
    return "—" if x is None else str(x).replace(".", ",")


def curve_svg(points: list[dict], width: int = 960, height: int = 240) -> str:
    """Equity against time. Fewer than two points: nothing is drawn, rather than a misleading flat line."""
    values = [float(p["equity"]) for p in points]
    if len(values) < 2:
        return "<p>Courbe indisponible : moins de deux relevés.</p>"
    low, high = min(values), max(values)
    span = (high - low) or 1.0
    xy = [(round(i * width / (len(values) - 1), 1), round(height - 8 - (v - low) * (height - 16) / span, 1)) for i, v in enumerate(values)]
    line = " ".join(f"{x},{y}" for x, y in xy)
    return (f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="Équité de {plain(values[0])} à {plain(values[-1])}"><polyline points="{line}" fill="none" stroke="var(--line)" stroke-width="1.5"/></svg>'
            f'<div class="axis"><span>{html.escape(points[0]["time_server"][:10])}</span><span>min {plain(low)} · max {plain(high)}</span><span>{html.escape(points[-1]["time_server"][:10])}</span></div>')


def summary_cards(run: dict | None, equity: list[dict], status: dict | None) -> list[tuple[str, str]]:
    s = (run or {}).get("summary") or {}
    last = float(equity[-1]["equity"]) if equity else (status or {}).get("equity")
    first = float(equity[0]["equity"]) if equity else None
    worst = max((float(p["drawdown_pct"]) for p in equity), default=None)
    return [("Équité", plain(last)), ("Résultat", money(s.get("net", (last - first) if last is not None and first is not None else None))),
            ("Drawdown max.", f"{number(s.get('equity_dd_pct', worst))} %"), ("Profit factor", number(s.get("pf"))), ("Trades", number(s.get("trades"))), ("Gagnants", f"{number(s.get('win_pct'))} %")]


def build(name: str) -> str:
    journal = rows_of(OUT / f"{name}_journal.csv")
    equity = rows_of(OUT / f"{name}_equity.csv")
    status_path, run_path = OUT / f"{name}_status.json", OUT / f"{name}.json"
    status = json.loads(status_path.read_text(encoding="latin-1")) if status_path.exists() else None
    run = json.loads(run_path.read_text(encoding="utf-8")) if run_path.exists() else None
    events = Counter(r["event"] for r in journal)
    refusals = Counter(x for r in journal if r["event"] == "REJECTED" for x in r["reason"].split(";") if x)
    errors = [r for r in journal if r["event"] == "EXEC_ERROR"]
    protections = [r for r in journal if r["event"] in ("HALT", "PROTECTION", "ALERT", "RESUME")]
    trades = ((run or {}).get("summary") or {}).get("proof", {}).get("trades", [])
    verdict = VERDICTS.get((run or {}).get("verdict"), "non contrôlée")
    failed = (run or {}).get("failed")
    positions = (status or {}).get("positions", [])

    def table(head: list[str], lines: list[list[str]], empty: str) -> str:
        if not lines:
            return f"<p class='empty'>{empty}</p>"
        return "<div class='scroll'><table><thead><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in ln) + "</tr>" for ln in lines) + "</tbody></table></div>"

    cards = "".join(f"<div class='card'><span>{k}</span><b>{html.escape(v)}</b></div>" for k, v in summary_cards(run, equity, status))
    order_rows = [[t["open"].replace("T", " "), "Achat" if t["side"] == "buy" else "Vente", plain(t["lots"]), plain(t["open_price"]), plain(t["sl"]), plain(t["tp"]), t["close"].replace("T", " "), plain(t["close_price"]), t["close_comment"], money(t["profit"] + t["swap"] + t["commission"])] for t in trades]
    shown = order_rows[-200:]
    return f"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>ATO Gold Pilot : {html.escape(name)}</title><style>
:root{{--bg:#fff;--fg:#1b1f24;--muted:#5b6470;--rule:#d9dee4;--line:#1f5fa8;--warn-bg:#fff4e0;--warn-fg:#7a4a00}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#14171b;--fg:#e8eaed;--muted:#a3acb7;--rule:#333a43;--line:#7fb2ee;--warn-bg:#3a2a10;--warn-fg:#ffd591}}}}
body{{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,sans-serif}}main{{max-width:1040px;margin:auto;padding:24px 16px 48px}}h1{{font-size:22px;margin:0 0 4px}}h2{{font-size:17px;margin:32px 0 8px}}
.warn{{background:var(--warn-bg);color:var(--warn-fg);padding:12px 16px;border-radius:6px;font-weight:600;margin:16px 0}}.muted,.empty{{color:var(--muted)}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:8px}}.card{{border:1px solid var(--rule);border-radius:6px;padding:10px 12px}}.card span{{display:block;color:var(--muted);font-size:13px}}.card b{{font-size:19px;font-variant-numeric:tabular-nums}}
svg{{width:100%;height:auto;display:block}}.axis{{display:flex;justify-content:space-between;color:var(--muted);font-size:13px;gap:8px}}.scroll{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-size:13px;font-variant-numeric:tabular-nums}}th,td{{text-align:left;padding:5px 8px;border-bottom:1px solid var(--rule);white-space:nowrap}}th{{color:var(--muted);font-weight:600}}
</style></head><body><main>
<h1>ATO Gold Pilot : {html.escape(name)}</h1><p class="muted">Version {html.escape(str((status or {}).get('version', '—')))} · {html.escape(str((status or {}).get('mode', 'mode inconnu')))} · dernière mise à jour {html.escape(str((status or {}).get('time_server', '—')))}</p>
<div class="warn">{STATUS_LINE}</div>
<p>État du robot : <b>{html.escape(str((status or {}).get('run_state', 'inconnu')))}</b>{' (' + html.escape(str(status.get('halt_reason'))) + ')' if status and status.get('halt_reason') else ''}. Contrôle de la session : <b>{html.escape(str(verdict))}</b>{'' if failed is None else f', {failed} contrôle(s) en échec'}.</p>
<div class="cards">{cards}</div>
<h2>Capital</h2>{curve_svg(equity)}
<h2>Positions ouvertes</h2>{table(['Ticket', 'Sens', 'Lots', 'Ouverture', 'Stop', 'Objectif', 'P&L'], [[p['ticket'], p['side'], plain(p['lots']), plain(p['open']), plain(p['sl']), plain(p['tp']), money(p['pnl'])] for p in positions], 'Aucune position ouverte.')}
<h2>Ordres et résultats{f' ({len(shown)} derniers sur {len(order_rows)})' if len(shown) < len(order_rows) else ''}</h2>{table(['Ouverture', 'Sens', 'Lots', 'Prix', 'Stop', 'Objectif', 'Clôture', 'Prix', 'Motif', 'Net'], shown, "Rapport MT5 absent : voir le journal.")}
<h2>Événements du journal</h2>{table(['Événement', 'Nombre'], [[k, v] for k, v in sorted(events.items())], 'Journal absent.')}
<h2>Refus d'entrée</h2>{table(['Motif', 'Nombre'], [[k, v] for k, v in refusals.most_common()], 'Aucun refus.')}
<h2>Erreurs d'exécution</h2>{table(['Heure', 'Motif', 'Détail'], [[r['time_server'], r['reason'], r['detail']] for r in errors[-100:]], "Aucune erreur d'exécution.")}
<h2>Protections et alertes</h2>{table(['Heure', 'Événement', 'Motif', 'Détail'], [[r['time_server'], r['event'], r['reason'], r['detail'][:90]] for r in protections[-100:]], 'Aucune.')}
</main></body></html>"""


if __name__ == "__main__":
    name = sys.argv[1]
    target = OUT / f"{name}_report.html"
    target.write_text(build(name), encoding="utf-8")
    print(target)
