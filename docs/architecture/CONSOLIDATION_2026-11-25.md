# Consolidation de l'architecture — 2026-11-25

**Branche :** `consolidation/2026-11-25` (worktree `traider-pro-consolidation`), issue d'`armand/v5.2`, qui contient déjà `frontier/operation` et `research/trading-library`. **Aucune fusion n'a été faite** : la copie principale (`pilot/ato-gold-0.3`, ATO Gold Pilot 0.3.1 Demo) et la branche Frontier ne sont pas modifiées.

## 0. En bref
- **Le projet a trois simulateurs, quatre moteurs de risque, trois registres d'expériences et trois chargeurs de données.** Ce ne sont pas des copies : chacun répond à une question différente (une barre à la fois pour l'application, des intentions avec coûts pour la recherche intrajournalière, des futures à marge isolée pour Armand). On les garde, et on les relie par des **interfaces communes**.
- **Une nouvelle couche, `ai_trader_optimizer.platform`, fait ce lien sans rien réécrire** :
  - `intake` : d'une ressource à une spécification ;
  - `signals` : des signaux indépendants de la stratégie, publiés par le publieur Telegram et l'adaptateur FX Mate existants ;
  - `history` : l'import d'historiques via `armand.thybor_import`.
- Une nouvelle stratégie n'a plus à reconstruire ni simulateur, ni moteur de risque, ni transmission des signaux : elle écrit **une fonction de règles** et **un protocole**.

## 1. Inventaire des composants
| Composant | Où | Rôle | État | Tests | Réutilisable pour |
|---|---|---|---|---|---|
| **ATO Gold Pilot 0.3.1** (MQL5) | copie principale, `mt5/experts/ATO_Gold_Pilot*.mq5`, `AtoPilotCore.mqh`, `AtoGoldCore.mqh` | robot or, Donchian H1 + EMA H4, protections | TESTÉ TECHNIQUEMENT ; **protégé** (autorisation démo du 16 au 20/11) | `test_mt5_experts.py` (63) ; contrôle préalable 22/22 | modèle de protections : budget de drawdown, sortie du vendredi, fichier d'arrêt, état et journal. **Ne pas modifier** |
| **Moteur principal v0.5** | copie principale, `quant/src/…/{backtest,risk,research,storage,strategies,data,features,analytics}` | backtest barre à barre, Risk Guardian, validation hors échantillon, catalogue intègre | stable | `test_engine`, `test_risk`, `test_research`, `test_metrics_storage_safety`, régressions (≈ 220) | application web, validation hors échantillon, stockage intègre |
| **Application** (API FastAPI + React) | `quant/src/…/api`, `client/`, `server/` | affichage, garde des mutations | stable | `test_api`, `test_app_ui`, specs Vitest, parcours e2e | interface |
| **Audit d'EA et pont MT5 en lecture** | `ea_audit/`, `external_lab/` | lecture des rapports MT5, audit de comportement, simulations externes | stable | `test_ea_audit`, `test_external_lab` (52) | lecture de tout rapport du testeur (réutilisé par Frontier) |
| **Campagne de calibration** | `quant/research_campaign/` | mesure la fiabilité de la méthode de validation sur données synthétiques | scellée | — | référence méthodologique, pas de stratégie |
| **Laboratoire Frontier** | `frontier/operation`, `quant/src/…/frontier/` (data, sim, stats, registry, strategies, lab, daily, portfolio) | criblage pré-enregistré, simulateur d'intentions avec coûts, registre chaîné | TESTÉ TECHNIQUEMENT | `test_frontier` (28) | **simulateur de recherche intrajournalier**, statistiques (t de Newey-West, Sharpe déflaté), registre |
| **Robot générique Frontier** | `frontier/execution.py`, `frontier/risk.py`, `mt5/experts/ATO_Frontier_EA.mq5`, `AtoFrontierRisk.mqh` | chaîne d'ordre, moteur de risque, réconciliation, journal ; portage MQL5 | **TESTÉ TECHNIQUEMENT dans le Strategy Tester** (0.2.0) | `test_frontier_robot` (29), `test_frontier_mq5` (10), 13 scénarios MT5 | **moteur de risque de référence de tout nouveau robot** |
| **Outils MT5 Frontier** | `mt5/frontier_{env,tester,compare,scenarios,package}.py` | testeur isolé, symbole personnalisé, comparaison trade par trade, scénarios | utilisé | contrôles intégrés | tester tout EA du projet hors de l'environnement démo |
| **ATO Armand** | `armand/v5.2`, `quant/src/…/armand/` | futures perpétuels à marge isolée, funding, liquidation, machine à états | TESTÉ TECHNIQUEMENT ; stratégie archivée | `test_armand` (13) | **simulateur de futures crypto**, machine à états d'ordres au repos |
| **Telegram Signals** | `armand/telegram.py` | enveloppe canonique, anti-doublon, péremption, journal chaîné, canal simulé | TESTÉ TECHNIQUEMENT (hors réseau) | `test_armand`, `test_platform` | **toute stratégie**, via `platform.signals` |
| **FXMateAdapter** | `armand/fxmate.py` | rendu FX Mate sans syntaxe inventée, correspondance des symboles Vantage, garde de parité de risque, réconciliation | TESTÉ TECHNIQUEMENT (hors réseau) ; syntaxe à confirmer | idem | **toute stratégie** ; capacités : `docs/signals/README.md` |
| **Import d'historique** | `armand/thybor_import.py` | import sans identifiant, anonymisation, rapprochement | TESTÉ TECHNIQUEMENT | idem | comparer toute reproduction à un historique réel |
| **Bibliothèque de recherche** | `trading-research-library/` | ressources, fiches, concepts, registre des expériences, enseignements | à jour | `test_research_library` (14) | point d'entrée de toute nouvelle ressource |
| **Hermes** | `docs/research/2026-11-08-performance-trading/` (160 fichiers, non suivis par git), fiche `docs/knowledge/KB-002`, RL-0008 | dossier de recherche produit par un agent externe | **source de connaissances, pas un composant de code** | — | méthodes de validation, coûts, données point-in-time ; rien à intégrer au code |
| **Plateforme** (nouveau) | `consolidation/2026-11-25`, `quant/src/…/platform/` | intake, signaux génériques, import | TESTÉ TECHNIQUEMENT | `test_platform` (6) | intégration rapide des prochaines stratégies |

## 2. Doublons et décisions
| Fonction | Implémentations | Pourquoi elles diffèrent | Décision |
|---|---|---|---|
| Simulation | `backtest/engine.py` (application) ; `frontier/sim.py` (intentions, 3 niveaux de coûts) ; `armand/simulator.py` (futures, marge isolée, funding, liquidation, ordres au repos) | granularité, marché et questions différents | **garder les trois.** Règle d'aiguillage, section 4. Pas de fusion sans besoin démontré |
| Moteur de risque | `risk/guardian.py` (application) ; `frontier/risk.py` + `AtoFrontierRisk.mqh` ; garde-fous d'`armand/state_machine.py` ; `AtoGoldCore.mqh` (Pilot) | Pilot protégé ; Armand propre à la marge isolée | **`frontier/risk.py` est la référence pour tout nouveau robot** (testé en Python et dans MT5). Pilot reste figé. Armand garde ses garde-fous de futures |
| Journal chaîné | `frontier/execution.AuditJournal` ; `storage/integrity` ; chaîne du registre Frontier | — | **`AuditJournal` est partagé** (déjà réutilisé par Telegram) |
| Registre d'expériences | `research/registry` (application) ; `frontier/registry` (essais) ; `catalog.json` (EXP) | niveaux différents : essai, étude, expérience | **la bibliothèque est l'index de référence (EXP-NNNN)** ; chaque moteur garde son registre brut |
| Chargement de données | `data/` (application) ; `frontier/data.py` (manifestes, périodes scellées) ; `armand/data.py` (Binance USD-M) | sources et formats différents | garder ; motif commun : **manifeste + SHA-256 + périodes scellées** |
| Lecture de rapports MT5 | `external_lab/mt5_report.py` | — | **un seul lecteur**, déjà partagé |
| Historique externe | `external_lab` (rapports MT5) ; `armand/thybor_import` (exports de bourse) | sources différentes | complémentaires |
| Exécution | `execution/adapters.py` (démo et réel désactivés) ; `frontier.execution.SimBroker` ; robots MQL5 « testeur seulement » | — | verrous cohérents ; **aucun adaptateur d'ordre réel n'existe** |

## 3. Interfaces communes
| Interface | Définition | Utilisée par |
|---|---|---|
| Ressource → spécification | `platform.intake.intake()` → `IntakeReport` : règles, paramètres, ambiguïtés, signaux d'alerte | toute nouvelle ressource |
| Règles → intentions | DataFrame `frontier.sim.INTENT_COLUMNS` (t_decision, side, stop, target, t_expiry) | familles Frontier ; squelette généré par `intake` |
| Règles → décisions sur portefeuille de futures | `ArmandConfig` + `evaluate_symbol_arrays` | Armand, ou toute stratégie de futures à marge isolée |
| Proposition → décision de risque | `frontier.risk` : `Proposal`, `RiskLimits`, `Account`, `Decision` | robot Frontier (Python et MQL5) |
| Trade réalisé | colonnes `symbol, direction, opened_at, closed_at, entry_price, exit_price, initial_qty, fees_paid, funding_pnl, net_pnl, reason` | journaux Armand, import d'historique, comparaison |
| Signal → message | `platform.signals.TradeSignal` / `SignalEvent` → `TelegramSignalEnvelope` → adaptateur (`GenericSignalFormatter`, `FXMateAdapter`) | toute stratégie |
| Journal | `AuditJournal` (chaîné, vérifié à la relecture) | robot, Telegram |
| Expérience | fiche `EXP-NNNN` + entrée de `catalog.json`, statut `proposé → protocole_figé → rejeté / retenu / inconclusif` | toutes |
| Testeur MT5 | `frontier_tester.py` : symbole personnalisé, scénario, rapport, comparaison | tout EA « testeur seulement » |

## 4. Architecture cible et parcours d'intégration d'une stratégie
```
 Ressource (PDF, transcription, règles, configuration, historique, hypothèse)
   │  ato_intake.py ──► bibliothèque (RL-NNNN, empreinte, copie en lecture seule)
   ▼
 Spécification + ambiguïtés + questions            ◄── réponses de l'auteur ou hypothèses datées
   ▼
 Règles déterministes (une fonction)                 ── tests de causalité
   ▼
 Simulateur existant :
   intrajournalier sur barres ─► frontier.sim         (coûts nominal / stressé / sévère)
   futures à marge isolée     ─► armand.simulator     (funding, liquidation, ordres au repos)
   ▼                                                  ═══ DÉVELOPPEMENT TECHNIQUE (ne prouve rien) ═══
 Protocole EXP-NNNN commité AVANT tout passage, avec placebo et périodes scellées
   ▼
 Mesure, verdict, enregistrement dans la bibliothèque ═══ VALIDATION FINANCIÈRE (indépendante) ═══
   ▼ (seulement si retenue)
 Robot : frontier.risk + ATO_Frontier_EA (testeur) ─► frontier_tester / compare / scenarios
 Signaux : platform.signals ─► Telegram (canal simulé) ─► FXMateAdapter (capacités confirmées seulement)
```

**Aiguillage des simulateurs.**
- Entrées et sorties à niveau fixe sur barres, actif seul ou petit portefeuille → **Frontier**.
- Futures à marge isolée, plusieurs actifs simultanés, ordres au repos réévalués → **Armand**.
- Application web et démonstration → **moteur v0.5**.

**Séparation des statuts.**
- **Technique :** NON COMMENCÉ, EN DÉVELOPPEMENT, TESTÉ TECHNIQUEMENT.
- **Financier :** proposé, protocole figé, rejeté / retenu / inconclusif.

Une stratégie peut être techniquement testée et financièrement rejetée : c'est le cas d'Armand.

## 5. Ce qui n'est pas fait, et pourquoi
- **Aucune fusion de branches** : elles attendent l'autorisation du propriétaire. Ordre proposé, si elle est donnée :
  1. `research/trading-library` → `frontier/operation` (déjà contenue) ;
  2. `frontier/operation` → `armand/v5.2` (déjà contenue) ;
  3. `armand/v5.2` → `consolidation/2026-11-25` (déjà contenue).

  La copie principale (`pilot/ato-gold-0.3`) ne recevrait cette lignée qu'après la fin de la session Pilot, par une branche d'intégration dédiée.
- **Pas de schéma de risque unique** : `frontier/risk.py` sert de référence. Extraire un `RiskLimits` commun avec le Risk Guardian demanderait de toucher le moteur de l'application et ses tests.
- **Pas d'abstraction unique des simulateurs** : il n'y a pas de besoin démontré, et le risque de régression est réel.
