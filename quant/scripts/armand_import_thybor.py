#!/usr/bin/env python3
"""Imports the trade history exported by Thybor from his ORIGINAL Armand agent and compares it with our reproduction.

    cd quant && PYTHONPATH=src .venv/bin/python scripts/armand_import_thybor.py <export.csv|.xlsx> \
        [--ours ../docs/armand/results/armand-v5.2.1/V5.2-ORIG_trades.csv] [--map closed_at=Time,pnl="Realized PnL"]

Reads a FILE only: no login, no password, no API key, no network. A file holding a credential column is refused.
Writes the report next to the input file (<name>.comparaison.json) and prints a summary.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from ai_trader_optimizer.armand.thybor_import import compare_with_reproduction, load_history, summarise

DEFAULT_OURS = Path(__file__).resolve().parents[2] / "docs" / "armand" / "results" / "armand-v5.2.1" / "V5.2-ORIG_trades.csv"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("export")
    ap.add_argument("--ours", default=str(DEFAULT_OURS))
    ap.add_argument("--map", default="", help="canonique=colonne du fichier, séparés par des virgules")
    ap.add_argument("--tolerance", type=int, default=15, help="minutes")
    a = ap.parse_args()
    column_map = dict(kv.split("=", 1) for kv in a.map.split(",") if "=" in kv)
    hist = load_history(a.export, column_map=column_map or None)
    report = {"colonnes_reconnues": hist.mapping, "colonnes_ignorees": hist.ignored_columns, "lignes_rejetees": hist.rejected_rows,
              "avertissements": hist.warnings, "resume_thybor": summarise(hist.trades)}
    ours = pd.read_csv(a.ours)
    report["comparaison"] = compare_with_reproduction(hist, ours, tolerance_minutes=a.tolerance)
    out = Path(a.export).with_suffix(".comparaison.json")
    out.write_text(json.dumps(report, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("colonnes_reconnues", "avertissements", "resume_thybor")}, indent=1, ensure_ascii=False, default=str))
    print(json.dumps({k: v for k, v in report["comparaison"].items() if not k.startswith("exemples")}, indent=1, ensure_ascii=False))
    print(f"rapport : {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
