# Index de la bibliothèque de recherche

**Généré par `tools/library.py render` depuis `catalog.json` : ne pas éditer à la main.** Une priorité n'est jamais une preuve de performance. Les performances citées dans les fiches sont annoncées par leurs auteurs, non vérifiées sauf mention contraire.

**Deux évaluations distinctes.** La priorité (P1-P4) dit si l'idée vaut un test. L'utilité technique dit ce que le code d'AI Trader Optimizer peut en reprendre, que la stratégie marche ou non.

| Id | Titre | Source | Auteur | Partagé par | Ajout | Catégorie | Secondaires | Marchés | Stratégie ou technologie | Priorité | Utilité technique | Statut | Fiche |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| RL-0001 | Reel : Liquidity Sweep, change of character, break of structure, fair value gap | https://www.instagram.com/reel/DfN5sGSobZT/ | compte Instagram non identifié dans la transcription | propriétaire du projet (reel Instagram) | 2026-11-11 | strategies | — | inconnu | SMC : sweep, CHoCH, BOS, retour dans le FVG | P2 | moyenne | analysé | [fiche](01_STRATEGIES/RL-0001.md) |
| RL-0002 | Reel : balayage asiatique du haut ou du bas de New York, puis retournement (or) | https://www.instagram.com/reel/DaN2apuMzTA/ | compte Instagram non identifié dans la transcription | propriétaire du projet (reel Instagram) | 2026-11-11 | strategies | ai_tools, risk_management | metaux, forex | balayage de l'extrême de fin de New York pendant l'Asie, retournement | P2 | moyenne | formalisé | [fiche](01_STRATEGIES/RL-0002.md) |
| RL-0003 | Reel : « Night Shift », scanner nocturne de jetons crypto | https://www.instagram.com/reel/DfVRPcox9Up/ | compte Instagram non identifié dans la transcription | propriétaire du projet (reel Instagram) | 2026-11-11 | bots_platforms | risk_management, bots_platforms | crypto | scanner nocturne de jetons Solana | P4 | nulle | analysé | [fiche](05_BOTS_AND_PLATFORMS/RL-0003.md) |
| RL-0004 | Reel : connecteur Claude – plateforme crypto par MCP | https://www.instagram.com/reel/DfNJwxWIWW8/ | compte Instagram non identifié dans la transcription | propriétaire du projet (reel Instagram) | 2026-11-11 | ai_tools | bots_platforms | crypto | connecteur MCP entre Claude et une plateforme crypto | P4 | nulle | analysé | [fiche](03_AI_TOOLS/RL-0004.md) |
| RL-0005 | Reel : « skill trader », onze skills Claude pour le day trading | https://www.instagram.com/reel/DfhxNJcsrEx/ | compte Instagram non identifié dans la transcription | propriétaire du projet (reel Instagram) | 2026-11-11 | ai_tools | risk_management | inconnu | promotion du dépôt day-trader-skill | P4 | nulle | analysé | [fiche](03_AI_TOOLS/RL-0005.md) |
| RL-0006 | Dépôt GitHub Jakeschincariol/day-trader-skill (11 skills Claude de day trading) | https://github.com/Jakeschincariol/day-trader-skill | Jakeschincariol | propriétaire du projet | 2026-11-11 | ai_tools | bots_platforms | actions | chaîne de skills : ORB, rejeu des issues, porte de risque, validation humaine | P3 | moyenne | analysé | [fiche](03_AI_TOOLS/RL-0006.md) |
| RL-0007 | Dépôt GitHub Conway-Research/automaton (agent IA autonome doté d'un portefeuille) | https://github.com/Conway-Research/automaton | Conway-Research | propriétaire du projet | 2026-11-11 | ai_tools | bots_platforms | inconnu | agent autonome avec portefeuille, auto-modification, réplication | P4 | faible | analysé | [fiche](03_AI_TOOLS/RL-0007.md) |
| RL-0008 | Dossier de recherche « performance trading » (attribué à Hermes), 160 fichiers | local : docs/research/2026-11-08-performance-trading/ (non suivi par git) | Hermes (attribution du propriétaire, confirmée indirectement) | propriétaire du projet | 2026-11-08 | market_research | risk_management | metaux, forex | méthodes de validation, coûts, données point-in-time, momentum, annonces | P3 | élevée | analysé | [fiche](../docs/knowledge/KB-002_recherche_performance_2026-11-08.md) |
| RL-0009 | Synthèse « Du backtest fragile à la plateforme de recherche financière » | local : docs/knowledge/sources/2026-11-05_du-backtest-fragile-a-la-plateforme-de-recherche.md | propriétaire du projet | propriétaire du projet | 2026-11-05 | risk_management | market_research | metaux, forex | détection grille et martingale, robustesse, DSR, stress de coûts | P3 | élevée | analysé | [fiche](../docs/knowledge/KB-001_recherche_backtest_fragile.md) |
| RL-0010 | Robots commerciaux du trader pilote : Gold Grid V3.70, Gold Grid X V4.1, Gold EA | local : binaires .ex5 tiers, testeur uniquement (accord du 2026-11-08) | éditeurs tiers, non identifiés | propriétaire du projet | 2026-11-08 | bots_platforms | risk_management | metaux | grille, empilement de positions, lots croissants | P4 | faible | rejeté | [fiche](../mt5/RESEARCH_V02.md) |
| RL-0011 | Dépôt GitHub tradesdontlie/tradingview-mcp (pont MCP vers TradingView Desktop par le port de débogage) | https://github.com/tradesdontlie/tradingview-mcp | tradesdontlie | le propriétaire du projet | 2026-11-11 | ai_tools | bots_platforms | multi | pont MCP et CLI vers TradingView Desktop par CDP : Pine, Strategy Tester, Replay, lecture du graphique | P4 | faible | analysé | [fiche](03_AI_TOOLS/RL-0011.md) |

## Par priorité
- **P1** (valeur expérimentale élevée et mise en œuvre réaliste) : aucune
- **P2** (prometteur, mais demande des données ou une adaptation) : RL-0001, RL-0002
- **P3** (idée à surveiller) : RL-0006, RL-0008, RL-0009
- **P4** (rejetée, non vérifiable ou redondante) : RL-0003, RL-0004, RL-0005, RL-0007, RL-0010, RL-0011

## Par utilité technique
- **élevée** (apporte au projet une méthode, une donnée ou un garde-fou qui lui manque, réutilisable presque tel quel) : RL-0008 (validation_recherche, robots_mt5); RL-0009 (audit_ea, validation_recherche)
- **moyenne** (utile après réécriture ou adaptation dans notre code) : RL-0001 (moteur_backtest); RL-0002 (moteur_backtest, robots_mt5); RL-0006 (risk_guardian, validation_recherche)
- **faible** (référence ou comparateur seulement, rien à intégrer) : RL-0007 (aucun module); RL-0010 (audit_ea); RL-0011 (aucun module)
- **nulle** (rien à intégrer, ou contraire aux règles du projet) : RL-0003 (aucun module); RL-0004 (aucun module); RL-0005 (aucun module)

## Par statut
- **analysé** : RL-0001, RL-0003, RL-0004, RL-0005, RL-0006, RL-0007, RL-0008, RL-0009, RL-0011
- **formalisé** : RL-0002
- **rejeté** : RL-0010

## Concepts communs
- [C-LIQUIDITY-SWEEP](07_KNOWLEDGE_BASE/concepts/C-LIQUIDITY-SWEEP.md) — Balayage de liquidité puis retournement : RL-0001, RL-0002
- [C-LLM-TRADING-AGENT](07_KNOWLEDGE_BASE/concepts/C-LLM-TRADING-AGENT.md) — Agent IA relié à un compte ou à une plateforme de trading : RL-0004, RL-0005, RL-0006, RL-0007, RL-0011
- [C-MARKET-STRUCTURE-SMC](07_KNOWLEDGE_BASE/concepts/C-MARKET-STRUCTURE-SMC.md) — Structure de marché « smart money » : BOS, CHoCH, FVG : RL-0001
- [C-MEMECOIN-SCANNER](07_KNOWLEDGE_BASE/concepts/C-MEMECOIN-SCANNER.md) — Scanner de jetons nouvellement lancés : RL-0003
- [C-OPENING-RANGE-BREAKOUT](07_KNOWLEDGE_BASE/concepts/C-OPENING-RANGE-BREAKOUT.md) — Cassure d'un range d'ouverture ou de séance : RL-0006
- [C-OUTCOME-REPLAY](07_KNOWLEDGE_BASE/concepts/C-OUTCOME-REPLAY.md) — Rejeu des issues possibles d'un trade (Monte-Carlo, historique de la règle) : RL-0005, RL-0006
- [C-RISK-GATES](07_KNOWLEDGE_BASE/concepts/C-RISK-GATES.md) — Garde-fous de risque avant et pendant l'exécution : RL-0003, RL-0006, RL-0010
- [C-SESSION-EFFECTS](07_KNOWLEDGE_BASE/concepts/C-SESSION-EFFECTS.md) — Comportements liés aux séances (Asie, Londres, New York) : RL-0002

## Expériences
- [EXP-0001](06_EXPERIMENTS/EXP-0001_v02_S1_seance_asiatique.md) — v0.2 S1 : dérive de la séance asiatique, achat seulement : **rejeté** — rejetée : +163,53 $ (2023) et +655,68 $ (2024), t = 1,25 ; test indépendant 2020-2022 : t = −0,36, −593,36 $ en 2022 ; +527,63 $ pour +886,91 $ de hausse de l'or à même exposition
- [EXP-0002](06_EXPERIMENTS/EXP-0002_v02_S2_repli_tendance.md) — v0.2 S2 : repli RSI(2) dans la tendance H4 : **rejeté** — rejetée : +600,53 $ (2023) puis −913,43 $ (2024), PF 1,205 puis 0,710
- [EXP-0003](06_EXPERIMENTS/EXP-0003_v02_S3_cassure_range_asiatique.md) — v0.2 S3 : cassure du range asiatique (02:00-09:00) entre 10:00 et 15:00 : **rejeté** — rejetée : −59,14 $ (2023) puis +187,73 $ (2024), t = 0,18
- [EXP-0004](06_EXPERIMENTS/EXP-0004_v03_H1_momentum.md) — v0.3 H1 : momentum lent sur 63 jours : **rejeté** — rejetée sur la répétition : t = −0,12 contre l'or à même exposition, 79,3ᵉ centile du placebo, 46 changements en 5 ans
- [EXP-0005](06_EXPERIMENTS/EXP-0005_v03_H3_volatilite.md) — v0.3 H3 : exposition à l'or gérée par la volatilité : **rejeté** — rejetée : drawdown moyen 4,23 % contre 4,40 % à lot fixe (15 % de baisse exigés) ; net stressé +882,88 $ contre +732,86 $
- [EXP-0006](06_EXPERIMENTS/EXP-0006_robots_commerciaux.md) — Robots commerciaux du trader pilote (grille, empilement) : sélection, validation 2025, final 2026 : **rejeté** — rejetés : validation 2025 réussie (V3.70 +53 516,87 $, DD 24,05 %), puis final 2026 en échec : V3.70 −6 990,16 $, DD 95,75 % ; X V4.1 −6 140,96 $, DD 95,08 %, stop-out
- [EXP-0007](06_EXPERIMENTS/EXP-0007_ato_gold_donchian.md) — ATO Gold EA v0.1.1 / Pilot 0.3.1 : cassure Donchian H1, tendance EMA H4, stops ATR : **rejeté** — aucun avantage : −805,16 $ (2023), −379,82 $ (2024). Conservé seulement comme robot de validation opérationnelle (démo du 16 au 20 novembre 2026), sans valeur de rentabilité
- [EXP-0008](06_EXPERIMENTS/EXP-0008_balayage_asiatique_propose.md) — Balayage asiatique du haut ou du bas de fin de séance New York, puis retournement (XAUUSD) : **proposé**
- [EXP-0009](06_EXPERIMENTS/EXP-0009_frontier_criblage_1_or.md) — Frontier, criblage n° 1 de l'or : 13 hypothèses intrajournalières pré-enregistrées (cassures, balayages, momentum, heures, retour à la moyenne) : **rejeté** — rejetée : 378 configurations, aucun candidat ; meilleur t = 2,20 (seuil 2,5) ; Reality Check par famille p ≥ 0,21 ; au coût nominal 186 sur 378 positives, au coût stressé 37 ; balayage de fin de New York pendant l'Asie (idée de RL-0002) : 4 sur 64 positives au coût stressé, meilleur t = 0,17 ; deux pistes faibles non significatives (momentum Asie → Londres, bande de bruit au COMEX)
- [EXP-0010](06_EXPERIMENTS/EXP-0010_frontier_criblage_1_crypto.md) — Frontier, criblage n° 1 de BTCUSDT et ETHUSDT : les 13 hypothèses de l'or transposées telles quelles : **rejeté** — rejetée : 378 configurations par actif, aucun candidat ; BTC 98 positives au coût stressé, ETH 84 ; une seule configuration par actif à t ≥ 2,5, aucune ne passe les huit critères ; piste commune aux trois actifs, non significative par configuration : bande de bruit (12 sur 12 positives sur BTC et ETH, Reality Check p = 0,07 et 0,022)
- [EXP-0011](06_EXPERIMENTS/EXP-0011_frontier_portefeuille_1.md) — Frontier, portefeuille à réglage unique sur trois actifs (or, BTC, ETH) : les 13 familles composées : **inconclusif** — inconclusive : 378 essais, aucun candidat, aucun t ≥ 2,5 ; bande de bruit positive dans 12 configurations sur 12, Reality Check p = 0,063, meilleure configuration t = 1,95 qui n'échoue qu'au seuil de significativité ; toutes les autres familles négatives ou indiscernables du hasard
- [EXP-0012](06_EXPERIMENTS/EXP-0012_frontier_bande_de_bruit_fidele.md) — Frontier, bande de bruit fidèle à la publication (signal toutes les 30 min, sortie sur bande et VWAP) sur l'or, BTC et ETH : **rejeté** — rejetée : 12 configurations (4 par actif), aucune positive de façon significative ; t de −0,71 à +0,28 ; or et BTC négatifs au coût stressé, ETH à peine positif (+0,4 à +1,0 %) ; aucune ne survit au coût sévère ; la piste notée dans EXP-0009 à EXP-0011 ne tenait qu'à l'adaptation à stop fixe
- [EXP-0013](06_EXPERIMENTS/EXP-0013_frontier_tendance_change.md) — Frontier, momentum en série temporelle sur 7 paires de change (cours de référence de la BCE, pas journalier) : **rejeté** — rejetée : 8 configurations, aucune significative ; règle publiée (12 mois de recul, révision mensuelle) : +22,4 % en 14 ans au coût stressé, t = 0,93, Sharpe 0,24, +0,9 % au coût sévère, drawdown 18 % ; reculs de 1 et 3 mois négatifs (−10 à −26 %) ; Reality Check p = 0,47

## En attente de validation (00_INBOX) : aucune
