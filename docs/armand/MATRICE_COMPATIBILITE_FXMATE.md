# ATO Armand V5.2 — Étude FX Mate & Matrice de compatibilité Telegram

**Date d'analyse :** 2026-11-24  
**Source officielle inspectée :** `https://www.fxmate.io/`, `/start`, `/pro`, `/go` (consultées directement le 2026-11-24).  
**Module implémenté :** `quant/src/ai_trader_optimizer/armand/fxmate.py` (`FXMateAdapter`, `FXMateChannelProfile`, `VantageSymbolMapper`, `check_fxmate_risk_parity`, `FXMateReconciler`) et `quant/src/ai_trader_optimizer/armand/telegram.py` (`TelegramSignalPublisher`, `SimulatedTelegramChannel`, `GuardedTelegramTestTransport`).  
**Règle absolue appliquée :** aucune syntaxe FX Mate non documentée n'est inventée ; aucune publication n'est envoyée vers un canal connecté à un compte réel ou démo (`TELEGRAM_LIVE_BRIDGE_ENABLED = False`).

---

## 1. Ce que la documentation publique officielle de FX Mate confirme (et ce qu'elle ne dit pas)

### 1.1 Faits vérifiés sur `fxmate.io` (2026-11-24)
1. **Architecture cloud sans VPS :** FX Mate relie le compte broker de l'utilisateur (MetaTrader 5 confirmé dans la démo interactive de `/start`) à un canal Telegram ou à du mirror trading, sans ordinateur allumé ni VPS.
2. **Configuration sur mesure par canal (onboarding Telegram) :** FX Mate ne publie **aucune grammaire publique figée**, ni `/docs`, ni `/faq`, ni API publique. Les pages `/start` et `/pro` indiquent explicitement :
   - *« FX Mate fonctionne avec les canaux Telegram qui postent des signaux structurés (entrée, SL, TP). »*
   - *« On configure FX Mate pour ton canal : le format de tes signaux, tes instruments, tes règles. Une seule fois. »*
   - *« FX Mate apprend à lire ses signaux : entrée, sens, SL, TP. »*
3. **Démo interactive publique (`/start`) :** le widget de démonstration envoie sur un compte MT5 de démo un signal composé uniquement de :
   - Sens : `BUY` / `SELL`
   - Instrument : un choix entre `XAUUSD (Or)`, `EURUSD`, `GBPUSD`. **La gestion des suffixes courtier n'est pas documentée.** (La version précédente parlait d'une « normalisation des suffixes `.s`, `+` », ce que les pages ne disent pas : corrigé le 2026-11-24.) **Les cryptos ne sont mentionnées sur aucune page.**
   - Entrée : **au prix du marché**
   - Un seul `Stop Loss` (`SL`) et un seul `Take Profit` (`TP`)
   - Lot `0.01`, « Un trade à la fois », « Clôture auto après 45 s » : ce sont les réglages du widget de démonstration, pas des règles de FX Mate
4. **Gestion du risque côté tableau de bord FX Mate :** `/start` et `/go` précisent *« tu règles ton niveau de risque et tes limites depuis ton propre dashboard »*. **Conséquence critique :** FX Mate calcule les lots selon le réglage du dashboard utilisateur, et **non** selon la formule Armand (`4 % du solde × levier 30 / prix`).

### 1.2 Points NON documentés publiquement sur `fxmate.io`
- Support des **ordres limites en attente** (`BUY LIMIT` / `SELL LIMIT`).
- Support des **modifications d'entrée** (déplacement du POI > 0,1 %) et **annulations d'ordres au repos**.
- Support des **TP multiples** (`TP1` +50 % ROI / `TP2` +100 % ou +150 % ROI) et des **clôtures partielles 50 %**.
- Support des **commandes de modification de SL** et de **passage au break-even** via message Telegram ou réponse (`reply_to_message_id`).
- Existence d'une **API / webhook de retour d'exécution** permettant de réconcilier automatiquement les tickets MT5 ouverts avec les signaux envoyés.

---

## 2. Matrice de compatibilité Armand V5.2 ↔ FX Mate ↔ Vantage MT5

| Fonctionnalité Armand V5.2 | Exigence stratégie | Statut FX Mate (vérifié 2026-11-24) | Comportement par défaut de `FXMateAdapter` | Alternative compatible recommandée |
|---|---|---|---|---|
| **Ordre au marché (`BUY`/`SELL` + `SL` + `TP`)** | Entrée marché si le prix traverse le POI (±0,05 %) | **DOCUMENTÉ** (`fxmate.io/start`, `/pro`) | Autorisé en dry-run avec symbole Vantage mappé et parité de risque validée | Valider le gabarit exact lors de l'onboarding Telegram FX Mate |
| **Ordre limite (`BUY LIMIT` / `SELL LIMIT`)** | Entrée limite au POI ajusté (`×0,999` / `×1,001`) | **NON DOCUMENTÉ** — à confirmer avec FX Mate | **Bloqué par défaut** (`strict_documented_only()`) ; jamais de syntaxe inventée | **Alternative robuste :** le moteur ATO surveille le POI localement et n'émet un signal **MARCHÉ** qu'au moment exact où le prix atteint le POI |
| **Modification d'entrée (> 0,1 %) & Annulation** | Ré-analyse toutes les 10 min, annulation/replacement | **NON DOCUMENTÉ** — à confirmer avec FX Mate | **Bloqué par défaut** sans profil vérifié | Même alternative : gérer les ordres en attente localement côté ATO, n'émettre que les exécutions déclenchées |
| **TP multiples (TP1 +50 % / TP2 +100–150 %) & clôture partielle 50 %** | Fermer 50 % à TP1, 50 % à TP2 | **NON DOCUMENTÉ** — à confirmer avec FX Mate | Mode TP unique par défaut (`TP = TP1` conservateur) + avertissement explicite ; commande `PARTIAL_TP` bloquée | Option A : split TP1/TP2 natif dans le dashboard FX Mate si confirmé. Option B : 2 tickets indépendants de demi-risque si autorisé. Option C : TP unique |
| **Passage au Break-Even (+35 % ROI)** | Remonter SL à l'entrée (ne recule jamais) | **NON DOCUMENTÉ** — à confirmer avec FX Mate | **Bloqué par défaut** (aucune commande BE inventée) | Vérifier l'option *Auto-BE* dans le dashboard FX Mate ; à défaut, suivi dans le profil confirmé avec le support |
| **Modification de SL / Clôture anticipée** | Resserrage SL ou sortie d'urgence | **NON DOCUMENTÉ** — à confirmer avec FX Mate | **Bloqué par défaut** ; `EMERGENCY_STOP` publié en alerte opérateur humaine | Coupure en un clic dans le dashboard FX Mate par l'opérateur |
| **Dimensionnement (4 % marge × levier 30 isolé)** | Quantité exacte + marge isolée | **RISQUE DE DÉRIVE SILENCIEUSE** (dashboard FX Mate) | **`check_fxmate_risk_parity()` bloque** si le mode FX Mate est `unknown` ou dérive de > 20 % | Déclarer explicitement `FXMateRiskConfig` cohérent avec le dashboard et vérifier sur compte de test déconnecté |
| **Univers 8 cryptoactifs chez Vantage** | `BTC, ETH, SOL, XRP, ZEC, INJ, PUMP, HYPE` | **PARTIEL (4/8 standards)** | `VantageSymbolMapper` refuse fail-closed `ZEC`, `INJ`, `PUMP`, `HYPE` tant que non vérifiés dans MT5 | Restreindre le canal FX Mate/Vantage aux seuls symboles vérifiés dans Market Watch Vantage (`BTCUSD`, `ETHUSD`, `SOLUSD`, `XRPUSD` + suffixe éventuel) |
| **Réconciliation signaux ↔ ordres exécutés** | Vérifier ouverture, lot, SL, glissement, orphelins | **INDISPONIBLE PUBLIQUEMENT** (aucune API documentée) | `FXMateReconciler` signale `fxmate_realtime_api_available = False` | Réconciliation hors-ligne via export en lecture seule de l'historique MT5 (conforme règle 2 d'ATO) |

---

## 3. Protections intégrées contre les incidents de transmission

1. **Séparation stricte des catégories de messages :**
   - `THEORETICAL_SIGNAL` (`NEW_SIGNAL`, `MODIFY_ENTRY`, `CANCEL_ORDER`) : intention de stratégie, clairement séparée des confirmations d'exécution.
   - `EXECUTION_CONFIRMATION` (`OPEN_CONFIRMED`, `MODIFY_SL`, `MOVE_BREAK_EVEN`, `PARTIAL_TP`, `FINAL_TP_CLOSE`, `LOSS_CLOSE`) : `FXMateAdapter` bloque volontairement `OPEN_CONFIRMED` sur le canal de commande pour empêcher toute ouverture en double.
   - `SAFETY_ALERT` (`EMERGENCY_STOP`) : toujours émis en alerte opérateur non exécutable.
2. **Identifiants uniques, horodatage UTC et expiration TTL :**
   - Chaque événement possède `event_id`, `signal_id`, `idempotency_key`, `timestamp` UTC et `expires_at`.
   - Tout signal dépassant `expires_at` est rejeté (`EXPIRED_BLOCKED`) avant envoi.
3. **Anti-doublon persistant (crash-safe) :**
   - Écriture atomique sur disque (`state_path`) **avant** publication (`write-ahead`, repris d'ATO Frontier 0.2.0) : un redémarrage ne renvoie jamais un signal déjà publié.
4. **Contrôle de complétude et de cohérence des prix :**
   - Refus immédiat (`INCOMPLETE_BLOCKED`) si `SL`, `TP1`, `TP2` ou `entry_price` manque ou viole `SL < entrée < TP1 < TP2` (BUY) / `TP2 < TP1 < entrée < SL` (SELL).
5. **Verrou de sécurité canal réel :**
   - `TELEGRAM_LIVE_BRIDGE_ENABLED = False` par construction. Toute instanciation de transport avec `connected_to_execution=True` lève `TelegramSafetyError`.

---

## 4. Questions à trancher lors de l'onboarding FX Mate avec Thybor

Avant de remplacer le profil `strict_documented_only()` par un `FXMateChannelProfile(verified_with_fxmate_support=True)`, obtenir de FX Mate (par écrit dans le chat Telegram d'onboarding) :
1. Le gabarit exact reconnu pour `BUY` / `SELL` marché et (si supporté) `BUY LIMIT` / `SELL LIMIT`.
2. La prise en charge (oui/non) et la syntaxe exacte des réponses Telegram (`reply_to_message_id`) pour : annulation d'ordre limite, modification d'entrée, déplacement du SL au break-even, clôture partielle 50 %.
3. La méthode exacte de calcul de lot configurée dans le dashboard FX Mate de Thybor (lot fixe, % de risque au SL, ou % de marge) et sa compatibilité avec les contrats CFD crypto de Vantage.
4. La liste exacte des symboles crypto CFD actifs sur le serveur MT5 Vantage de Thybor, avec leur suffixe exact (`.s`, `+`, etc.).
