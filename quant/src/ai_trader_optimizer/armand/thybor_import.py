"""Import of the trade history of Thybor's ORIGINAL Armand agent, and comparison with our reproduction.

The input is a FILE exported by Thybor from his platform (CSV or XLSX: trade history, closed positions or P&L
history). This module never asks for, reads or stores a login, a password, an API key or a token: it only reads
the columns of a file it is given. Unknown columns are ignored; nothing in the file is executed.

    from ai_trader_optimizer.armand.thybor_import import load_history, compare_with_reproduction
    hist = load_history("export_moonx.csv")                 # columns recognised by name, see COLUMN_ALIASES
    report = compare_with_reproduction(hist, our_trades_df)  # our trades: simulator output (trades CSV)
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

ARMAND_BASES = ("BTC", "ETH", "SOL", "XRP", "ZEC", "INJ", "PUMP", "HYPE")
# canonical column -> accepted names (lower case, accents and separators stripped before matching)
COLUMN_ALIASES: dict[str, tuple[str, ...]] = {
    "opened_at": ("opened_at", "open_time", "opentime", "entry_time", "time_open", "date_ouverture", "ouverture", "created_time", "opentimeutc"),
    "closed_at": ("closed_at", "close_time", "closetime", "exit_time", "time_close", "date_cloture", "cloture", "closed_time", "updated_time", "time", "date"),
    "symbol": ("symbol", "symbole", "instrument", "pair", "contract", "market", "actif"),
    "side": ("side", "direction", "sens", "type", "position_side", "positionside"),
    "entry_price": ("entry_price", "open_price", "avg_entry_price", "prix_entree", "entryprice", "openprice", "avgentryprice"),
    "exit_price": ("exit_price", "close_price", "avg_close_price", "avg_exit_price", "prix_sortie", "exitprice", "closeprice"),
    "qty": ("qty", "quantity", "size", "volume", "amount", "quantite", "closed_qty", "closedqty", "positionsize"),
    "fees": ("fees", "fee", "commission", "frais", "trading_fee", "tradingfee", "closing_fee"),
    "funding": ("funding", "funding_fee", "fundingfee", "funding_pnl"),
    "pnl": ("pnl", "realized_pnl", "realizedpnl", "profit", "closed_pnl", "closedpnl", "resultat", "net_pnl", "realised_pnl"),
    "leverage": ("leverage", "levier", "lev"),
    "margin": ("margin", "marge", "initial_margin", "initialmargin", "isolated_margin"),
}
REQUIRED = ("closed_at", "symbol", "side", "pnl")
FORBIDDEN_COLUMN_HINTS = ("password", "passwd", "mot_de_passe", "secret", "api_key", "apikey", "token", "private_key")


class HistoryImportError(ValueError):
    pass


def _norm(name: str) -> str:
    s = str(name).strip().lower()
    for a, b in (("é", "e"), ("è", "e"), ("ê", "e"), ("à", "a"), ("ô", "o"), ("û", "u"), ("ç", "c")):
        s = s.replace(a, b)
    return re.sub(r"[^a-z0-9_]", "", s.replace(" ", "_").replace("-", "_").replace("(", "").replace(")", ""))


def _base(symbol: str) -> str | None:
    s = re.sub(r"[^A-Z]", "", str(symbol).upper())
    stripped = True
    while stripped:                       # ETH-USDT-PERP -> ETHUSDTPERP -> ETHUSDT -> ETH
        stripped = False
        for suffix in ("PERP", "SWAP", "USDT", "USDC", "USD"):
            if s.endswith(suffix) and len(s) > len(suffix):
                s, stripped = s[: -len(suffix)], True
                break
    return s if s in ARMAND_BASES else None


def _side(v) -> int | None:
    s = str(v).strip().lower()
    if s in ("buy", "long", "achat", "1", "+1", "open long", "close long", "long_close"):
        return 1
    if s in ("sell", "short", "vente", "-1", "open short", "close short", "short_close"):
        return -1
    return None


@dataclass
class ImportedHistory:
    trades: pd.DataFrame
    mapping: dict[str, str]
    ignored_columns: list[str]
    rejected_rows: list[dict] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def load_history(path: str | Path, *, column_map: dict[str, str] | None = None) -> ImportedHistory:
    """Reads an exported trade history. `column_map` may force {canonical: file column} when names are unusual."""
    p = Path(path)
    if p.suffix.lower() in (".xlsx", ".xls"):
        raw = pd.read_excel(p)
    else:
        raw = pd.read_csv(p, sep=None, engine="python")
    return normalise(raw, column_map=column_map)


def normalise(raw: pd.DataFrame, *, column_map: dict[str, str] | None = None) -> ImportedHistory:
    leaks = [c for c in raw.columns if any(h in _norm(c) for h in FORBIDDEN_COLUMN_HINTS)]
    if leaks:
        raise HistoryImportError(f"le fichier contient des colonnes d'identifiants ({', '.join(map(str, leaks))}) : refusé, rien n'est lu ni conservé")
    by_norm = {_norm(c): c for c in raw.columns}
    mapping: dict[str, str] = dict(column_map or {})
    for canon, aliases in COLUMN_ALIASES.items():
        if canon in mapping:
            continue
        for a in aliases:
            if _norm(a) in by_norm and by_norm[_norm(a)] not in mapping.values():
                mapping[canon] = by_norm[_norm(a)]
                break
    missing = [c for c in REQUIRED if c not in mapping]
    if missing:
        raise HistoryImportError(f"colonnes indispensables introuvables : {', '.join(missing)} ; colonnes du fichier : {list(raw.columns)}")
    out = pd.DataFrame({canon: raw[col] for canon, col in mapping.items()})
    rejected: list[dict] = []
    rows = []
    for i, r in out.iterrows():
        base, side = _base(r["symbol"]), _side(r["side"])
        closed = pd.to_datetime(r["closed_at"], utc=True, errors="coerce")
        pnl = pd.to_numeric(r["pnl"], errors="coerce")
        why = ("instrument hors des 8 d'Armand" if base is None else "sens illisible" if side is None
               else "date de clôture illisible" if pd.isna(closed) else "résultat illisible" if pd.isna(pnl) else None)
        if why:
            rejected.append({"ligne": int(i) + 2, "raison": why, "symbole": str(r["symbol"])})
            continue
        row = {"symbol": base, "direction": side, "closed_at": closed, "pnl": float(pnl)}
        for k in ("opened_at",):
            if k in out:
                row[k] = pd.to_datetime(r[k], utc=True, errors="coerce")
        for k in ("entry_price", "exit_price", "qty", "fees", "funding", "leverage", "margin"):
            if k in out:
                row[k] = pd.to_numeric(r[k], errors="coerce")
        rows.append(row)
    trades = pd.DataFrame(rows).sort_values("closed_at").reset_index(drop=True) if rows else pd.DataFrame(columns=["symbol", "direction", "closed_at", "pnl"])
    warns = []
    if "fees" not in mapping:
        warns.append("aucune colonne de frais : le résultat importé est-il net ou brut ? à confirmer avec Thybor")
    if "opened_at" not in mapping:
        warns.append("aucune date d'ouverture : le rapprochement se fera sur la clôture seulement")
    if "leverage" in trades and trades["leverage"].notna().any() and (trades["leverage"].dropna() != 30).any():
        warns.append("des trades n'ont pas un levier de 30 : les paramètres réellement utilisés diffèrent du PDF")
    return ImportedHistory(trades, mapping, [c for c in raw.columns if c not in mapping.values()], rejected, warns)


def summarise(trades: pd.DataFrame) -> dict:
    if not len(trades):
        return {"trades": 0}
    pnl = trades["pnl"]
    out = {"trades": int(len(trades)), "premier": str(trades["closed_at"].min()), "dernier": str(trades["closed_at"].max()),
           "resultat_total": round(float(pnl.sum()), 2), "reussite_pct": round(float((pnl > 0).mean() * 100), 1),
           "par_instrument": trades.groupby("symbol")["pnl"].agg(["count", "sum"]).round(2).to_dict("index")}
    if "fees" in trades:
        out["frais_total"] = round(float(trades["fees"].fillna(0).sum()), 2)
    return out


def compare_with_reproduction(hist: ImportedHistory, ours: pd.DataFrame, *, tolerance_minutes: int = 15) -> dict:
    """Matches each of Thybor's trades with one of our simulated trades: same instrument, same side, opening (or
    closing, when no opening time is given) within `tolerance_minutes`. Reports what matches, what differs, and
    the trades found on one side only. Our trades: columns symbol, direction, opened_at, closed_at, entry_price,
    exit_price, net_pnl (the simulator's trades CSV)."""
    theirs = hist.trades.copy()
    o = ours.copy()
    o["opened_at"] = pd.to_datetime(o["opened_at"], utc=True)
    o["closed_at"] = pd.to_datetime(o["closed_at"], utc=True)
    key = "opened_at" if "opened_at" in theirs and theirs["opened_at"].notna().all() else "closed_at"
    tol = pd.Timedelta(minutes=tolerance_minutes)
    used: set[int] = set()
    matched, only_theirs = [], []
    for _, t in theirs.iterrows():
        cand = o[(o["symbol"] == t["symbol"]) & (o["direction"] == t["direction"]) & ((o[key] - t[key]).abs() <= tol)]
        cand = cand[~cand.index.isin(used)]
        if not len(cand):
            only_theirs.append({"symbol": t["symbol"], "direction": int(t["direction"]), key: str(t[key]), "pnl": t["pnl"]})
            continue
        j = (cand[key] - t[key]).abs().idxmin()
        used.add(j)
        m = o.loc[j]
        row = {"symbol": t["symbol"], "direction": int(t["direction"]), "ecart_minutes": round((m[key] - t[key]).total_seconds() / 60, 1)}
        for theirs_col, ours_col in (("entry_price", "entry_price"), ("exit_price", "exit_price")):
            if theirs_col in t and pd.notna(t[theirs_col]) and t[theirs_col]:
                row[f"ecart_{theirs_col}_pct"] = round(float((m[ours_col] / t[theirs_col] - 1) * 100), 4)
        row["meme_signe_de_resultat"] = bool((t["pnl"] > 0) == (m["net_pnl"] > 0))
        matched.append(row)
    only_ours = o[~o.index.isin(used)]
    if len(theirs):
        lo, hi = theirs[key].min() - tol, theirs[key].max() + tol
        only_ours = only_ours[(only_ours[key] >= lo) & (only_ours[key] <= hi)]
    n = len(theirs)
    m = pd.DataFrame(matched)
    return {
        "cle_de_rapprochement": key, "tolerance_minutes": tolerance_minutes, "trades_thybor": n, "trades_reproduction_sur_la_meme_periode": int(len(only_ours) + len(matched)),
        "rapproches": len(matched), "taux_de_rapprochement_pct": round(len(matched) / n * 100, 1) if n else None,
        "seulement_chez_thybor": len(only_theirs), "seulement_dans_la_reproduction": int(len(only_ours)),
        "meme_signe_de_resultat_pct": round(float(m["meme_signe_de_resultat"].mean() * 100), 1) if len(m) else None,
        "ecart_median_prix_entree_pct": round(float(m["ecart_entry_price_pct"].abs().median()), 4) if "ecart_entry_price_pct" in m else None,
        "exemples_seulement_chez_thybor": only_theirs[:10],
        "lecture": ("une reproduction fidèle rapproche la grande majorité des trades, avec des prix d'entrée proches ; "
                    "un faible taux signale une règle mal comprise (voir les questions A1 à A10)"),
    }
