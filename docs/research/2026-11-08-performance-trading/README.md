# Dossier de recherche — performance d'un bot de trading

**8 novembre 2026 · Traider Pro · recherche et simulation seulement.** Ce dossier rassemble des sources scientifiques, des documents d'autorités et de plateformes, des retours de communautés et des constats propres au projet. Il ne promet aucun rendement et ne donne aucune autorisation de passer des ordres, même sur un compte démo. Les règles de `../../../AGENTS.md` restent applicables.

## À lire en premier

1. [05 — Mise à jour des résultats et décision](05_MISE_A_JOUR_RESULTATS.md) : la recherche sur l'EA a évolué pendant la rédaction du dossier. Ne pas s'arrêter au premier état local.
2. [01 — État du projet au moment de l'audit](01_ETAT_DU_PROJET.md) : photographie de lecture statique, **antérieure à certains essais MT5** ; à lire avec la mise à jour 05.
3. [03 — Protocole de validation proposé](03_PROTOCOLE_VALIDATION.md) : étapes, expériences réfutables et conditions d'abandon ; **proposition, pas protocole exécuté**.
4. [04 — Backlog et passation](04_BACKLOG_ET_PASSATION.md) : tickets à redécouvrir avant toute implémentation.

## Recherche par domaine

| Domaine | Document | Nature de la preuve |
|---|---|---|
| Méthodes scientifiques, surapprentissage, coûts, sizing, ML | [science/REPORT.md](science/REPORT.md) | Études sur d'autres marchés/horizons ; **pas de preuve d'alpha XAUUSD local**. [Sources et passages](science/EVIDENCE.md), [registre](science/ledger.json). |
| Régulateurs, produits, exécution MT5, licence des données | [regulatory_execution/REPORT.md](regulatory_execution/REPORT.md) | Pages primaires et spécifications ; leur validité juridique dépend de la juridiction/entité et de la date. [Preuves](regulatory_execution/evidence_quotes.json), [registre](regulatory_execution/ledger.json). |
| Reddit, MQL5, QuantConnect, ForexFactory, TradingView | [communities/REPORT.md](communities/REPORT.md) | Incidents rapportés et documentation croisée ; **témoignages non audités**. [Couverture](communities/manifest.json), [registre](communities/ledger.json). |
| Macro et publication point-in-time | [02 — Données macro](02_DONNEES_MACRO_POINT_IN_TIME.md) | Calendriers et API officielles ; aucune prédictibilité de prix démontrée. [Registre](ledger.json). |
| Revue croisée : coûts, délai, tests de causalité, CFD français | [complements/REPORT.md](complements/REPORT.md) | Six pages primaires revérifiées, propositions d'expériences et limites de transfert. [Registre](complements/ledger.json). |

Les numéros `[n]` sont **locaux à chaque rapport** : ne pas fusionner les registres de citations. Les preuves de consultation sont archivées dans les sous-dossiers et `evidence/` ; des pages partielles y sont explicitement signalées. La vérification automatique de citation contrôle les liens et l'existence de citations textuelles, **pas la vérité économique, la représentativité du corpus ou le droit applicable**.

## Verdict opérationnel

**Aucun avantage exploitable n'est démontré pour les stratégies testées dans les rapports locaux consultés.** L'ancien baseline perdait selon les rapports du projet ; l'EA maison v0.1.x perd en 2023 et 2024 ; les trois hypothèses v0.2 sont rejetées par leur protocole, puis S1 échoue aussi au test indépendant 2020–2022. Les configurations sélectionnées des deux robots commerciaux réussissent la validation 2025 puis subissent un stop-out au final 2026. Ces résultats sont **rapportés par les artefacts du projet, pas recalculés lors de cette livraison** : voir [05](05_MISE_A_JOUR_RESULTATS.md), [`mt5/RESEARCH_V02.md`](../../../mt5/RESEARCH_V02.md), [`mt5/OPTIMIZATION_PLAN.md`](../../../mt5/OPTIMIZATION_PLAN.md) et [`quant/docs/MT5_TEST_BASELINE_2026.md`](../../../quant/docs/MT5_TEST_BASELINE_2026.md).

La priorité n'est pas d'augmenter artificiellement le taux de réussite par une grille/martingale ou de multiplier les indicateurs. C'est de **chercher une espérance nette crédible avec une perte extrême acceptable**, sur un produit et un coût d'exécution définis, puis de tenter de réfuter le résultat sur des données non utilisées pour choisir la stratégie. Les tests existants de sécurité et de statistique ne prouvent pas une rentabilité future.

## Périmètre et suites

- **Fait dans ce dossier :** recherche documentaire, audit statique ciblé, classement des preuves, protocole et tickets. Certains essais MT5 cités ont été effectués ailleurs dans le projet ; ils ne sont pas le produit du présent dossier.
- **Non fait ici :** nouveau backtest, audit exhaustif du code, vérification d'un courtier et de ses coûts, collecte de données payantes, certification juridique, démonstration de rentabilité, passage d'ordre.
- **Avant de coder :** recontrôler l'état actuel des fichiers et la liste de périodes déjà vues. Les modifications concurrentes sont documentées en [01](01_ETAT_DU_PROJET.md). Ne changer ni les verrous simulation ni le protocole scellé sans décision distincte de MJ.
- **Décision à prendre avec MJ :** instrument/contrat/courtier hypothétique pour la simulation, budget de risque et de données, puis un seul ticket P0 avec critères d'acceptation. Si aucun avantage ne survit aux coûts et au hors-échantillon, conserver le laboratoire et abandonner cette stratégie.
