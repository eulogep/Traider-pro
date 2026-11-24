#!/usr/bin/env python3
"""Reproducible backtest & comparison runner for EXP-0014 (ATO Armand V5.2 original + variants).

Runs on cached Binance Vision USD-M 5m klines + 8h funding rates (quant/data/armand/) across all
8 symbols simultaneously (2025-11-01 -> 2026-10-31, warm-up from 2025-10) and writes deterministic
JSON + CSV artifacts under docs/armand/results/.
"""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pandas as pd

from ai_trader_optimizer.armand.data import load_armand_datasets
from ai_trader_optimizer.armand.simulator import run_armand_backtest
from ai_trader_optimizer.armand.spec import (
    ARMAND_ENGINE_VERSION,
    ARMAND_SYMBOLS,
    PRE_REGISTERED_VARIANTS,
    original_v52_config,
)
from ai_trader_optimizer.armand.vantage import analyze_vantage_compatibility

REPO_ROOT = Path(__file__).resolve().parents[2]
# results of each engine version are kept side by side and never overwritten (5.2.0 stays in docs/armand/results/)
RESULTS_DIR = REPO_ROOT / "docs" / "armand" / "results" / ARMAND_ENGINE_VERSION


def main() -> None:
    if RESULTS_DIR.exists() and any(RESULTS_DIR.iterdir()):
        raise SystemExit(f"{RESULTS_DIR} existe déjà : les résultats publiés ne sont jamais réécrits")
    RESULTS_DIR.mkdir(parents=True)
    datasets = load_armand_datasets(ARMAND_SYMBOLS)

    start = "2025-11-01T00:00:00Z"
    end = "2026-10-31T23:55:00Z"
    initial_capital = 10_000.0

    # 1. Pre-registered primary suite: V5.2-ORIG + R1..R4 at nominal costs
    primary_results: dict[str, dict] = {}
    for vid, vspec in PRE_REGISTERED_VARIANTS.items():
        print(f"=== Running {vid} ({vspec.title}) ===", flush=True)
        rep = run_armand_backtest(datasets, vspec.config, start=start, end=end, initial_capital=initial_capital)
        primary_results[vid] = {
            "variant_id": rep.variant_id,
            "title": vspec.title,
            "hypothesis": vspec.hypothesis,
            "changes_vs_original": list(vspec.changes_vs_original),
            "config_hash": rep.config_hash,
            "engine_version": rep.engine_version,
            "initial_capital": rep.initial_capital,
            "start_time": rep.start_time,
            "end_time": rep.end_time,
            "symbols": list(rep.symbols),
            "summary": rep.summary,
            "horizons_trailing": rep.horizons_trailing,
            "horizons_rolling": rep.horizons_rolling,
            "by_symbol": rep.by_symbol,
            "correlation_matrix": rep.correlation_matrix,
        }
        # Save trades CSV and daily equity CSV per variant
        if rep.trades:
            pd.DataFrame(rep.trades).to_csv(RESULTS_DIR / f"{vid}_trades.csv", index=False)
        if rep.equity_daily:
            pd.DataFrame(rep.equity_daily).to_csv(RESULTS_DIR / f"{vid}_equity_daily.csv", index=False)
        s = rep.summary
        print(
            f"  -> net={s['net_pnl']:+,.2f} $ ({s['return_pct']:+.2f} %), DD={s['max_drawdown_pct']:.2f} %, "
            f"trades={s['trades']}, WR={s['win_rate_pct']} %, PF={s['profit_factor']}, "
            f"fees={s['total_fees']:.2f} $, fund={s['total_funding']:+.2f} $, liq={s['liquidations']}",
            flush=True,
        )

    # 2. Sensitivity analyses on V5.2-ORIG (ambiguities A1/A2 + cost stress 1.5x / 2.5x + BTC/ETH only)
    orig = original_v52_config()
    sensitivity_cfgs = {
        "ORIG_COST_1.5X": replace(orig, variant_id="ORIG_COST_1.5X", cost_stress_mult=1.5),
        "ORIG_COST_2.5X": replace(orig, variant_id="ORIG_COST_2.5X", cost_stress_mult=2.5),
        "ORIG_POI_STRICT_AFTER": replace(orig, variant_id="ORIG_POI_STRICT_AFTER", poi_mode="strict_after"),
        "ORIG_H4_CLOSE_ONLY": replace(orig, variant_id="ORIG_H4_CLOSE_ONLY", h4_method="close_only"),
        "ORIG_BTC_ETH_ONLY": replace(orig, variant_id="ORIG_BTC_ETH_ONLY", symbols=("BTC", "ETH")),
        "ORIG_VANTAGE4_SUBSET": replace(orig, variant_id="ORIG_VANTAGE4_SUBSET", symbols=("BTC", "ETH", "SOL", "XRP")),
        "R4_COST_1.5X": replace(PRE_REGISTERED_VARIANTS["V5.2-R4-INST"].config, variant_id="R4_COST_1.5X", cost_stress_mult=1.5),
        "R4_COST_2.5X": replace(PRE_REGISTERED_VARIANTS["V5.2-R4-INST"].config, variant_id="R4_COST_2.5X", cost_stress_mult=2.5),
    }
    sensitivity_results: dict[str, dict] = {}
    for sid, scfg in sensitivity_cfgs.items():
        print(f"=== Running sensitivity {sid} ===", flush=True)
        rep = run_armand_backtest(datasets, scfg, start=start, end=end, initial_capital=initial_capital)
        sensitivity_results[sid] = {
            "variant_id": rep.variant_id,
            "config_hash": rep.config_hash,
            "symbols": list(rep.symbols),
            "summary": rep.summary,
            "by_symbol": rep.by_symbol,
        }
        s = rep.summary
        print(
            f"  -> net={s['net_pnl']:+,.2f} $ ({s['return_pct']:+.2f} %), DD={s['max_drawdown_pct']:.2f} %, "
            f"trades={s['trades']}, WR={s['win_rate_pct']} %, PF={s['profit_factor']}, liq={s['liquidations']}",
            flush=True,
        )

    # 3. Vantage MT5 compatibility & 50 EUR feasibility JSON
    vantage_report = analyze_vantage_compatibility()

    bundle = {
        "experiment_id": "EXP-0014",
        "period": {"start": start, "end": end},
        "initial_capital": initial_capital,
        "data_manifests": {s: datasets[s].manifest for s in ARMAND_SYMBOLS},
        "primary_variants": primary_results,
        "sensitivities": sensitivity_results,
        "vantage_analysis": vantage_report,
    }
    out_path = RESULTS_DIR / "exp_0014_armand_results.json"
    out_path.write_text(json.dumps(bundle, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\nSaved full reproducible bundle to {out_path}")


if __name__ == "__main__":
    main()
