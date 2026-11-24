# Guide d'installation et de vérification — ATO Armand V5.2 & Intégration FX Mate (Thybor)

**Public :** propriétaire du projet et Thybor.  
**Statut opérationnel :** **SIMULATION ET DRY-RUN UNIQUEMENT.** Aucun ordre réel ou démo n'est exécuté par ce logiciel. Aucun signal n'est publié sur un canal relié à un compte de trading réel.  
**Environnement indépendant :** worktree `traider-pro-armand`, branche `armand/v5.2` (issu d'ATO Frontier 0.2.0 `20d6188`). Le robot ATO Gold Pilot 0.3.1 Demo et les résultats historiques de Frontier sont intégralement préservés dans leurs environnements respectifs.

---

## 1. Prérequis et installation locale

Prérequis : macOS ou Linux, Python 3.12 (`python3.12`).

```bash
cd /Users/eulogemabiala/Desktop/Developer/traider-pro-armand/quant
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.lock
.venv/bin/pip install --no-deps -e .
```

### Vérifier l'installation et tous les garde-fous
```bash
# Tests unitaires, causalité, machine à états, Telegram, FX Mate, Vantage et sécurité
.venv/bin/pytest -q tests/test_armand.py tests/test_research_library.py tests/test_metrics_storage_safety.py

# Vérification statique du code
.venv/bin/ruff check --no-cache src/ai_trader_optimizer/armand tests/test_armand.py scripts/run_armand_experiment.py scripts/armand_telegram_dryrun.py

# Intégrité de la bibliothèque de recherche
python3 ../trading-research-library/tools/library.py verify
```

---

## 2. Reproduire le backtest historique (EXP-0014, 8 futures crypto, 1 an)

Les données Binance Vision USD-M Futures (`klines 5m` + `fundingRate 8h`, CC BY-NC-SA 4.0 — **recherche personnelle hors production uniquement**, jamais commitées dans Git) sont téléchargées avec vérification SHA-256 dans `quant/data/armand/clean/`.

```bash
cd /Users/eulogemabiala/Desktop/Developer/traider-pro-armand/quant

# 1. Télécharger/vérifier les 13 mois (2025-10 échauffement + 2025-11 -> 2026-10)
.venv/bin/python -c '
from ai_trader_optimizer.armand.data import download_binance_futures_dataset
months = ["2025-10","2025-11","2025-12","2026-01","2026-02","2026-03","2026-04","2026-05","2026-06","2026-07","2026-08","2026-09","2026-10"]
download_binance_futures_dataset(months)
'

# 2. Rejouer V5.2-ORIG + 4 variantes pré-enregistrées (R1..R4) + 8 sensibilités
.venv/bin/python scripts/run_armand_experiment.py
```

Les artefacts générés sont écrits dans `docs/armand/results/` (`exp_0014_armand_results.json`, `*_trades.csv`, `*_equity_daily.csv`).

---

## 3. Tester ATO Telegram Signals et `FXMateAdapter` en mode dry-run (sans réseau)

Aucun jeton Telegram ni aucun compte broker n'est requis pour tester toute la chaîne d'événements, la déduplication, l'expiration et la matrice de compatibilité FX Mate :

```bash
cd /Users/eulogemabiala/Desktop/Developer/traider-pro-armand/quant

# Mode 1 : Canal privé canonique (tous les 10 types d'événements + séparation théorique/exécution)
.venv/bin/python scripts/armand_telegram_dryrun.py --mode canonical

# Mode 2 : Adaptateur FX Mate strict (strictement limité aux fonctions documentées sur fxmate.io)
.venv/bin/python scripts/armand_telegram_dryrun.py --mode fxmate-strict --broker-suffix "+"
```

Vérifications attendues dans le journal local (`quant/data/armand/dryrun_logs/`) :
- `NEW_SIGNAL` marché sur `BTC` (`BTCUSD+`) : **publié** avec `SL`, `TP`, référence unique `SIG-BTC-001` et avertissement si le profil n'est pas encore validé avec le support FX Mate.
- `NEW_SIGNAL` limite sur `ETH` : **bloqué** en mode `fxmate-strict` tant que FX Mate n'a pas confirmé par écrit le gabarit `BUY LIMIT / SELL LIMIT`.
- `NEW_SIGNAL` sur `PUMP` : **bloqué** (`VantageSymbolMapper` fail-closed : symbole absent des CFD Vantage standards).
- `OPEN_CONFIRMED` : **bloqué** sur le canal de commande FX Mate pour éviter toute double ouverture.
- `MOVE_BREAK_EVEN` et `PARTIAL_TP` : **bloqués** en mode `fxmate-strict` (aucune syntaxe inventée).
- `EMERGENCY_STOP` : **publié** en alerte opérateur non exécutable.
- Relancer la même commande une seconde fois : tous les événements déjà envoyés sont bloqués en **`DUPLICATE_BLOCKED`** grâce au registre persistant sur disque (`state_*.json`).

---

## 4. Procédure de préparation d'un canal Telegram de test déconnecté avec Thybor

> **IMPORTANT — SÉCURITÉ :** ne jamais connecter un compte réel, ne jamais contourner les restrictions Vantage, et ne jamais stocker de jeton bot Telegram dans Git, `.env` commité ou les journaux.

### Étape A — Vérification courtier Vantage (préalable obligatoire)
Remplir `mt5/BROKER_CHECKLIST.md` directement depuis le terminal MT5 Vantage de Thybor (clic droit sur chaque symbole dans *Observation du marché → Spécification*) :
1. Liste exacte des symboles crypto disponibles (`BTCUSD`, `ETHUSD`, `SOLUSD`, `XRPUSD`, et vérification explicite de `ZEC`, `INJ`, `PUMP`, `HYPE`) avec leur **suffixe exact** (`.s`, `+`, aucun).
2. `Contract size`, `Volume min`, `Volume step`, levier crypto effectif sur l'entité du compte, `Stops level`, spreads moyens/nocturnes, swaps long/short, horaires week-end.
3. Confirmer la faisabilité du capital : **un compte de 50 € est incompatible** avec `BTCUSD` (0,01 lot ≈ 900 $) et la clôture partielle 50 % (≥ 0,02 lot ≈ 1 800 $, exigeant ≥ 1 389 €). Voir `docs/armand/COMPATIBILITE_MT5_VANTAGE.md`.

### Étape B — Vérification des ambiguïtés de la stratégie avec Thybor
Obtenir les réponses écrites de Thybor aux 6 questions listées dans `docs/armand/SPECIFICATION_ARMAND_V52.md` (§ 4), en particulier :
- définitions exactes de `win_hi`, `win_lo`, `after_hi`, `after_lo` et du biais H4 ;
- correction du bug du seuil de `0,1 %` sur les ordres au repos longs ;
- définition chiffrée de « prix trop loin » et « ratio R:R dégradé ».

### Étape C — Canal Telegram privé de test (déconnecté de tout compte de trading)
1. Créer un canal Telegram privé dédié **uniquement aux tests** (ex. `ATO-Armand-Test-Offline`), **non relié à FX Mate** dans un premier temps.
2. Si un bot Telegram de test est ultérieurement utilisé (uniquement après accord explicite du propriétaire), conserver le token hors Git dans une variable d'environnement locale et l'identifiant du canal dans `ATO_TELEGRAM_TEST_CHANNEL_ALLOWLIST`. **Dans ce build de recherche, `TELEGRAM_LIVE_BRIDGE_ENABLED = False` empêche tout envoi vers un canal connecté à l'exécution.**
3. Contacter le support FX Mate sur Telegram (onboarding officiel décrit sur `fxmate.io/start` et `/pro`) avec des exemples de messages issus du dry-run pour obtenir confirmation écrite de :
   - la grammaire exacte reconnue pour `BUY/SELL` marché, `BUY LIMIT / SELL LIMIT`, `SL`, `TP1/TP2` ;
   - le support ou non des commandes de réponse (`reply_to_message_id`) pour annulation, modification, break-even et clôture partielle 50 % ;
   - le mode exact de calcul de lot configuré dans le dashboard FX Mate (à renseigner dans `FXMateRiskConfig` afin que `check_fxmate_risk_parity()` empêche toute dérive silencieuse).

### Étape D — Réconciliation hors-ligne des exécutions
FX Mate ne documentant aucune API de retour d'exécution, toute vérification future sur un compte de test autorisé se fait **hors-ligne en lecture seule** à partir de l'historique MT5 exporté, via `FXMateReconciler.reconcile(sent_signals, observed_mt5_executions)`, qui détecte automatiquement :
- les signaux envoyés mais non exécutés (`missing_signals`),
- les positions orphelines sur MT5 sans signal ATO (`orphan_executions`),
- l'absence de stop-loss (`SL absent`),
- le glissement excessif et les dérives de lot silencieuses induites par FX Mate (`dérive de lot`).
