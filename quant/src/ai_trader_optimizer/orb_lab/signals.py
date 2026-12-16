"""Telegram-style messages built from SIMULATED past trades. Text files only: no token, no chat, no network, no order.

Every message says it is a simulation, gives the stop first, and never tells anyone to trade.
"""

from __future__ import annotations

import pandas as pd

NAMES = {"tokyo": "Tokyo", "london": "Londres", "comex": "COMEX", "us": "New York", "utc": "00:00 UTC"}
OUTCOME = {"stop": "stop touché", "target": "objectif touché", "time": "sortie de fin de séance"}
HEADER = "🧪 SIMULATION — pas un conseil, aucun ordre envoyé"


def opening_message(symbol: str, session: str, trade: pd.Series, target_r: float, server_tz: str, risk_pct: float = 0.5) -> str:
    when = pd.Timestamp(trade["entry_ts"]).tz_localize(server_tz).tz_convert("Europe/Paris")
    side, entry, stop = int(trade["side"]), float(trade["entry"]), float(trade["stop"])
    if side not in (1, -1) or not stop > 0:
        raise ValueError("un signal sans stop n'est pas publiable")
    lines = [HEADER, f"{symbol} — cassure de la séance de {NAMES[session]}", f"{when:%d/%m/%Y %H:%M} (Paris)", f"Sens : {'ACHAT' if side > 0 else 'VENTE'} à {entry:.2f}",
             f"Stop : {entry - side * stop:.2f}", f"Objectif : {entry + side * target_r * stop:.2f}" if target_r > 0 else "Objectif : aucun, sortie en fin de séance",
             f"Risque simulé : {risk_pct:.1f} % du capital", "Cette méthode a été REJETÉE par nos tests : elle perd de l'argent après frais."]
    return "\n".join(lines)


def closing_message(symbol: str, trade: pd.Series, server_tz: str, risk_pct: float = 0.5) -> str:
    when = pd.Timestamp(trade["exit_ts"]).tz_localize(server_tz).tz_convert("Europe/Paris")
    r = float(trade["r"])
    return "\n".join([HEADER, f"{symbol} — position simulée fermée le {when:%d/%m/%Y %H:%M} (Paris)", f"Cause : {OUTCOME[trade['reason']]} à {float(trade['exit']):.2f}",
                      f"Résultat net de frais : {r:+.2f} R, soit {r * risk_pct:+.2f} % du capital simulé"])


def digest(symbol: str, session: str, trades: pd.DataFrame, target_r: float, server_tz: str) -> str:
    """Opening and closing messages of every trade, in order, then an honest total."""
    parts = []
    for _, t in trades.iterrows():
        parts += [opening_message(symbol, session, t, target_r, server_tz), closing_message(symbol, t, server_tz)]
    r = trades["r"]
    parts.append("\n".join([HEADER, f"Bilan simulé : {len(trades)} trades, {(r > 0).mean():.0%} gagnants, total {r.sum():+.1f} R"]))
    return "\n\n———\n\n".join(parts) + "\n"
