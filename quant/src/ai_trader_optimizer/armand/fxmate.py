"""Independent FX Mate Telegram receiver adapter (`FXMateAdapter`) for ATO Armand V5.2.

PRIMARY-SOURCE FACTUAL BASE (inspected https://www.fxmate.io/, /start, /pro, /go on 2026-11-24):
  - FX Mate is a French-language cloud Telegram-to-MT5 copy-trading platform (no VPS required).
  - FX Mate publishes NO public parser grammar specification, NO public REST/webhook execution API,
    and NO public documentation confirming support for pending limit modification, cancellation,
    multi-TP splitting, partial closes via Telegram reply, or break-even Telegram commands.
  - Instead, FX Mate explicitly states on /start and /pro:
      "FX Mate fonctionne avec les canaux Telegram qui postent des signaux structurés (entrée, SL, TP)."
      "On configure FX Mate pour ton canal : le format de tes signaux, tes instruments, tes règles. Une seule fois."
      "Tu règles ton niveau de risque et tes limites depuis ton propre dashboard."
  - The public interactive demo on /start exposes: direction (BUY/SELL), symbol (stripping .s/+ suffixes),
    market entry, single SL, single TP, fixed lot 0.01.

CONSEQUENCE (strict compliance with rule "N'invente aucune syntaxe FX Mate non documentée"):
  - Every capability NOT publicly confirmed by fxmate.io defaults to `UNVERIFIED` / disabled.
  - Undocumented follow-up commands (limit modify, cancel, partial close, break-even reply) are NEVER
    fabricated: by default `FXMateAdapter` blocks them with an explicit `UNSUPPORTED_OR_UNVERIFIED` reason
    and recommends the exact verified alternative, UNLESS Thybor loads a verified `FXMateChannelProfile`
    confirmed during FX Mate's 1-on-1 Telegram channel onboarding!
  - Includes `VantageSymbolMapper`, `RiskParityGuard` (detecting silent FX Mate dashboard lot/risk overrides),
    and `FXMateReconciler` (reconciling sent signals against read-only MT5 trade history exports).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from .state_machine import EngineEventType
from .telegram import RenderedTelegramMessage, SignalCategory, TelegramSignalEnvelope


class CapabilityStatus(StrEnum):
    PUBLICLY_DOCUMENTED = "DOCUMENTÉ (fxmate.io)"
    UNVERIFIED_ONBOARDING_REQUIRED = "NON DOCUMENTÉ — À CONFIRMER AVEC FX MATE"
    UNAVAILABLE_NO_PUBLIC_API = "INDISPONIBLE PUBLIQUEMENT (aucune API documentée)"


class VantageSymbolStatus(StrEnum):
    AVAILABLE_STANDARD = "disponible_standard"         # standard Vantage crypto CFD (verify exact suffix in MT5)
    UNVERIFIED_ENTITY_DEPENDENT = "non_verifie_entite" # depends on Vantage entity / liquidity rotation
    LIKELY_UNAVAILABLE = "probablement_absent"         # recent perp-DEX / meme tokens absent on standard CFD brokers


@dataclass(frozen=True)
class VantageSymbolMapping:
    armand_base: str
    futures_symbol: str
    vantage_symbol: str | None
    status: VantageSymbolStatus
    note: str


DEFAULT_VANTAGE_SYMBOL_MAP: dict[str, VantageSymbolMapping] = {
    "BTC": VantageSymbolMapping("BTC", "BTCUSDT", "BTCUSD", VantageSymbolStatus.AVAILABLE_STANDARD, "CFD Bitcoin Vantage (vérifier suffixe éventuel .s / + dans MT5)."),
    "ETH": VantageSymbolMapping("ETH", "ETHUSDT", "ETHUSD", VantageSymbolStatus.AVAILABLE_STANDARD, "CFD Ethereum Vantage (vérifier suffixe éventuel .s / + dans MT5)."),
    "SOL": VantageSymbolMapping("SOL", "SOLUSDT", "SOLUSD", VantageSymbolStatus.AVAILABLE_STANDARD, "CFD Solana Vantage (vérifier disponibilité selon entité et suffixe MT5)."),
    "XRP": VantageSymbolMapping("XRP", "XRPUSDT", "XRPUSD", VantageSymbolStatus.AVAILABLE_STANDARD, "CFD XRP Vantage (vérifier taille de contrat et suffixe MT5)."),
    "ZEC": VantageSymbolMapping("ZEC", "ZECUSDT", None, VantageSymbolStatus.UNVERIFIED_ENTITY_DEPENDENT, "Zcash souvent absent ou restreint sur les courtiers CFD (privacy coin) ; à confirmer dans MT5."),
    "INJ": VantageSymbolMapping("INJ", "INJUSDT", None, VantageSymbolStatus.UNVERIFIED_ENTITY_DEPENDENT, "Injective non confirmé dans la liste CFD standard Vantage ; à vérifier dans MT5."),
    "PUMP": VantageSymbolMapping("PUMP", "PUMPUSDT", None, VantageSymbolStatus.LIKELY_UNAVAILABLE, "Token récent de marché perpétuel crypto, absent des courtiers CFD traditionnels."),
    "HYPE": VantageSymbolMapping("HYPE", "HYPEUSDT", None, VantageSymbolStatus.LIKELY_UNAVAILABLE, "Token Hyperliquid de marché perpétuel crypto, absent des courtiers CFD traditionnels."),
}


class VantageSymbolMapper:
    """Explicit fail-closed mapper from Armand futures symbols to Vantage MT5 CFD symbols."""

    def __init__(self, mappings: dict[str, VantageSymbolMapping] | None = None, broker_suffix: str = ""):
        self.mappings = dict(mappings or DEFAULT_VANTAGE_SYMBOL_MAP)
        self.broker_suffix = broker_suffix

    def resolve(self, armand_base: str) -> tuple[str | None, VantageSymbolMapping | None, str | None]:
        m = self.mappings.get(armand_base.upper())
        if m is None:
            return None, None, f"symbole inconnu du mapping Vantage : {armand_base}"
        if m.vantage_symbol is None:
            return None, m, f"{armand_base} non disponible ou non confirmé sur Vantage MT5 ({m.status.value})"
        return f"{m.vantage_symbol}{self.broker_suffix}", m, None


@dataclass(frozen=True)
class FXMateRiskConfig:
    """Declared risk/sizing mode configured by the user in the FX Mate dashboard."""

    mode: str = "unknown"              # "unknown" | "fixed_lot" | "risk_pct_of_balance" | "balance_margin_pct"
    fixed_lot: float | None = None
    risk_pct: float | None = None      # e.g. 0.014 (= 1.4% = 4% margin * 35% SL)
    account_balance_eur: float | None = None
    max_risk_drift_ratio: float = 0.20 # block/warn if FX Mate sizing diverges by > 20 % from Armand intended risk


@dataclass(frozen=True)
class RiskParityResult:
    ok: bool
    warnings: tuple[str, ...]
    block_reason: str | None = None


def check_fxmate_risk_parity(
    envelope: TelegramSignalEnvelope,
    fxmate_risk: FXMateRiskConfig,
    *,
    armand_expected_risk_pct: float = 0.014,
    block_on_unknown: bool = True,
) -> RiskParityResult:
    """Prevent silent risk modification by FX Mate's dashboard lot-sizing settings.

    In Armand V5.2 original: 4 % margin × 35 % SL = 1.40 % of capital risked per trade.
    FX Mate explicitly manages lot sizing from the user's dashboard ('tu règles ton niveau de risque').
    """
    warnings: list[str] = []
    if fxmate_risk.mode == "unknown":
        msg = (
            "mode de dimensionnement FX Mate non déclaré : FX Mate applique son propre réglage de lot "
            "(dashboard) indépendamment de la formule Armand (4 % marge × levier 30)"
        )
        if block_on_unknown:
            return RiskParityResult(False, (msg,), block_reason=msg)
        return RiskParityResult(True, (msg,))

    if fxmate_risk.mode == "risk_pct_of_balance":
        if fxmate_risk.risk_pct is None or fxmate_risk.risk_pct <= 0:
            return RiskParityResult(False, (), block_reason="risk_pct FX Mate invalide")
        drift = abs(fxmate_risk.risk_pct - armand_expected_risk_pct) / armand_expected_risk_pct
        if drift > fxmate_risk.max_risk_drift_ratio:
            msg = (
                f"dérive de risque FX Mate ({fxmate_risk.risk_pct * 100:.2f} %) vs Armand "
                f"({armand_expected_risk_pct * 100:.2f} %) : écart {drift * 100:.1f} % > seuil {fxmate_risk.max_risk_drift_ratio * 100:.0f} %"
            )
            return RiskParityResult(False, (msg,), block_reason=msg)
        return RiskParityResult(True, ())

    if fxmate_risk.mode == "fixed_lot":
        if fxmate_risk.fixed_lot is None or fxmate_risk.fixed_lot <= 0:
            return RiskParityResult(False, (), block_reason="fixed_lot FX Mate invalide")
        warnings.append(
            f"FX Mate en lot fixe ({fxmate_risk.fixed_lot}) : le risque réel en % varie selon l'actif et la distance SL ; "
            "vérifier la compatibilité avec le capital et le lot minimal Vantage."
        )
        if fxmate_risk.account_balance_eur is not None and fxmate_risk.account_balance_eur < 250.0 and envelope.symbol in ("BTC", "ETH"):
            msg = (
                f"capital déclaré ({fxmate_risk.account_balance_eur:.2f} €) insuffisant pour un lot fixe "
                f"{fxmate_risk.fixed_lot} sur {envelope.symbol} sans violer la gestion du risque Armand"
            )
            return RiskParityResult(False, tuple(warnings), block_reason=msg)
        return RiskParityResult(True, tuple(warnings))

    return RiskParityResult(True, (f"mode FX Mate '{fxmate_risk.mode}' : vérifier manuellement la parité de risque",))


@dataclass(frozen=True)
class FXMateChannelProfile:
    """Declarative channel capability & template profile for FX Mate.

    By default (`strict_documented_only()`), ONLY features publicly evidenced on fxmate.io are enabled
    (structured market entry with symbol, BUY/SELL, single SL, single TP). Any additional feature
    requires explicit verification with FX Mate support during Thybor's channel onboarding and a
    confirmed template string — never invented by code.
    """

    profile_name: str = "fxmate-strict-documented-2026-11-24"
    verified_with_fxmate_support: bool = False
    supports_market_orders: bool = True
    supports_limit_orders: bool = False
    supports_multi_tp: bool = False
    supports_limit_modify: bool = False
    supports_limit_cancel: bool = False
    supports_sl_modify: bool = False
    supports_break_even_cmd: bool = False
    supports_partial_close_cmd: bool = False
    supports_full_close_cmd: bool = False
    supports_execution_reconciliation_api: bool = False
    use_tp1_as_single_tp_fallback: bool = True
    # Confirmed custom templates (populated ONLY from FX Mate onboarding confirmation, never invented)
    custom_templates: dict[str, str] = field(default_factory=dict)

    @classmethod
    def strict_documented_only(cls) -> FXMateChannelProfile:
        """Default fail-closed profile strictly limited to capabilities publicly confirmed on fxmate.io."""
        return cls()


def fxmate_compatibility_matrix() -> list[dict[str, str]]:
    """Structured compatibility matrix between Armand V5.2 requirements and FX Mate public facts."""
    return [
        {
            "feature": "Ordre au marché (BUY / SELL + SL + 1 TP)",
            "armand_requirement": "Entrée marché lorsque le prix traverse le POI (±0,05 %)",
            "fxmate_status": CapabilityStatus.PUBLICLY_DOCUMENTED.value,
            "evidence": "fxmate.io/start et /pro : signaux structurés (entrée, SL, TP) + démo interactive MT5 BUY/SELL + SL + TP.",
            "alternative": "Pris en charge directement après validation du gabarit de canal avec le support FX Mate.",
        },
        {
            "feature": "Ordre limite en attente (BUY LIMIT / SELL LIMIT)",
            "armand_requirement": "Entrée limite au POI ajusté (POI × 0,999 long / × 1,001 short)",
            "fxmate_status": CapabilityStatus.UNVERIFIED_ONBOARDING_REQUIRED.value,
            "evidence": "Non mentionné sur fxmate.io ; la démo /start ne montre que l'entrée au marché.",
            "alternative": "Si non supporté : le moteur ATO surveille le POI localement et n'émet un signal MARCHÉ qu'au déclenchement réel du prix sur le POI.",
        },
        {
            "feature": "Modification d'ordre limite (écart POI > 0,1 %) et annulation",
            "armand_requirement": "Ré-analyse toutes les 10 min : annuler/replacer tout ordre déplacé ou invalidé",
            "fxmate_status": CapabilityStatus.UNVERIFIED_ONBOARDING_REQUIRED.value,
            "evidence": "Aucune syntaxe publique d'annulation/modification d'ordre en attente sur fxmate.io.",
            "alternative": "Gérer les ordres en attente localement dans le moteur ATO et n'envoyer que l'ordre au marché validé au moment du déclenchement.",
        },
        {
            "feature": "TP multiples (TP1 +50 % ROI / TP2 +100 % ou +150 % ROI) & clôture partielle 50 %",
            "armand_requirement": "Clôturer exactement 50 % à +50 % ROI, puis le reste à +100 %/+150 % ROI",
            "fxmate_status": CapabilityStatus.UNVERIFIED_ONBOARDING_REQUIRED.value,
            "evidence": "fxmate.io mentionne un SL et un TP ; aucun détail public sur le split multi-TP ou les commandes reply de clôture partielle.",
            "alternative": "Option A : si FX Mate supporte le split TP1/TP2 en dashboard, configurer 50 %/50 %. Option B : 2 signaux indépendants de demi-risque (ticket TP1 + ticket TP2) si le canal l'autorise. Option C : mode 1 seul TP conservateur.",
        },
        {
            "feature": "Passage au break-even (+35 % ROI -> SL au prix d'entrée)",
            "armand_requirement": "Dès +35 % ROI, remonter le SL au prix d'entrée (ne recule jamais)",
            "fxmate_status": CapabilityStatus.UNVERIFIED_ONBOARDING_REQUIRED.value,
            "evidence": "Aucune commande Telegram BE documentée publiquement sur fxmate.io.",
            "alternative": "Vérifier si le dashboard FX Mate propose une règle auto-BE en pips/%, ou utiliser un EA MT5 dédié si les conditions Vantage le permettent.",
        },
        {
            "feature": "Dimensionnement exact (4 % marge isolée × levier 30)",
            "armand_requirement": "Quantité = (4 % solde × 30) / prix en marge isolée",
            "fxmate_status": CapabilityStatus.UNVERIFIED_ONBOARDING_REQUIRED.value,
            "evidence": "fxmate.io indique que l'utilisateur règle son lot/risque dans le dashboard FX Mate : risque de divergence silencieuse.",
            "alternative": "Configurer explicitement le risque FX Mate en % fixe cohérent (ex. 1,4 % max ou moins en variante R1/R4) et activer `RiskParityGuard`.",
        },
        {
            "feature": "Réconciliation exécution (signaux envoyés vs tickets MT5 exécutés)",
            "armand_requirement": "Confirmer ouverture, prix rempli, lot réel, clôtures et écarts",
            "fxmate_status": CapabilityStatus.UNAVAILABLE_NO_PUBLIC_API.value,
            "evidence": "Aucune API/webhook de retour d'exécution documentée sur fxmate.io (notifications téléphone/dashboard seulement).",
            "alternative": "Réconciliation hors-ligne via export en lecture seule de l'historique MT5 (conforme à la règle 2 d'ATO) via `FXMateReconciler`.",
        },
        {
            "feature": "Univers 8 cryptoactifs chez Vantage",
            "armand_requirement": "BTC, ETH, SOL, XRP, ZEC, INJ, PUMP, HYPE",
            "fxmate_status": CapabilityStatus.UNVERIFIED_ONBOARDING_REQUIRED.value,
            "evidence": "Dépend du courtier Vantage (CFD) : BTC/ETH/SOL/XRP standards ; ZEC/INJ/PUMP/HYPE non confirmés ou absents.",
            "alternative": "Limiter la transmission FX Mate/Vantage aux seuls symboles vérifiés dans Market Watch Vantage (`VantageSymbolMapper` fail-closed).",
        },
    ]


class FXMateAdapter:
    """Adapter rendering Armand Telegram envelopes into FX Mate-compatible messages WITHOUT inventing syntax."""

    name = "fxmate-adapter-v1"

    def __init__(
        self,
        profile: FXMateChannelProfile | None = None,
        symbol_mapper: VantageSymbolMapper | None = None,
        risk_config: FXMateRiskConfig | None = None,
        *,
        armand_expected_risk_pct: float = 0.014,
        block_on_unknown_risk: bool = True,
    ):
        self.profile = profile or FXMateChannelProfile.strict_documented_only()
        self.symbol_mapper = symbol_mapper or VantageSymbolMapper()
        self.risk_config = risk_config or FXMateRiskConfig()
        self.armand_expected_risk_pct = armand_expected_risk_pct
        self.block_on_unknown_risk = block_on_unknown_risk

    def render(self, env: TelegramSignalEnvelope) -> RenderedTelegramMessage:
        # 1. Never send internal execution confirmations into an FX Mate command channel (prevents double trades!)
        if env.category == SignalCategory.EXECUTION_CONFIRMATION and env.event_type == EngineEventType.OPEN_CONFIRMED:
            return RenderedTelegramMessage(
                ok=False,
                adapter_name=self.name,
                text="",
                block_reason="confirmation d'exécution non émise sur le canal de commande FX Mate (évite un doublon d'ordre)",
            )

        # 2. Emergency stop is always emitted as an explicit human/operator alert (NOT a trade order)
        if env.event_type == EngineEventType.EMERGENCY_STOP:
            return RenderedTelegramMessage(
                ok=True,
                adapter_name=self.name,
                text=f"[ALERTE OPERATEUR — NE PAS EXECUTER] ARRÊT D'URGENCE ATO ARMAND\nRaison: {env.payload.get('reason', 'non précisée')}\nAction requise: couper la réplication dans le dashboard FX Mate.",
                warnings=("FX Mate ne dispose d'aucune commande documentée d'arrêt d'urgence par Telegram : coupure manuelle requise dans le dashboard.",),
                metadata={"operator_alert_only": True},
            )

        # 3. Symbol mapping to Vantage MT5 CFD (fail-closed)
        vantage_sym, mapping, sym_err = self.symbol_mapper.resolve(env.symbol)
        if sym_err or vantage_sym is None:
            return RenderedTelegramMessage(
                ok=False,
                adapter_name=self.name,
                text="",
                block_reason=sym_err or "symbole Vantage indisponible",
            )

        # 4. Risk parity guard on new entries
        warnings: list[str] = []
        if env.event_type == EngineEventType.NEW_SIGNAL:
            rp = check_fxmate_risk_parity(
                env,
                self.risk_config,
                armand_expected_risk_pct=self.armand_expected_risk_pct,
                block_on_unknown=self.block_on_unknown_risk,
            )
            warnings.extend(rp.warnings)
            if not rp.ok:
                return RenderedTelegramMessage(
                    ok=False,
                    adapter_name=self.name,
                    text="",
                    warnings=tuple(warnings),
                    block_reason=rp.block_reason,
                )

        # 5. Event-type capability enforcement (never invent undocumented FX Mate syntax!)
        side = "BUY" if env.direction > 0 else "SELL"
        p = env.payload

        if env.event_type == EngineEventType.NEW_SIGNAL:
            order_type = str(p.get("order_type", "LIMIT")).upper()
            if order_type == "LIMIT" and not self.profile.supports_limit_orders:
                return RenderedTelegramMessage(
                    ok=False,
                    adapter_name=self.name,
                    text="",
                    warnings=tuple(warnings),
                    block_reason=(
                        "ordre LIMIT non confirmé par la documentation publique FX Mate : "
                        "confirmer le gabarit LIMIT lors de l'onboarding FX Mate ou utiliser le mode déclenchement marché local ATO"
                    ),
                )
            if order_type == "MARKET" and not self.profile.supports_market_orders:
                return RenderedTelegramMessage(ok=False, adapter_name=self.name, text="", block_reason="ordres marché désactivés dans le profil")

            # Format strictly using documented fields (Direction, Symbol, Entry, SL, TP) — or verified onboarding template
            if "NEW_SIGNAL" in self.profile.custom_templates and self.profile.verified_with_fxmate_support:
                text = self.profile.custom_templates["NEW_SIGNAL"].format(
                    side=side,
                    order_type=order_type,
                    symbol=vantage_sym,
                    entry=p["entry_price"],
                    sl=p["sl"],
                    tp1=p["tp1"],
                    tp2=p["tp2"],
                    signal_id=env.signal_id,
                )
            else:
                # Documented core fields on fxmate.io: direction, instrument, entry, SL, TP
                tp_target = p["tp1"] if (not self.profile.supports_multi_tp and self.profile.use_tp1_as_single_tp_fallback) else p["tp2"]
                lines = [
                    f"{side} {vantage_sym}" if order_type == "MARKET" else f"{side} LIMIT {vantage_sym}",
                    f"Entry: {p['entry_price']}" if order_type != "MARKET" else f"Entry: MARKET ({p['entry_price']})",
                    f"SL: {p['sl']}",
                ]
                if self.profile.supports_multi_tp:
                    lines.append(f"TP1: {p['tp1']}")
                    lines.append(f"TP2: {p['tp2']}")
                else:
                    lines.append(f"TP: {tp_target}")
                    warnings.append(
                        f"Multi-TP non confirmé dans le profil FX Mate : TP unique fixé à {tp_target} (TP1={p['tp1']}, TP2={p['tp2']})."
                    )
                lines.append(f"Ref: {env.signal_id}")
                text = "\n".join(lines)
                if not self.profile.verified_with_fxmate_support:
                    warnings.append("Gabarit structuré standard non encore validé avec le support FX Mate (test dry-run uniquement).")

            return RenderedTelegramMessage(
                ok=True,
                adapter_name=self.name,
                text=text,
                warnings=tuple(warnings),
                metadata={"vantage_symbol": vantage_sym, "armand_symbol": env.symbol, "order_type": order_type},
            )

        # Follow-up management events: ONLY emitted if explicitly confirmed in a verified FX Mate channel profile
        cap_map = {
            EngineEventType.MODIFY_ENTRY: ("supports_limit_modify", "modification d'ordre limite"),
            EngineEventType.CANCEL_ORDER: ("supports_limit_cancel", "annulation d'ordre en attente"),
            EngineEventType.MODIFY_SL: ("supports_sl_modify", "modification de stop-loss"),
            EngineEventType.MOVE_BREAK_EVEN: ("supports_break_even_cmd", "commande break-even par Telegram"),
            EngineEventType.PARTIAL_TP: ("supports_partial_close_cmd", "clôture partielle 50 % par Telegram"),
            EngineEventType.FINAL_TP_CLOSE: ("supports_full_close_cmd", "clôture finale par Telegram"),
            EngineEventType.LOSS_CLOSE: ("supports_full_close_cmd", "clôture perdante par Telegram"),
        }
        if env.event_type in cap_map:
            attr, label = cap_map[env.event_type]
            if not getattr(self.profile, attr, False) or not self.profile.verified_with_fxmate_support:
                return RenderedTelegramMessage(
                    ok=False,
                    adapter_name=self.name,
                    text="",
                    warnings=tuple(warnings),
                    block_reason=f"{label} non documentée publiquement par FX Mate et non vérifiée dans le profil canal (aucune syntaxe inventée)",
                )
            tpl = self.profile.custom_templates.get(env.event_type.value)
            if not tpl:
                return RenderedTelegramMessage(
                    ok=False,
                    adapter_name=self.name,
                    text="",
                    block_reason=f"gabarit vérifié absent pour {env.event_type.value} dans le profil FX Mate",
                )
            text = tpl.format(symbol=vantage_sym, side=side, signal_id=env.signal_id, **p)
            return RenderedTelegramMessage(
                ok=True,
                adapter_name=self.name,
                text=text,
                reply_to_message_id=env.parent_message_id,
                warnings=tuple(warnings),
                metadata={"vantage_symbol": vantage_sym, "armand_symbol": env.symbol},
            )

        return RenderedTelegramMessage(ok=False, adapter_name=self.name, text="", block_reason=f"événement non géré : {env.event_type.value}")


@dataclass(frozen=True)
class SentSignalRecord:
    signal_id: str
    symbol: str
    vantage_symbol: str
    direction: int
    sent_at: str
    expected_entry: float
    expected_sl: float
    expected_lots: float | None = None


@dataclass(frozen=True)
class ObservedMT5Execution:
    ticket: str
    symbol: str
    direction: int
    opened_at: str
    fill_price: float
    sl: float | None
    lots: float
    comment: str = ""


class FXMateReconciler:
    """Offline reconciliation between Telegram signals sent to FX Mate and read-only MT5 execution reports.

    Because fxmate.io documents no programmatic execution callback/API, reconciliation matches sent
    signals against read-only MT5 trade exports (symbol + direction + time window / signal comment).
    """

    def __init__(self, max_time_delta_seconds: int = 120, max_price_slip_pct: float = 0.005, max_lot_drift_pct: float = 0.20):
        self.max_time_delta_seconds = max_time_delta_seconds
        self.max_price_slip_pct = max_price_slip_pct
        self.max_lot_drift_pct = max_lot_drift_pct

    def reconcile(
        self,
        sent: list[SentSignalRecord],
        executed: list[ObservedMT5Execution],
    ) -> dict[str, Any]:
        from datetime import datetime

        matched: list[dict[str, Any]] = []
        missing: list[dict[str, Any]] = []
        used_tickets: set[str] = set()
        anomalies: list[str] = []

        for s in sent:
            t_sent = datetime.fromisoformat(s.sent_at)
            best: ObservedMT5Execution | None = None
            best_dt = float("inf")
            for ex in executed:
                if ex.ticket in used_tickets:
                    continue
                sym_clean = ex.symbol.rstrip("+").removesuffix(".s").upper()
                if sym_clean != s.vantage_symbol.rstrip("+").removesuffix(".s").upper():
                    continue
                if ex.direction != s.direction:
                    continue
                dt = abs((datetime.fromisoformat(ex.opened_at) - t_sent).total_seconds())
                if s.signal_id in ex.comment or dt <= self.max_time_delta_seconds:
                    if dt < best_dt:
                        best, best_dt = ex, dt
            if best is None:
                missing.append({"signal_id": s.signal_id, "symbol": s.vantage_symbol, "sent_at": s.sent_at})
                anomalies.append(f"signal non exécuté sur MT5 : {s.signal_id} ({s.vantage_symbol})")
                continue
            used_tickets.add(best.ticket)
            slip_pct = abs(best.fill_price - s.expected_entry) / s.expected_entry if s.expected_entry > 0 else 0.0
            row_issues: list[str] = []
            if best.sl is None or best.sl <= 0:
                row_issues.append("SL absent sur la position exécutée")
            if slip_pct > self.max_price_slip_pct:
                row_issues.append(f"glissement excessif ({slip_pct * 100:.2f} %)")
            if s.expected_lots and s.expected_lots > 0:
                lot_drift = abs(best.lots - s.expected_lots) / s.expected_lots
                if lot_drift > self.max_lot_drift_pct:
                    row_issues.append(f"dérive de lot FX Mate ({best.lots} vs attendu {s.expected_lots})")
            anomalies.extend(f"{s.signal_id} ({best.ticket}): {iss}" for iss in row_issues)
            matched.append(
                {
                    "signal_id": s.signal_id,
                    "ticket": best.ticket,
                    "symbol": best.symbol,
                    "latency_sec": round(best_dt, 1),
                    "slip_pct": round(slip_pct * 100.0, 4),
                    "lots": best.lots,
                    "sl_present": best.sl is not None and best.sl > 0,
                    "issues": row_issues,
                }
            )

        orphans = [
            {"ticket": ex.ticket, "symbol": ex.symbol, "opened_at": ex.opened_at, "lots": ex.lots}
            for ex in executed
            if ex.ticket not in used_tickets
        ]
        for o in orphans:
            anomalies.append(f"position orpheline sur MT5 sans signal ATO : ticket {o['ticket']} ({o['symbol']})")

        return {
            "fxmate_realtime_api_available": False,
            "reconciliation_mode": "offline_mt5_readonly_export",
            "sent_count": len(sent),
            "executed_count": len(executed),
            "matched_count": len(matched),
            "missing_signals": missing,
            "orphan_executions": orphans,
            "anomalies": anomalies,
            "matched": matched,
        }
