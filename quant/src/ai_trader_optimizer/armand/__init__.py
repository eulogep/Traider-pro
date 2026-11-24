"""ATO Armand V5.2 — moteur déterministe indépendant, backtest futures multi-actifs,
signaux Telegram privés, adaptateur FX Mate et analyse de compatibilité Vantage MT5.

Règles permanentes de sécurité :
- Aucun ordre réel ou démo n'est envoyé par ce paquet.
- Aucun secret n'est stocké dans le code ou les journaux.
- Aucun appel LLM permanent : l'évaluation des signaux est 100 % déterministe et causale.
- Réutilise `AuditJournal` et les principes fail-closed d'ATO Frontier 0.2.0.
"""

from .signals import (
    OrderAction,
    OrderEvalResult,
    SignalDecision,
    compute_h4_bias,
    compute_m15_window,
    compute_poi,
    evaluate_resting_order,
    evaluate_symbol,
    resample_closed_bars,
)
from .spec import (
    ARMAND_ENGINE_VERSION,
    ARMAND_SYMBOLS,
    ASSUMPTIONS,
    OPEN_QUESTIONS_THYBOR,
    PRE_REGISTERED_VARIANTS,
    ArmandConfig,
    InstrumentSpec,
    VariantSpec,
    default_instruments,
    original_v52_config,
)

__all__ = [
    "ARMAND_ENGINE_VERSION",
    "ARMAND_SYMBOLS",
    "ASSUMPTIONS",
    "OPEN_QUESTIONS_THYBOR",
    "PRE_REGISTERED_VARIANTS",
    "ArmandConfig",
    "InstrumentSpec",
    "OrderAction",
    "OrderEvalResult",
    "SignalDecision",
    "VariantSpec",
    "compute_h4_bias",
    "compute_m15_window",
    "compute_poi",
    "default_instruments",
    "evaluate_resting_order",
    "evaluate_symbol",
    "original_v52_config",
    "resample_closed_bars",
]
