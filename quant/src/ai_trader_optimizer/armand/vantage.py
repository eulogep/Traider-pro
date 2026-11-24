"""Vantage Markets MT5 Crypto CFD compatibility & 50 EUR capital feasibility analyzer.

Explicitly separates:
  - Crypto Perpetual Futures (MoonX / Binance USD-M): isolated margin, ×30 leverage, 8h two-sided
    funding, fractional base-coin qty (e.g. 0.001 BTC), 24/7 continuous trading, 8/8 Armand tokens.
  - Vantage MT5 Crypto CFDs: cross margin, broker stop-out (typ. 20 % margin level), overnight swaps
    (often negative both sides), 0.01 lot min/step, leverage dependent on regulatory entity (1:2 EU/ASIC
    retail vs 1:20–1:200 offshore), limited altcoin catalog (PUMP/HYPE/INJ/ZEC unverified/absent).

All Vantage contract numbers below are clearly marked as MODELLED/INDICATIVE orders of magnitude
until confirmed live in Thybor's MT5 Market Watch -> Specification window (`mt5/BROKER_CHECKLIST.md`).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class VantageCFDContractSpec:
    armand_base: str
    vantage_symbol: str | None
    availability: str              # "standard_cfd" | "unverified" | "likely_absent"
    contract_size: float           # units of coin per 1.0 lot (indicative MT5 CFD)
    volume_min: float              # typ. 0.01 lot
    volume_step: float             # typ. 0.01 lot
    reference_price_usd: float     # representative 2026 price
    typical_spread_bps: float      # indicative CFD spread (wider than futures)
    swap_annual_long_pct: float    # indicative negative overnight swap %/yr
    swap_annual_short_pct: float
    weekend_trading: str


INDICATIVE_VANTAGE_CONTRACTS: tuple[VantageCFDContractSpec, ...] = (
    VantageCFDContractSpec("BTC", "BTCUSD", "standard_cfd", 1.0, 0.01, 0.01, 90_000.0, 25.0, -25.0, -15.0, "24/7 ou coupure maintenance week-end selon entité"),
    VantageCFDContractSpec("ETH", "ETHUSD", "standard_cfd", 1.0, 0.01, 0.01, 3_000.0, 35.0, -25.0, -15.0, "24/7 ou coupure maintenance week-end selon entité"),
    VantageCFDContractSpec("SOL", "SOLUSD", "standard_cfd", 1.0, 0.01, 0.01, 180.0, 50.0, -30.0, -20.0, "selon entité / liquidité"),
    VantageCFDContractSpec("XRP", "XRPUSD", "standard_cfd", 100.0, 0.01, 0.01, 2.20, 50.0, -30.0, -20.0, "selon entité / liquidité"),
    VantageCFDContractSpec("ZEC", None, "unverified", 1.0, 0.01, 0.01, 45.0, 80.0, -35.0, -25.0, "non confirmé (privacy coin)"),
    VantageCFDContractSpec("INJ", None, "unverified", 1.0, 0.01, 0.01, 18.0, 80.0, -35.0, -25.0, "non confirmé sur Vantage MT5"),
    VantageCFDContractSpec("PUMP", None, "likely_absent", 1000.0, 0.01, 0.01, 0.005, 150.0, -40.0, -30.0, "absent des CFD Vantage standard"),
    VantageCFDContractSpec("HYPE", None, "likely_absent", 1.0, 0.01, 0.01, 25.0, 100.0, -40.0, -30.0, "absent des CFD Vantage standard"),
)


def evaluate_instrument_feasibility(
    contract: VantageCFDContractSpec,
    capital_eur: float,
    broker_leverage: float,
    *,
    eur_usd: float = 1.08,
    armand_margin_frac: float = 0.04,
    armand_leverage: float = 30.0,
    armand_sl_roi: float = 0.35,
) -> dict[str, Any]:
    """Check whether Armand V5.2 sizing AND 50% partial close can technically run on Vantage MT5."""
    capital_usd = capital_eur * eur_usd
    target_margin_usd = capital_usd * armand_margin_frac
    target_notional_usd = target_margin_usd * armand_leverage
    sl_price_dist = armand_sl_roi / armand_leverage  # 1.1667 %
    target_sl_loss_usd = target_notional_usd * sl_price_dist  # 1.40 % of capital

    notional_per_lot = contract.contract_size * contract.reference_price_usd
    min_lot_notional = contract.volume_min * notional_per_lot
    min_partial_lots = max(contract.volume_min * 2.0, contract.volume_step * 2.0)  # need >= 0.02 lot to split 50/50!
    min_partial_notional = min_partial_lots * notional_per_lot

    raw_lots = target_notional_usd / notional_per_lot if notional_per_lot > 0 else 0.0
    floored_lots = math.floor(raw_lots / contract.volume_step + 1e-12) * contract.volume_step
    actual_lots = floored_lots if floored_lots >= contract.volume_min else 0.0

    # What happens if a trader forces 0.01 lot despite floored_lots == 0?
    forced_min_margin_usd = min_lot_notional / broker_leverage if broker_leverage > 0 else math.inf
    forced_min_margin_pct = forced_min_margin_usd / capital_usd * 100.0 if capital_usd > 0 else math.inf
    forced_min_sl_loss_pct = (min_lot_notional * sl_price_dist) / capital_usd * 100.0 if capital_usd > 0 else math.inf

    # Minimum capital required to size accurately AND allow 50 % partial close (>= 0.02 lot)
    min_capital_for_sizing_eur = (min_lot_notional / (armand_margin_frac * armand_leverage)) / eur_usd
    min_capital_for_partial_eur = (min_partial_notional / (armand_margin_frac * armand_leverage)) / eur_usd
    # Also ensure broker margin requirement for target notional fits comfortably
    broker_margin_for_target_pct = (target_notional_usd / broker_leverage) / capital_usd * 100.0 if broker_leverage > 0 else math.inf

    can_size_respecting_armand = actual_lots >= contract.volume_min
    can_partial_close_50pct = actual_lots >= min_partial_lots
    broker_margin_fits_single = (actual_lots * notional_per_lot / broker_leverage) < capital_usd * 0.80 if actual_lots > 0 else False
    symbol_available = contract.availability == "standard_cfd"

    blockers: list[str] = []
    if not symbol_available:
        blockers.append(f"symbole {contract.armand_base} non confirmé / absent ({contract.availability})")
    if not can_size_respecting_armand:
        blockers.append(
            f"lot cible {raw_lots:.5f} < min_lot {contract.volume_min} "
            f"(0,01 lot = {min_lot_notional:.1f} $ vs cible {target_notional_usd:.1f} $, soit {min_lot_notional / max(target_notional_usd, 1e-9):.1f}× trop grand)"
        )
    if can_size_respecting_armand and not can_partial_close_50pct:
        blockers.append(f"clôture partielle 50 % impossible sur {actual_lots:.2f} lot (pas {contract.volume_step}, minimum 0,02 lot requis)")
    if broker_leverage < armand_leverage:
        blockers.append(
            f"levier courtier 1:{broker_leverage:.0f} < ×{armand_leverage:.0f} : marge requise par position = {broker_margin_for_target_pct:.1f} % du capital (au lieu de 4 %)"
        )
    if forced_min_margin_pct > 80.0 and not can_size_respecting_armand:
        blockers.append(f"même forcé à 0,01 lot, la marge requise ({forced_min_margin_pct:.1f} % du capital) empêche l'ouverture ou déclenche un stop-out immédiat")

    return {
        "armand_base": contract.armand_base,
        "vantage_symbol": contract.vantage_symbol,
        "availability": contract.availability,
        "capital_eur": capital_eur,
        "broker_leverage": broker_leverage,
        "target_notional_usd": round(target_notional_usd, 2),
        "target_sl_loss_usd": round(target_sl_loss_usd, 2),
        "min_lot_notional_usd": round(min_lot_notional, 2),
        "raw_target_lots": round(raw_lots, 6),
        "floored_lots": round(actual_lots, 4),
        "can_size_respecting_armand": can_size_respecting_armand,
        "can_partial_close_50pct": can_partial_close_50pct,
        "broker_margin_fits_single": broker_margin_fits_single,
        "forced_001_margin_pct_of_capital": round(forced_min_margin_pct, 2),
        "forced_001_sl_loss_pct_of_capital": round(forced_min_sl_loss_pct, 2),
        "min_capital_for_sizing_eur": round(min_capital_for_sizing_eur, 2),
        "min_capital_for_partial_close_eur": round(min_capital_for_partial_eur, 2),
        "feasible_full_rules": symbol_available and can_size_respecting_armand and can_partial_close_50pct and broker_margin_fits_single and broker_leverage >= armand_leverage,
        "blockers": blockers,
    }


def analyze_vantage_compatibility(
    capitals_eur: tuple[float, ...] = (50.0, 250.0, 1_000.0, 2_000.0, 5_000.0, 10_000.0),
    leverages: tuple[float, ...] = (2.0, 5.0, 20.0, 30.0, 50.0),
) -> dict[str, Any]:
    """Run full feasibility matrix across capitals and Vantage leverage tiers."""
    by_scenario: dict[str, list[dict[str, Any]]] = {}
    for cap in capitals_eur:
        for lev in leverages:
            key = f"{int(cap)}EUR_1:{int(lev)}"
            by_scenario[key] = [evaluate_instrument_feasibility(c, cap, lev) for c in INDICATIVE_VANTAGE_CONTRACTS]

    cap50_lev20 = [evaluate_instrument_feasibility(c, 50.0, 20.0) for c in INDICATIVE_VANTAGE_CONTRACTS]
    cap50_lev2 = [evaluate_instrument_feasibility(c, 50.0, 2.0) for c in INDICATIVE_VANTAGE_CONTRACTS]
    cap50_lev50 = [evaluate_instrument_feasibility(c, 50.0, 50.0) for c in INDICATIVE_VANTAGE_CONTRACTS]

    return {
        "verdict_50_eur": (
            "INCOMPATIBLE : un capital de 50 € ne permet PAS de respecter le dimensionnement Armand V5.2 "
            "ni la clôture partielle 50 % sur Vantage MT5 (notamment BTCUSD où 0,01 lot ≈ 900 $ = 14× la taille cible, "
            "et 0,02 lot requis pour la clôture partielle ≈ 1 800 $, exigeant ≥ 1 389 € de capital rien que pour BTC)."
        ),
        "verdict_ea_vantage": (
            "COMPATIBILITÉ NON DÉMONTRÉE POUR LA STRATÉGIE COMPLÈTE : "
            "(1) 4/8 symboles (ZEC, INJ, PUMP, HYPE) sont non confirmés ou absents en CFD Vantage ; "
            "(2) MT5 fonctionne en marge croisée (contagion + stop-out 20 %) et non en marge isolée ; "
            "(3) swaps overnight négatifs vs funding 8h bilatéral ; "
            "(4) 50 € incompatible mathématiquement avec les lots minimaux MT5. "
            "En conséquence, aucun EA de déploiement n'est livré comme compatible en l'état."
        ),
        "cap50_lev2_eu_retail": cap50_lev2,
        "cap50_lev20_offshore": cap50_lev20,
        "cap50_lev50_offshore": cap50_lev50,
        "min_capital_summary_eur": {
            c.armand_base: {
                "vantage_symbol": c.vantage_symbol,
                "availability": c.availability,
                "min_capital_001_lot_eur": round((c.volume_min * c.contract_size * c.reference_price_usd / (0.04 * 30.0)) / 1.08, 2),
                "min_capital_partial_002_lot_eur": round((2 * c.volume_min * c.contract_size * c.reference_price_usd / (0.04 * 30.0)) / 1.08, 2),
            }
            for c in INDICATIVE_VANTAGE_CONTRACTS
        },
        "scenarios": by_scenario,
    }
