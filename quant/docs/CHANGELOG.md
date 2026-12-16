# Changelog

## Non publié — Évaluateur V2 et labo ORB (2026-12-16)
Branche `lab/evaluator-v2-orb`. Aucun ordre, aucun push, Frontier et Pilot non modifiés.
- **Correction 2a refusée** par la règle écrite avant le contre-audit ; protocole d'origine conservé ; variante robuste (EXP-0019) en échec ; 0 ancien essai sur 1 532 ne passerait avec 2a.
- **Évaluateur V2, prospectif :** D1 à D8 inchangés, plus D9 (stop, aucun renfort perdant) et D10 (auditeur de risques extrêmes, EXP-0018 : ≤ 1,3 % de dangereuses acceptées, critère de faux positifs non atteint sur deux familles). État : `quant/frontier/evaluator_v2/README.md`.
- **Labo ORB (EXP-0017) :** 204 essais, aucun candidat ; filtre d'annonces sans effet ; prototype MT5 réservé au testeur, 504 entrées sur 504 identiques. Rapport : `docs/orb/RAPPORT_ORB_2026-12-16.md`.
- **Agents et architecture :** audit, sans installation (`docs/architecture/AGENTS_ET_ARCHITECTURE_2026-12-16.md`).
- **Labo ORB étendu au Forex (EXP-0020) :** deux jeux M1 ajoutés au registre (EUR/USD 2017, USD/JPY 2019, serveur MetaQuotes-Demo, **spread observé**), hypothèses OL-05 et OL-06 pré-enregistrées avant mesure ; 108 essais, aucun candidat ; meilleur t 0,20 et 1,30 pour un seuil de 2,5, tous deux sous le Sharpe maximal attendu par chance. GBP/USD non testé, aucun export disponible ; filtre d'actualités non testable sur ces années. Rapport : `docs/orb/RAPPORT_ORB_FOREX_2026-12-16.md`.
- **Suite de tests portable :** le contrôle d'immuabilité du catalogue externe compare désormais les bits de mode et non `os.access`, que l'utilisateur root contourne. La suite est verte aussi dans un conteneur root (533 réussis, 1 ignoré) ; la publication en `0o444` est inchangée.

## Non publié — Consolidation et capitalisation (2026-11-25)
Branche `consolidation/2026-11-25`, issue d'`armand/v5.2`. Aucune fusion, aucune modification des versions protégées de Pilot et de Frontier, aucun nouveau backtest.
- **Plateforme (`quant/src/ai_trader_optimizer/platform/`) :**
  - `intake` : d'une ressource (PDF, transcription, règles, configuration, historique, hypothèse) à une spécification, des ambiguïtés, des questions, un squelette de code et un brouillon de protocole, sans rien décider ;
  - `signals` : signaux indépendants de la stratégie (`TradeSignal`, `SignalEvent`, `GenericSignalFormatter`), publiés par le publieur Telegram et l'adaptateur FX Mate existants, en canal simulé seulement.
  - Commandes : `scripts/ato_intake.py`, `scripts/ato_signals_dryrun.py`.
- **Import d'historique :** suppression à la lecture des colonnes d'identification (compte, utilisateur, ordre, e-mail, portefeuille, adresse, IP, téléphone, IBAN) ; comparaison des volumes, des frais, des heures de clôture et des résultats.
- **Bibliothèque :** 12 enseignements vérifiables, chacun démontré ou exploratoire (`07_KNOWLEDGE_BASE/ENSEIGNEMENTS_2026-11-25.md`) ; 3 concepts (`C-COST-EDGE-RATIO`, `C-PLACEBO-CONTROL`, `C-INTRABAR-ORDERING`).
- **Documents :**
  - audit de l'architecture et doublons (`docs/architecture/CONSOLIDATION_2026-11-25.md`) ;
  - mode d'emploi d'intégration (`docs/architecture/INTEGRER_UNE_STRATEGIE.md`) ;
  - capacités FX Mate et tests hors réseau (`docs/signals/README.md`), exemples fictifs ;
  - procédure d'historique anonymisé pour Thybor ;
  - bilan du 25 novembre, version technique et version pour Thybor (`docs/bilan/`).

## Non publié — ATO Armand moteur 5.2.1 et diagnostic (2026-11-25)
- **Correction du simulateur (`armand-v5.2.1`) :** la liquidation n'est plus testée avant le stop sur le plus bas de la bougie ; elle ne vient que d'un écart d'ouverture au-delà du prix de liquidation, et un stop franchi à l'ouverture est exécuté à ce prix. Sur la bougie d'exécution d'un ordre limite, seul le stop est vérifié. Les bougies où le stop et un objectif sont touchés ensemble sont comptées, et une borne optimiste peut être mesurée (`intrabar_policy`). Les résultats 5.2.0 sont conservés ; ceux de 5.2.1 sont dans `docs/armand/results/armand-v5.2.1/`. Le verdict ne change pas (version originale −99,96 %, 0 liquidation au lieu de 139).
- **Corrections documentaires :** l'étude Vantage ne présente plus ses hypothèses comme tirées du site officiel (le site refuse les lectures automatiques) ; la matrice FX Mate n'attribue plus à FX Mate une normalisation des suffixes non documentée.
- **Contamination consignée :** les mois 2025-10 → 2026-04 de BTC et d'ETH, qui recouvrent la période de validation réservée de Frontier, sont désormais tenus pour consultés.
- **Réglages d'ablation** (`entry_mode`, `direction_mode`, `intrabar_policy`, `break_even_enabled`, `close_all_at_tp1`, `sizing_capital`) : leurs valeurs par défaut sont les règles d'origine.
- **Moteur `armand-v5.2.2` :** liquidation à l'intérieur de la bougie quand son prix est plus proche de l'entrée que le stop. Il reproduit à l'identique les résultats 5.2.1 d'EXP-0014.
- **EXP-0015, diagnostic (`docs/armand/DIAGNOSTIC_ARMAND_V521.md`, `quant/scripts/run_armand_diagnostic.py`) :** décomposition des pertes, contrôle de double comptage (12 102 trades, aucun écart), 27 passages d'ablation pré-enregistrés à taille fixe, horizons comparés à un placebo, résultats par instrument. **Stratégie archivée.**
- **Comparaison avec l'agent original :** `docs/armand/QUESTIONS_THYBOR.md` et import de l'historique exporté par Thybor (`armand/thybor_import.py`, `quant/scripts/armand_import_thybor.py`), sans identifiant ni réseau ; un fichier qui contient une colonne d'identifiant est refusé.

## Non publié — ATO Armand V5.2 & Intégration FX Mate (2026-11-24)
Environnement indépendant `traider-pro-armand` (branche `armand/v5.2`, issu d'ATO Frontier 0.2.0 `20d6188`). ATO Gold Pilot 0.3.1 Demo et les résultats historiques de Frontier sont intégralement préservés. Aucun ordre réel ou démo ; aucun signal envoyé vers un canal connecté à l'exécution.
- **Bibliothèque (`trading-research-library/`) :** import du PDF `Strategie_Armand_V5.2_Cash_Machine.pdf` (SHA-256 `ed35271d…`, copie locale immuable en lecture seule hors git) sous `RL-0012` (P1, utilité moyenne, statut final `rejeté`), fiche conceptuelle `C-MTF-POI-PULLBACK` et expérience `EXP-0014` (`rejeté`).
- **Moteur déterministe (`quant/src/ai_trader_optimizer/armand/`) :** formalisation complète (`spec.py`, `signals.py` à causalité stricte), machine à états déterministe persistante et journal chaîné `AuditJournal` (`state_machine.py`), ingestion Binance Vision USD-M Futures 5m + funding réel (`data.py`), simulateur portefeuille multi-actifs 10 facteurs (`simulator.py`), module de signaux Telegram privés anti-doublon et dry-run (`telegram.py`), adaptateur `FXMateAdapter` sans syntaxe inventée + `VantageSymbolMapper` + `check_fxmate_risk_parity` + `FXMateReconciler` (`fxmate.py`), analyseur de compatibilité MT5/Vantage et faisabilité 50 € (`vantage.py`).
- **Résultats mesurés `EXP-0014` (`2025-11-01 → 2026-10-31`, 8 perpétuels USD-M, 10 000 $) :** `V5.2-ORIG` −9 995,91 $ (−99,96 %, DD −99,97 %, 4 893 trades, WR 35,83 %, PF 0,856, 139 liquidations) ; variantes pré-enregistrées `R1..R4` toutes négatives (`R4` limite la perte à −10,67 %, 0 liquidation, PF 0,812) ; sensibilités A1/A2/coûts/sous-ensembles toutes négatives.
- **Compatibilité Vantage MT5 / 50 € & FX Mate :** incompatibilité mathématique de 50 € démontrée sur Vantage CFD (aucun EA déployable livré) ; matrice FX Mate basée strictement sur les faits vérifiés sur `fxmate.io` (2026-11-24).
- **Documentation & tests :** `docs/armand/` (spécification, rapport performances/risques, compatibilité Vantage, matrice FX Mate, guide d'installation Thybor) et `quant/tests/test_armand.py`.

## Non publié — Bibliothèque de recherche en trading (2026-11-11)
Aucun changement du moteur ni du robot ATO Gold Pilot 0.3.1 Demo ; aucun backtest, aucun ordre, aucune installation.
- **`trading-research-library/`** : structure en neuf dossiers, `catalog.json` source de vérité, `INDEX.md` généré, `taxonomy.json`, fiches conceptuelles, registre des expériences (EXP-0001 à EXP-0007 référencées sans changement, EXP-0008 proposée).
- **`tools/library.py`** : import d'un texte ou d'un lien (empreinte SHA-256, copie en lecture seule, brouillon de fiche en 14 sections), proposition de catégorie et de priorité sans effet des gains annoncés, détection des doublons exacts et par concept, validation, statuts gardés, recherche, vérification d'intégrité.
- **Sept ressources analysées** : cinq vidéos Instagram (RL-0001 à RL-0005) et deux dépôts GitHub (RL-0006, RL-0007), lus en lecture seule ; trois ressources existantes référencées (RL-0008 à RL-0010). Aucune n'est P1.
- **Tests** : `quant/tests/test_research_library.py`.
- **Décisions du propriétaire, 2026-11-11, appliquées le même jour** :
  - **utilité technique** (élevée / moyenne / faible / nulle, modules concernés, raison écrite), distincte de la priorité P1-P4, pour les dix ressources ; exigée par `validate` ; nouvelle commande `assess`, qui réévalue en conservant l'évaluation précédente ; recherche par `--utility` et `--module` ;
  - **EXP-0008 comparée à EXP-0001 et EXP-0003**, puis formalisée : protocole version 1 rédigé, non figé, non codé, non lancé. RL-0002 passe à `formalisé`. Le rapport d'import initial reçoit une correction datée : EXP-0008 n'est pas « opposée » à EXP-0003 ;
  - transcriptions toujours conservées localement, hors git.

## Non publié — ATO Gold Pilot 0.3.1, préparation de la première session démo (2026-11-09)

Stratégie inchangée, aucun ordre sur un compte. 0.3.0 est figée (`ato-gold-pilot-0.3.0`, `8cc7991`) et **ne doit pas servir sur un compte**.
- **Défaut de sécurité corrigé, présent dans 0.3.0 :** après un démarrage refusé, `OnDeinit` remplaçait le fichier d'état par un état vierge et valide, et le lancement suivant oubliait un arrêt. Vu en relisant le code, puis mesuré dans le testeur. Le contrôle « état illisible » existant supprimait le fichier sans le relire, d'où deux contrôles neufs.
- **Liaison :** `ALERT DISCONNECTED` et `RECONNECTED`, panneau et fichier d'état mis à jour sans cotation, heure réelle `detected=`. La pause quotidienne des cotations ne déclenche pas d'alerte. Aucune décision sur la bougie du démarrage. Clôture refusée faute de connexion : un essai par minute. `CLOSED` porte `deal` et `position`.
- **Correctif démo, toujours non appliqué :** stratégie, limites et fichiers imposés ; une validation expirée n'abandonne plus une position ouverte.
- **`mt5/preflight_demo.py`, `mt5/DEMO_PREFLIGHT.md` :** contrôle préalable et déroulement de la session dans MT5. L'outil ne peut pas autoriser une session.
- **Autorisation écrite du propriétaire, 2026-11-09 :** `mt5/experts/ATO_Gold_Pilot_Demo.mq5` = Pilot 0.3.1 + correctif `c0425dbdb3000f4d`, nouveau compte MetaQuotes-Demo, du 2026-11-16 au 2026-11-20. Rejoué dans le testeur sur 2024 : 187 trades, 0 écart ; binaire `0b034b77…`. Un test lie ce fichier à la source figée et au correctif ; aucun ordre envoyé par l'agent.
- **`mt5/DEMO_ACCOUNT_SETUP.md` :** décisions du propriétaire du 2026-11-09 : 0.3.1 référence technique, nouveau compte démo, ancien compte compromis, session de 5 jours ouvrés au plus, aucune optimisation. Procédure pas à pas sur macOS ; aucun ordre autorisé.
- **`mt5/secret_scan.py`, `docs/project/ASSAINISSEMENT_DEPOT.md` :** recherche des identifiants sans jamais les afficher, et procédure d'assainissement, non exécutée. `run_pilot.py demo-replay` codifie le rejeu de la variante démo.

## Non publié — Clôture de H1 et H3 (2026-11-09)
Décision du propriétaire : H1 et H3 closes, résultat négatif, sans essai ni critère modifié ; H5 non lancée ; 2017-2019 et 2015-2016 non consommées (`../../mt5/V03_CLOSURE.md`).

## Non publié — ATO Gold Pilot 0.3.0, prêt pour une démo non lancée (2026-11-09)

Moteur inchangé. Stratégie inchangée : mêmes trades que v0.1.1 sur 2023 et 2024, à plafond de lots près. Aucun ordre sur un compte.
- **`mt5/experts/ATO_Gold_Pilot.mq5`, `AtoPilotCore.mqh`** : panneau, `status.json`, courbe de capital, journal d'ordres, reprise après redémarrage, minuteur d'arrêt d'urgence, contrôle du contrat, nouveau contrôle au réessai, statut affiché en permanence.
- **`mt5/run_pilot.py`, `mt5/session_report.py`** : 13 protections, redémarrage, comparaison trade par trade, répétition en ticks réels, tableau de suivi HTML.
- **`mt5/PILOT_PROCEDURE.md`, `mt5/demo/ATO_Gold_Pilot_demo.patch`** : procédure et correctif démo **non appliqué**, rejoué dans le testeur sur une copie temporaire supprimée : 187 trades identiques.

## Non publié — Recherche v0.3 (2026-11-09)
- **H1 et H3 répétées sur 2020-2024, sans preuve :** H1 t = −0,12 contre l'or à même exposition, H3 sans gain net de drawdown. **2017-2019 reste fermée** : voir `../../mt5/V03_PROTOCOL.md`.

## Non publié — Préparation de la recherche v0.3 (2026-11-08)

Aucun test de stratégie. Moteur inchangé.
- **`mt5/V02_ARCHIVE.md`, `results/gold/v0.2/`** : v0.2 archivée, conclusion « aucune amélioration démontrée ».
- **`mt5/regimes_v03.py`** : régimes de marché sur 2020-2024 seulement, paniers commerciaux par régime.
- **`docs/knowledge/KB-002`** : dossier de recherche vérifié contre le projet.
- **`mt5/V03_ROADMAP.md`** : six hypothèses et plan MQL5, soumis au propriétaire.

## Non publié — ATO Gold EA v0.2, recherche d'un avantage (2026-11-08)

Moteur inchangé. Branche locale `experiment/ato-gold-v02`, qui contient v0.1.1 inchangée et l'expert séparé `ATO_Gold_EA_v02`.
- **`mt5/V02_PROTOCOL.md`** : trois hypothèses et neuf critères, commités avant toute mesure.
- **Six essais sur 2023 et 2024** : **aucune stratégie ne remplit les critères, aucune amélioration démontrée, les trois sont abandonnées.** 2025 et 2026 non consultées pour elles.
  Détail : `../../mt5/RESEARCH_V02.md`.
- **Test indépendant de S1 sur 2020-2022** (`mt5/V02_INDEPENDENT_PROTOCOL.md`, écrit avant la mesure) : échec, t = −0,36 sur 733 trades. S1 définitivement abandonnée.
- **Sonde `InpDDValue` exécutée**, 72 essais exploratoires, à part de la campagne : `../../mt5/EXPLORATORY_DDVALUE.md`.
- **`mt5/analyse_commercial.py`, `mt5/entry_context.py`** : comportements observables des robots commerciaux, et résultat de leur première entrée sans ajout.
- **v0.1.1 vérifiée** : base identique à v0.1.0 sur 2023 et 2024, 13 scénarios de protection, 36 tests du cœur.
- **Grille des robots commerciaux terminée** : 204 essais valides. `mt5/select_grid.py` applique le plan, `mt5/run_validation.py` n'autorise qu'un passage par étape.
- **Campagne terminée : aucun réglage testé ne convient.** V3.70 et X V4.1 réussissent 2025 puis échouent au final sur 2026 (stop-out, DD 95,75 et 95,08 %). Gold EA n'a aucun réglage éligible. Détail : `../../mt5/OPTIMIZATION_PLAN.md`.

## Non publié — ATO Gold EA v0.1 (2026-11-08)

Moteur et code de recherche inchangés. Détail : `../../mt5/ATO_GOLD_EA.md`.
- **`mt5/experts/ATO_Gold_EA.mq5`** : robot MQL5 autonome, réservé au testeur. Compilé à 0 erreur et **exécuté** sur 2024 :
  187 transactions complètes, 31/31 contrôles, **−379,82 $ en simulation** (facteur de profit 0,916, drawdown 7,52 %).
  Techniquement fonctionnel, non rentable sur cette période. Détail : `../../mt5/ITERATIONS.md`.
- **`mt5/grid_pause.py`** : pause et reprise de la grille entre deux essais, avec point de reprise. Utilisée une fois
  (118 s), sans perte ni changement d'ordre.
- **`mt5/EXPLORATORY_DDVALUE.md`** : test exploratoire écrit d'avance, séparé de la campagne, pas encore lancé.
- **`AtoGoldCore.mqh`, `ATO_GoldCore_Tests.mq5`** : règles de décision pures et leurs tests dans le testeur.
- **`mt5/run_gold.py`** : 14 scénarios, dont 13 protections qui doivent être vues en action ; contrôle de chaque run ;
  verdict qui ne présente jamais un robot sans trade ou perdant comme un succès. Refuse de démarrer pendant la grille.
- **`mt5/behaviour.py`** : comportement observé d'un robot d'après son rapport, sans hypothèse sur son algorithme.
- **`mt5/DEMO_PROCEDURE.md`, `mt5/demo/`** : lancement démo préparé, **non autorisé** ; correctif non appliqué.
- **Correction** : `run_tester.py compile` efface l'ancien journal, qui pouvait faire passer un échec pour un succès.
- **Tests** : `test_mt5_experts.py` couvre le nouveau robot et les contrôles de run.

## Non publié — Test dans MetaTrader 5 (2026-11-08)

Moteur et code de recherche inchangés. Détail : `MT5_TEST_BASELINE_2026.md`.
- **`mt5/`** : robots MQL5 réservés au testeur (`ATO_ExportBars`, `ATO_Baseline`), pilotage du Strategy Tester en ligne
  de commande (`run_tester.py`), comparaison avec le moteur Python (`compare_engines.py`).
- **Premier contrôle indépendant du moteur sur données réelles** (XAUUSD M1, 286 442 bougies) : 30 110 signaux sur
  30 110 identiques en OHLC ; −731,54 $ pour Python contre −737,77 $ pour MT5.
- **Résultat de la stratégie de référence : perdante** (−737,77 $ en OHLC, −728,70 $ en ticks réels, environ 36 % de
  gagnants pour un seuil de 40 %). Validation hors échantillon : `NO_EDGE`.
- **Tests** : `test_mt5_experts.py` (4) verrouille les garde-fous.

## 0.5.0 — 2026-11-05 (External Bot Analysis & Optimization Lab)

Moteur inchangé ; `research_code_hash` inchangé (`5e6a8f926021b343`). Détail : `EXTERNAL_LAB.md`, `REFERENCE_V370.md`,
`SECURITY_V05.md`, `VALIDATION_V05.md` ; contre-audit : `../../docs/handoffs/CODEX_HANDOFF_V05.md`.
- **Importateur MT5** (`external_lab/`) :
  - formats : HTML (UTF-16), XLSX (bibliothèque standard, DOCTYPE refusé), CSV, ZIP borné ;
  - extraction : réglages, 41 paramètres, résumé MT5 (brut et lu), Orders, Deals ;
  - doublons et lignes illisibles listés, jamais devinés.
- **Reconstruction** :
  - ordres, deals, positions et trades distincts ;
  - appariement vérifié contre le profit MT5 (314/314 sur V3.70) ;
  - taille de contrat déduite des profits MT5.
- **Rapprochement** avec le résumé MT5 : 23 indicateurs, tolérance égale à l'arrondi du chiffre MT5.
- **Catalogue immuable** `external/` :
  - sources et simulations en création seule et lecture seule ;
  - `ato-external-sim/1` vérifié à chaque lecture ;
  - journal chaîné ;
  - idempotence ; 409 sur contenu contradictoire ;
  - groupes « même test » et « contradictoire » ;
  - isolé des runs du moteur.
- **Risk Collapse Analysis** :
  - épisode de drawdown maximal, pertes et lots ;
  - constats séparés des hypothèses ;
  - divergence entre période demandée et période observée.
- **Hypothèses de réduction du risque**, qualifiées `exact` / `approximation` / `non_simulable`.
- **Pont MT5 local en lecture seule**, sur autorisation du propriétaire : rapports du dossier du terminal listés et
  importés. Ni ordre, ni identifiant, ni `.ex5`.
- **Page React « Bot Analysis »** (`/bot-analysis`).
- **Sécurité** : `UPLOAD_PATHS` couvre les routes de téléversement (défaut corrigé : le vrai rapport de 637 Ko était
  refusé).
- **Tests** : `test_external_lab.py` (30, dont le cas réel V3.70 en fixture vérifiée par SHA-256) ; `SimulationView.spec`
  (4) ; `pages-tour` 52 ; `api-down` 4.

### Audit d'EA (même version, issu de `docs/knowledge/KB-001`)

Ajout hors couche `research/` : `research_code_hash` est inchangé (`5e6a8f926021b343`), donc la campagne v0.4.1 reste
valable ; le moteur est inchangé.
- **`ea_audit/`** : lecture d'un rapport MT5, HTML (UTF-16/UTF-8) ou CSV, en-têtes FR/EN.
  - Détection : positions empilées, renforcement contre la perte, lots croissants, martingale après perte, profil
    asymétrique.
  - Verdict `MARTINGALE` / `GRID` / `RISK_SIGNS` / `NO_SIGNATURE` / `INSUFFICIENT`.
  - Test de résistance : mouvement de prix qui viderait le compte à l'exposition maximale.
- **API** : `POST /api/v1/ea-reports/analyze` (sans stockage ; en-tête local obligatoire ; `.ex5` refusé, 415).
- **React** : page « Audit d'EA » (`/ea-audit`).
- **Tests** :
  - `test_ea_audit.py` (16) ;
  - `EaAuditView.spec.tsx` (3) ;
  - parcours `pages-tour` : 43 vérifications, dont l'envoi réel d'un rapport.
- **Base de connaissances** : `docs/knowledge/` (fiche KB-001 : vérification de la synthèse de recherche du
  propriétaire contre le code).

## 0.4.1 — 2026-11-05 (corrections des audits Codex V0.4.0 et contre-audit V0.3.1)

Moteur de backtest inchangé (`ENGINE_VERSION` = `backtest-engine/0.3.1`). Chaque défaut a d'abord été reproduit par un
test qui échouait sur une copie figée de la v0.4.0 (`research_campaign/results/repro_tests/`). Détail, campagne et
verdicts : `VALIDATION_V041.md`.

- **Décisions numériques** (B04-3) : valeur non finie, probabilité hors [0, 1], modèle non convergé ou exception →
  verdict `INVALID` ou avis « NE PAS TRADER ». « PRENDRE » est supprimé.
- **Études scellées** (I04-1) :
  - format `ato-study/2` : JSON canonique et SHA-256 ;
  - vérification stricte à chaque lecture (octets, identité, re-dérivation du verdict) ;
  - publication atomique sans écrasement, fichier en lecture seule ;
  - étude altérée → 409, liste marquée « refusée ».
- **Registre d'essais** : append-only, chaîné par empreintes, verrouillé. Les études supprimées comptent toujours.
- **Avis prospectif** (I04-4) :
  - réservé aux signaux *nouveaux* ;
  - modèle entraîné sur les seuls résultats disponibles à l'instant de décision ;
  - score « non calibré » ; refus hors domaine.
- **Temps** : `labels.available_time` = clôture de la bougie de sortie (contre-audit N9, côté recherche).
- **Configurations non modélisées refusées** (I04-3) : unité de temps, plage horaire, durée maximale, clôture de
  session, contrat.
- **Inférence** (B04-2, protocole H1) :
  - les signaux dont les résultats se chevauchent forment une unité ;
  - bootstrap circulaire par blocs sur les unités, longueur Politis–White ;
  - minimum de 100 unités hors échantillon ;
  - décision unilatérale au niveau α.
- **Essais multiples** (B04-1, protocole H2) : dépense sommable α_m = 0,05·6/(π²m²) ; famille = type de données +
  instrument + unité de temps.
- **Campagne pré-enregistrée** (I04-7) :
  - 13 850 réplications avant et 13 850 après, mêmes graines, plus des expériences complémentaires déclarées
    (écart 4) ;
  - contre-exemple de Codex (C1) : 17,6 % → 0,0 % de faux « avantages » (toutes les études y deviennent
    « insuffisantes ») ;
  - puissance à +0,20 R : 93,3 % → 95,7 % ;
  - aucun dépassement significatif de 5 % sur les 13 nuls pré-enregistrés valides ;
  - **échec** sur le nul complémentaire à résultats corrélés par des régimes d'un jour (N11b) : 8,0 % contre 3,8 % en
    v0.4.0 ;
  - **limites mesurées** : intervalle bootstrap trop étroit d'environ 10 à 20 % (taux observés ≈ 5 % pour un niveau
    nominal de 3 %) ; puissance nulle sur des signaux en rafales avec 120 jours d'historique.
- **API** :
  - robustesse sous `heavy_job`, 429 (I04-8) ;
  - collection des runs vérifiée (N1) ;
  - économie des trades recalculée (N2) ;
  - embargo négatif refusé (N3) ;
  - lignes séparées par CR comptées (N4) ;
  - attestation de politique par requête (N5) ;
  - empreinte de validation (N6) ;
  - preuve brute contrôlée (N7) ;
  - provenance persistée renvoyée (N8).
- **Express** : garde Host/Origin/`X-ATO-Request` sur toutes les mutations (N10).
- **Interface** :
  - résultats marqués « expérimental » ; « avantage démontré » devient « indice d'avantage (expérimental) » ;
  - scores non calibrés ; unités indépendantes affichées ;
  - runs refusés signalés ; Monte Carlo requalifié en mesure conditionnelle (I04-6).
- **Retiré** : les affirmations « 1 faux positif sur 60 », « 19/30 », « 30/30 » (voir `REPRODUCTION_V04.md`).
- **Tests** : 264 tests Python (dont 32 nouveaux) ; nouveaux tests JS `localGuard.spec.ts` (5) et
  `StudyView.spec.tsx` (4).

## 0.4.0 — 2026-11-04 (Validation hors échantillon)

Couche `research/` (aucun changement du moteur de backtest : `ENGINE_VERSION` reste `backtest-engine/0.3.1`,
les runs existants restent reproductibles).
- **Étiquetage de chaque signal** (`research/labels.py`, triple barrière) avec les conventions d'exécution du moteur ;
  test : pour chaque trade du moteur, R étiqueté = `r_multiple` (écart max 2e-16, mêmes motifs de sortie).
- **Variables explicatives causales** (`research/features.py`, `price-action-v1`, 12 variables sans unité) ; test :
  réécrire le futur ne change pas une ligne passée.
- **Évaluation walk-forward purgée** (`research/study.py`) : entraînement ancré, purge des étiquettes chevauchant la
  fenêtre de test, seuil du filtre choisi sur validation interne, régression logistique L2 (numpy, sans nouvelle
  dépendance), AUC, Brier, calibration, bootstrap par blocs, correction de Bonferroni par nombre d'études sur un même jeu.
- **Verdict conservateur** : `EDGE` seulement si la borne basse de l'espérance filtrée hors échantillon est > 0 avec
  ≥ 100 signaux ; avis sur le dernier signal forcé à « NE PAS TRADER » sans avantage démontré. Mesuré : 1 faux positif
  sur 60 jeux de bruit ; avantage faible détecté 19/30, moyen 30/30.
- **Robustesse d'un run** (`research/robustness.py`) : intervalles bootstrap de l'espérance et du win rate, Monte Carlo
  de l'ordre des trades (distribution du drawdown, probabilité d'atteindre la limite du Risk Guardian).
- API : `POST/GET /api/v1/research/edge-studies`, `GET /api/v1/research/edge-studies/{id}`,
  `GET /api/v1/backtests/{run_id}/robustness` (allowlist de routes mise à jour ; garde des mutations inchangée).
- React : page **Validation** (`/research`), onglet **Robustesse** dans Backtests ; refonte de toutes les pages
  (aucun chiffre inventé, plus de formulaire d'identifiant MT5) ; parcours `e2e/pages-tour.mjs` (38 vérifications).
- Tests : `tests/test_research.py` (16) ; 232 tests Python au total.

## 0.3.1 — 2026-11-04 (Financial Integrity Hardening — suite à l'audit Codex V0.3)

Chaque défaut a été reproduit (sonde Codex ou test) avant correction ; régressions dans `tests/test_codex_v03_regressions.py`,
sondes adaptées dans `scripts/codex_probes_v031.py`, preuves d'origine dans `../../docs/audits/codex-v03-2026-11-04/`.

### Bloquants
- **B1** `.gitignore` : `data/` non ancré ignorait le package `ai_trader_optimizer/data/` → règles ancrées (`/data/`,
  `/quant/data/`) ; journaux de preuves d'audit ré-inclus. Vérifié par `git check-ignore` et par un export propre installé et testé.
- **B2** Intégrité des runs : format `ato-run/1` (sérialisation canonique, `result_hash` SHA-256 sur trades + décisions +
  equity + métriques, `integrity.json`, `run_digest` indexé), vérification des octets réellement lus, recalcul des métriques,
  refus de toute réécriture d'un run publié, reproduction séparant `deterministic` et `artifacts_intact`.
- **B3** Frontière IS/OOS : `trade_end` borne les **clôtures**, `trade_start` les **ouvertures** ; plus aucun double comptage.

### Importants
- **I1** Types numériques stricts (NaN, infini, chaînes, booléens refusés ; bornes opérationnelles) ; garde-fous sur les
  intermédiaires (taille, risque, P&L, capital).
- **I2** Politique de risque `research` (explicite) / `supervised` (imposée côté serveur).
- **I3** Limite de corps avant parsing multipart, lignes bornées, concurrence (429), quota (507), parsing hors boucle async.
- **I4** Garde Host / Origin / Sec-Fetch-Site / en-tête `X-ATO-Request` sur les mutations.
- **I5** Symbole normalisé avant identité, stockage, comparaison (contrat inclus).
- **I6** Fractions de seconde refusées ; empreinte exacte (`repr`) ; stockage = octets empreintés.
- **I7** Identité du contenu séparée de la provenance ; déclaration contradictoire refusée (409) ; historique des déclarations.
- **I8** Franchissements à l'ouverture traités avant les touches intrabougie (`TP_GAP`, `SL_GAP`).
- **I9** Publication atomique (staging, verrou, renommage), idempotence sans réécriture, reprise après interruption.
- **I10** Relais `/api/v1` en production (`pnpm start`) testé avec la vraie API.

### Mineurs
- **M1** État React réinitialisé à chaque run ; **M2** devise par résumé de run ; **M3** fuseaux invalides et périodes
  inversées/vides → 422 ; **M4** MAE/MFE = bornes inférieures prouvées (`excursion_basis = lower_bound_ohlc`).

### Environnement
- `requirements.lock` (versions exactes, Python 3.12.14) ; `.env.example`.

## 0.3.0 — 2026-11-03 (intégration API + React)

### Ajouté
- **API HTTP v1** `ai_trader_optimizer.api` (FastAPI 0.162, uvicorn) : santé, datasets (liste, détail, démo synthétique,
  import CSV/MT5 limité en taille), stratégies, configuration par défaut, backtests (exécution, liste, détail, trades,
  décisions, courbe de capital, reproduction, exports en liste blanche). Aucune route d'ordre. `pnpm quant:api`.
- **Page React « Backtests » branchée sur le moteur** (`client/pages/Backtest.tsx` + `client/components/backtest/*`,
  `client/lib/quantApi.ts`, `shared/quant-api.ts`) : sélection / import / démo, stratégie et paramètres bornés, capital,
  coûts, période, lancement, indicateurs, courbe, journal, refus, traçabilité, exports, reproduction.
- Proxy Vite `/api/v1` → `127.0.0.1:8765` ; Express contourné pour ces routes.
- Tests : 27 tests API (pytest), 5 tests d'intégration client TS ↔ Vite ↔ FastAPI ↔ moteur (vitest), parcours
  navigateur réel Chrome (`e2e/backtest-flow.mjs`, 16 + 3 vérifications).

### Corrigé
- Catalogue : identifiants validés (16 hex) avant toute construction de chemin (défense contre la traversée).
- Frontend (préexistant) : 8 vraies erreurs TypeScript et 66 symboles inutilisés → `pnpm typecheck` = 0 erreur en
  mode strict. Dont : notifications jamais affichées (état `useToast` non partagé) ; import de réglages qui annonçait
  un succès sans rien appliquer ; `MarketOverview` affichait `price`/`trend` inexistants ; mot de passe MT5 conservé
  inutilement en mémoire (`connectionConfig`).
- Port par défaut de l'API : 8765 (le 8000 était occupé ici par Docker sur toutes les interfaces).

## 0.2.1 — 2026-11-03 (consolidation)

### Corrigé (défauts reproduits par sonde sur 0.2.0 — voir `../../docs/handoffs/CODEX_REVIEW_HANDOFF.md`)
- Stop plus proche que spread + glissement : perte réelle 2,2× le risque prévu → refus `STOP_INSIDE_SPREAD`.
- Contrat incohérent avec le symbole des données (EURUSD dimensionné avec le contrat or : 50 lots) →
  `CONTRACT_SYMBOL_MISMATCH` ; devise de cotation contrôlée contre le symbole d'une paire.
- `run_backtest(strategy=…)` contournait les contrôles de la spec (brouillon, martingale, tiers) → refusé.
- `save_run` écrasait un run de même identifiant aux résultats différents → refus (`ReproducibilityError`) ;
  `run_id` et manifeste incluent l'empreinte du code (`code_hash`) ; « Reproduire » signale un changement de code.
- Libellé du rejeu : affiche le côté de prix réel des données (BID ou MID).

### Ajouté
- 19 tests de non-régression (`test_regressions_v021.py` + 1 dans `test_risk.py`), dont identités comptables
  (signe SELL, BID/ASK, mid) sur 8 runs. Total : 115 tests.

## 0.2.0 — 2026-11-03

### Corrigé (voir `AUDIT_INITIAL.md`)
- D1 : la limite de perte journalière pouvait être dépassée (risque du trade envisagé ignoré). Idem drawdown.
- D2 : règles cachées (arrêt après premier gain, 2 pertes/jour) rendues explicites et configurables.
- D3 : chaque signal BUY/SELL est journalisé avec sa décision, ses raisons de refus et les valeurs d'indicateurs connues.
- D4 : ATR Wilder disponible ; la méthode utilisée est nommée.
- D5 : equity mark-to-market et drawdown MTM ajoutés.
- D6 : runs liés à une version de données, de stratégie et de configuration (manifeste, empreintes).
- D7 : métriques complétées ; métriques non calculables marquées « indisponible » avec la raison.
- D8 : nouvelle config `BacktestConfig` (l'ancien `TestConfig` reste dans `core.py` figé).
- D9 : contrat marqué « hypothèse » ; refus si devise de cotation ≠ devise du compte.
- D10 : moteur ~4× plus rapide (1 an de M1 en ~4 s).
- D11 : sessions et jour de trading dans un fuseau configurable.
- Conversion des prix exacte au dernier bit (empreintes stables).
- Streamlit limité à `localhost`.

### Ajouté
- Modules `data`, `features`, `strategies`, `risk`, `backtest`, `analytics`, `storage`, `services`, `ai`, `execution`, `ui`.
- Import d'exports MetaTrader 5 ; fuseau déclaré ; rapport de qualité ; classification des trous.
- Rééchantillonnage M1→M15 et alignement causal (préparation MACD M15/M1).
- Spécifications YAML : baseline 1.0.0, brouillon MACD du trader pilote, dossier tiers.
- Sorties : TP, SL, SL_GAP, TIME_EXIT, SESSION_END, END_OF_DATA.
- UI : Dashboard, Market Data, Strategy Lab (paramètres bornés, comparaison de variantes IS/OOS), Backtesting
  (exports CSV/JSON, reproduction), Trade Journal (rejeu graphique), Risk Management, Settings.
- 89 nouveaux tests (96 au total) ; ruff.
- Documentation : architecture, décisions, limites, feuille de route, rapport de tests, prompt de revue Codex, `AGENTS.md`.

## 0.1.0
Prototype initial : Streamlit, import CSV M1, EMA/ATR, stratégie illustrative, simulateur, 7 tests.
