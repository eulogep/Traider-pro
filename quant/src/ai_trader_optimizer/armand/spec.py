"""Formal specification, instrument universe, pre-registered variants and declared assumptions
for strategy 'Armand V5.2 Cash Machine' (source: Strategie_Armand_V5.2_Cash_Machine.pdf, RL-0012).

Original V5.2 parameters are FROZEN in `original_v52_config()`. Any risk improvement MUST be a
distinct pre-registered variant in `PRE_REGISTERED_VARIANTS` and never mutates the original.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass

ARMAND_ENGINE_VERSION = "armand-v5.2.2"   # 5.2.1 (2026-11-24): gap-aware stop/liquidation ; 5.2.2 (2026-11-25): liquidation nearer than the stop

SOURCE_PDF_NAME = "Strategie_Armand_V5.2_Cash_Machine.pdf"
SOURCE_PDF_SHA256 = "ed35271d9b615098099d71ee2d2e3fbd8abd481326e275d39d93aa19d24b7ea4"

ARMAND_SYMBOLS: tuple[str, ...] = ("BTC", "ETH", "SOL", "XRP", "ZEC", "INJ", "PUMP", "HYPE")
EXTENDED_TP_SYMBOLS: frozenset[str] = frozenset({"INJ", "HYPE", "ZEC"})


@dataclass(frozen=True)
class InstrumentSpec:
    """Contract and microstructure specification for one Armand instrument on USD-M perpetual futures."""

    base: str                       # e.g. "BTC"
    futures_symbol: str             # e.g. "BTCUSDT"
    tick_size: float                # minimum price increment
    step_size: float                # minimum quantity increment
    min_qty: float                  # minimum order quantity
    min_notional: float             # minimum notional in USDT
    price_decimals: int
    qty_decimals: int
    maker_fee_bps: float            # e.g. 2.0 bps = 0.02 %
    taker_fee_bps: float            # e.g. 5.0 bps = 0.05 %
    spread_bps: float               # modelled bid-ask spread in bps
    slippage_bps: float             # modelled market/SL slippage in bps (one side)
    maintenance_margin_rate: float  # isolated maintenance margin rate (e.g. 0.004 = 0.4 %)
    liquidation_fee_bps: float      # liquidation clearance fee in bps (e.g. 50 bps = 0.5 %)
    final_tp_roi: float             # 1.00 (+100 %) or 1.50 (+150 % for INJ, HYPE, ZEC)
    max_bar_participation: float = 0.05  # max fraction of 5m notional volume fillable on a limit bar
    liquidity_tier: str = "major"   # "major" | "mid" | "small"


def default_instruments() -> dict[str, InstrumentSpec]:
    """USD-M perpetual futures contract specs for the 8 Armand V5.2 instruments.

    Fee & precision orders of magnitude follow standard Binance USD-M VIP0 tiers
    (maker 2 bps, taker 5 bps) with conservative liquidity-tiered spreads, slippage and MMR.
    """
    specs = [
        InstrumentSpec("BTC", "BTCUSDT", 0.1, 0.001, 0.001, 100.0, 1, 3, 2.0, 5.0, 1.0, 1.5, 0.004, 50.0, 1.00, 0.05, "major"),
        InstrumentSpec("ETH", "ETHUSDT", 0.01, 0.001, 0.001, 20.0, 2, 3, 2.0, 5.0, 1.5, 2.0, 0.005, 50.0, 1.00, 0.05, "major"),
        InstrumentSpec("SOL", "SOLUSDT", 0.01, 0.01, 0.01, 5.0, 2, 2, 2.0, 5.0, 2.5, 3.0, 0.005, 50.0, 1.00, 0.05, "major"),
        InstrumentSpec("XRP", "XRPUSDT", 0.0001, 0.1, 0.1, 5.0, 4, 1, 2.0, 5.0, 2.5, 3.0, 0.005, 50.0, 1.00, 0.05, "major"),
        InstrumentSpec("ZEC", "ZECUSDT", 0.01, 0.001, 0.001, 5.0, 2, 3, 2.0, 5.0, 5.0, 5.0, 0.010, 60.0, 1.50, 0.03, "mid"),
        InstrumentSpec("INJ", "INJUSDT", 0.001, 0.1, 0.1, 5.0, 3, 1, 2.0, 5.0, 4.0, 4.5, 0.010, 60.0, 1.50, 0.03, "mid"),
        InstrumentSpec("PUMP", "PUMPUSDT", 0.000001, 1.0, 1.0, 5.0, 6, 0, 2.0, 5.0, 8.0, 8.0, 0.015, 75.0, 1.00, 0.02, "small"),
        InstrumentSpec("HYPE", "HYPEUSDT", 0.001, 0.01, 0.01, 5.0, 3, 2, 2.0, 5.0, 6.0, 6.0, 0.010, 60.0, 1.50, 0.03, "mid"),
    ]
    return {s.base: s for s in specs}


@dataclass(frozen=True)
class ArmandConfig:
    """Complete deterministic configuration for Armand V5.2 and pre-registered variants."""

    variant_id: str = "V5.2-ORIG"
    description: str = "Stratégie Armand V5.2 originale formalisée selon le PDF source"
    symbols: tuple[str, ...] = ARMAND_SYMBOLS
    cadence_minutes: int = 10

    # --- Sizing & Margin (original PDF: 4 % margin, 30x isolated) ---
    margin_fraction: float = 0.04
    leverage: float = 30.0
    margin_mode: str = "isolated"
    allow_pyramiding: bool = False

    # --- Detection rules (original PDF) ---
    h4_bars: int = 8
    h4_bias_threshold: float = 0.35
    h4_method: str = "ohlc"                # "ohlc" (C8-O1 / (maxH-minL)) | "close_only" (C8-C1 / (maxC-minC))
    require_h4_non_neutral: bool = False   # False in original (falls back to M15 momentum sign)
    m15_bars: int = 16
    m15_min_range_pct: float = 0.004       # 0.4 %
    poi_mode: str = "inclusive"            # "inclusive" (H[idx_lo:]) | "strict_after" (H[idx_lo+1:])
    poi_retracement: float = 0.50

    # --- Entry bands & resting order rules (original PDF) ---
    market_band_pct: float = 0.0005        # long: price <= POI * 1.0005 ; short: price >= POI * 0.9995
    limit_offset_pct: float = 0.0010       # long: POI * 0.999 ; short: POI * 1.001
    order_reprice_threshold_pct: float = 0.0010  # reprice if |new_limit - order_price| / order_price > 0.1 %
    reprice_compare_target: str = "limit"  # "limit" (avoids A5 infinite-churn bug) | "raw_poi"
    max_limit_distance_pct: float = 0.03   # A7 hypothesis: cancel if |price - order_price| / price > 3 %
    min_net_rr: float = 1.50               # A8 hypothesis: minimum net R:R after estimated round-trip costs

    # --- Exit rules in ROI on isolated margin (original PDF) ---
    # Note: when `scale_roi_with_leverage=True` in reduced-leverage variants, price distances stay
    # identical to 30x (SL 1.1667%, BE 1.1667%, TP1 1.6667%, TP2 3.3333%/5.0%) while ROI scales linearly.
    sl_roi: float = 0.35                   # -35 % ROI on margin
    be_trigger_roi: float = 0.35           # +35 % ROI -> SL moves to entry (never backward)
    be_fee_buffer_bps: float = 0.0         # 0.0 in original (exact entry); >0 covers fees in variants
    tp1_roi: float = 0.50                  # +50 % ROI -> close 50 % of initial quantity
    tp1_close_fraction: float = 0.50
    tp2_roi_default: float = 1.00          # +100 % ROI
    tp2_roi_extended: float = 1.50         # +150 % ROI for INJ, HYPE, ZEC
    extended_tp_symbols: tuple[str, ...] = ("INJ", "HYPE", "ZEC")
    scale_roi_with_leverage: bool = False  # False in original (exact PDF ROI thresholds)

    # --- Risk guardrails (all disabled in original V5.2 per PDF explicit rules) ---
    max_concurrent_positions: int = 8      # original: 1 per symbol across all 8 = 8
    max_total_margin_fraction: float = 1.0 # original: limited only by free margin
    max_gross_exposure: float = 100.0      # original: no cap (8 * 0.04 * 30 = 9.6x max)
    max_daily_loss_pct: float | None = None
    max_drawdown_halt_pct: float | None = None
    max_consecutive_losses_portfolio: int | None = None
    loss_cooldown_minutes: int = 0
    max_consecutive_losses_symbol: int | None = None
    symbol_cooldown_minutes: int = 0

    # --- Ablation switches (EXP-0015, 2026-11-25); the defaults ARE the original rules ---
    entry_mode: str = "poi"                # "poi" (original) | "market_only" (POI kept, limit orders dropped) | "market_now" (no POI: market at the run price)
    direction_mode: str = "rule"           # "rule" (original) | "inverse" | "random" (deterministic coin per symbol and run)
    break_even_enabled: bool = True        # False only for the ablation of the break-even (EXP-0015 B8)
    close_all_at_tp1: bool = False         # True only for the ablation of the final TP (EXP-0015 B10): everything closes at TP1
    sizing_capital: float | None = None    # None = original (4 % of the CURRENT balance); a number = research unit at fixed size (4 % of that capital, never compounded)
    intrabar_policy: str = "conservative"  # bar touching both the stop and a target: "conservative" (stop first) | "optimistic" (targets first, bound only)

    # --- Simulation microstructure ---
    cost_stress_mult: float = 1.0          # 1.0 nominal, 1.5 stressed, 2.5 severe
    tp_is_maker: bool = True               # resting TP limit order -> maker fee
    enable_partial_fills: bool = True      # partial limit fills when bar volume participation caps fill
    enable_funding: bool = True            # apply real 8h funding rates
    enable_liquidation: bool = True        # enforce isolated margin liquidation

    def effective_price_distances(self, symbol: str) -> dict[str, float]:
        """Return fractional price moves (e.g. 0.011667 = 1.1667 %) for SL, BE, TP1, TP2."""
        ref_lev = 30.0 if self.scale_roi_with_leverage else self.leverage
        tp2_roi = self.tp2_roi_extended if symbol in self.extended_tp_symbols else self.tp2_roi_default
        return {
            "sl_dist": self.sl_roi / ref_lev,
            "be_dist": self.be_trigger_roi / ref_lev,
            "tp1_dist": self.tp1_roi / ref_lev,
            "tp2_dist": tp2_roi / ref_lev,
        }

    def config_hash(self) -> str:
        payload = json.dumps(asdict(self), sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


@dataclass(frozen=True)
class VariantSpec:
    """Pre-registered experiment variant metadata."""

    variant_id: str
    title: str
    hypothesis: str
    changes_vs_original: tuple[str, ...]
    config: ArmandConfig
    preregistered_at: str = "2026-11-24"


def original_v52_config() -> ArmandConfig:
    """Frozen baseline matching Strategie_Armand_V5.2_Cash_Machine.pdf as faithfully as possible."""
    return ArmandConfig(
        variant_id="V5.2-ORIG",
        description="Originale Armand V5.2 : 4 % marge, ×30 isolé, 8 actifs, aucun filtre de série de pertes ni plafond journalier",
    )


PRE_REGISTERED_VARIANTS: dict[str, VariantSpec] = {
    "V5.2-ORIG": VariantSpec(
        variant_id="V5.2-ORIG",
        title="Armand V5.2 Originale (référence figée)",
        hypothesis="Mesure fidèle des règles du PDF sans aucune modification ni garde-fou ajouté.",
        changes_vs_original=("Aucune — référence originale figée.",),
        config=original_v52_config(),
    ),
    "V5.2-R1-LEV10": VariantSpec(
        variant_id="V5.2-R1-LEV10",
        title="Variante R1 — Réduction du levier à ×10 (distances prix conservées)",
        hypothesis="Réduire le levier de ×30 à ×10 en conservant les mêmes distances de stop/TP en prix divise par 3 la perte par trade (0,47 % vs 1,40 % du capital) et supprime le risque de liquidation isolée proche du stop.",
        changes_vs_original=(
            "Levier réduit de ×30 à ×10 (marge 4 % -> notionnel 0,40× capital au lieu de 1,20×).",
            "Distances prix SL/BE/TP conservées identiques à ×30 (SL 1,167 %, BE 1,167 %, TP1 1,667 %, TP2 3,333 %/5,000 %).",
        ),
        config=ArmandConfig(
            variant_id="V5.2-R1-LEV10",
            description="Levier ×10 isolé, mêmes distances prix que V5.2",
            leverage=10.0,
            scale_roi_with_leverage=True,
        ),
    ),
    "V5.2-R2-EXP": VariantSpec(
        variant_id="V5.2-R2-EXP",
        title="Variante R2 — Plafond d'exposition simultanée et corrélation",
        hypothesis="Limiter le portefeuille à 3 positions simultanées max (marge totale ≤ 12 %, exposition brute ≤ 3,6×) réduit l'effet de contagion lors des krachs corrélés des 8 cryptoactifs.",
        changes_vs_original=(
            "Maximum 3 positions simultanées (au lieu de 8).",
            "Marge totale engagée plafonnée à 15 % du capital.",
            "Exposition brute totale plafonnée à 4,0× le capital.",
        ),
        config=ArmandConfig(
            variant_id="V5.2-R2-EXP",
            description="Plafond 3 positions simultanées, 15 % marge max, 4,0× exposition brute max",
            max_concurrent_positions=3,
            max_total_margin_fraction=0.15,
            max_gross_exposure=4.0,
        ),
    ),
    "V5.2-R3-PROT": VariantSpec(
        variant_id="V5.2-R3-PROT",
        title="Variante R3 — Protection séries de pertes et limite journalière",
        hypothesis="Ajouter une pause journalière à −3 % de perte, une pause de 6 h après 4 pertes consécutives et un arrêt d'urgence à −15 % de drawdown coupe les régimes de pertes en chaîne.",
        changes_vs_original=(
            "Limite de perte journalière à −3,0 % (pause jusqu'au lendemain UTC).",
            "Pause portefeuille de 6 h après 4 pertes consécutives.",
            "Pause symbole de 4 h après 3 pertes consécutives sur le même actif.",
            "Arrêt d'urgence (halt) à −15 % de drawdown depuis le pic.",
        ),
        config=ArmandConfig(
            variant_id="V5.2-R3-PROT",
            description="Limite journalière -3 %, cooldown 4 pertes consécutives, halt -15 % DD",
            max_daily_loss_pct=0.03,
            max_drawdown_halt_pct=0.15,
            max_consecutive_losses_portfolio=4,
            loss_cooldown_minutes=360,
            max_consecutive_losses_symbol=3,
            symbol_cooldown_minutes=240,
        ),
    ),
    "V5.2-R4-INST": VariantSpec(
        variant_id="V5.2-R4-INST",
        title="Variante R4 — Enveloppe combinée (levier ×5, exposition, protections, H4 strict, BE net)",
        hypothesis="Combiner un levier prudent ×5 (distances prix conservées), un plafond d'exposition (3 positions, 3,0× brut), la protection journalière (−2,5 %) et série de pertes (3), un biais H4 strictement non neutre et un buffer de frais sur le break-even (+12 bps) protège fortement le capital contre les régimes adverses et le churn de coûts.",
        changes_vs_original=(
            "Levier réduit à ×5 (distances prix conservées).",
            "Maximum 3 positions simultanées, exposition brute ≤ 3,0×, marge totale ≤ 15 %.",
            "Biais H4 strictement requis (pas d'entrée lorsque H4 est neutre).",
            "Break-even déplacé à entrée ± 12 bps (couvre les frais aller-retour).",
            "Limite journalière −2,5 %, pause 6 h après 3 pertes consécutives, halt −12 % DD.",
        ),
        config=ArmandConfig(
            variant_id="V5.2-R4-INST",
            description="Enveloppe combinée ×5, 3 pos max, H4 strict, BE net +12 bps, limite -2,5 %/j",
            leverage=5.0,
            scale_roi_with_leverage=True,
            require_h4_non_neutral=True,
            be_fee_buffer_bps=12.0,
            max_concurrent_positions=3,
            max_total_margin_fraction=0.15,
            max_gross_exposure=3.0,
            max_daily_loss_pct=0.025,
            max_drawdown_halt_pct=0.12,
            max_consecutive_losses_portfolio=3,
            loss_cooldown_minutes=360,
            max_consecutive_losses_symbol=2,
            symbol_cooldown_minutes=240,
        ),
    ),
}


ASSUMPTIONS: tuple[dict[str, str], ...] = (
    {
        "id": "A1",
        "topic": "Variables win_hi, win_lo, after_hi, after_lo",
        "status": "hypothèse formalisée (sensibilité testée)",
        "detail": "win_hi = max(H) et win_lo = min(L) sur 16 bougies M15 clôturées ; after_hi = max(H[idx_lo:]) pour un long ; after_lo = min(L[idx_hi:]) pour un short.",
    },
    {
        "id": "A2",
        "topic": "Biais H4 (net/range sur 8 clôtures 4h)",
        "status": "hypothèse formalisée (sensibilité testée)",
        "detail": "net = close[-1] - open[-8] et range = max(high[-8:]) - min(low[-8:]) sur 8 bougies H4 clôturées ; sensibilité close-only testée séparément.",
    },
    {
        "id": "A5",
        "topic": "Seuil 0,1 % sur ordres au repos",
        "status": "correction d'incohérence arithmétique",
        "detail": "Comparer le nouveau POI brut au prix limite (POI*0,999) vaut 0,1001 % > 0,1 % en permanence sur les longs ; le moteur compare le nouveau prix limite cible au prix de l'ordre existant.",
    },
    {
        "id": "A6",
        "topic": "Invalidation de structure",
        "status": "hypothèse formalisée",
        "detail": "Annulation si range M15 < 0,4 %, direction inversée, POI du mauvais côté du prix, ou cassure de win_lo (long) / win_hi (short).",
    },
    {
        "id": "A7",
        "topic": "Prix trop loin pour ordre au repos",
        "status": "paramètre non chiffré dans le PDF",
        "detail": "Seuil par défaut fixé à 3,0 % entre prix courant et prix limite ; paramétrable.",
    },
    {
        "id": "A8",
        "topic": "Dégradation du ratio rendement/risque",
        "status": "ambiguïté structurelle",
        "detail": "SL (-35 % ROI) et TP (+50 %/+100 %/+150 % ROI) étant fixes, le R:R brut est constant ; le moteur contrôle le R:R net après coûts estimés (>= 1,5).",
    },
    {
        "id": "A10",
        "topic": "Priorité intrabar OHLC 5m",
        "status": "approximation déclarée",
        "detail": "Convention conservatrice (pire cas d'abord) : liquidation isolée -> SL actif -> BE / TP1 / TP2.",
    },
)


OPEN_QUESTIONS_THYBOR: tuple[str, ...] = (
    "Confirmez-vous la définition exacte de win_hi, win_lo, after_hi et after_lo (inclusion ou exclusion de la bougie de l'extrême) ?",
    "Pour le biais H4, net/range est-il calculé en OHLC (close[-1]-open[-8] / (maxH-minL)) ou uniquement sur les 8 clôtures ?",
    "Pour la réévaluation des ordres au repos, le seuil de 0,1 % compare-t-il le nouveau prix limite au prix de l'ordre existant (pour éviter une boucle d'annulation/replacement toutes les 10 min sur les longs) ?",
    "Quels seuils chiffrés définissent « prix trop loin » et « ratio risque/rendement dégradé » alors que les SL/TP sont en pourcentage fixe de ROI ?",
    "Souhaitez-vous vraiment exécuter cette stratégie (conçue pour futures perpétuels isolés ×30) sur des CFD crypto Vantage (marge croisée, swaps, lots 0,01, absence probable de PUMP/HYPE/INJ/ZEC) ?",
    "Quel est le gabarit exact configuré par FX Mate sur votre canal Telegram et quels réglages de lot/risque sont actifs dans votre tableau de bord FX Mate ?",
)
