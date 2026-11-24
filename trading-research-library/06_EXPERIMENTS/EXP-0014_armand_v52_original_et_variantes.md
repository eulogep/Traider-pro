# EXP-0014 — Armand V5.2 Cash Machine : version originale et variantes pré-enregistrées sur 8 futures crypto

**Verdict : rejeté. Aucune variante rentable nette après coûts.** Moteur corrigé `armand-v5.2.1` (2026-11-25) : PF 0,646 à 0,924, 0 liquidation ; les chiffres de `armand-v5.2.0` (PF 0,597 à 0,927, 139 liquidations pour la version originale) restent publiés avec leur erratum. Simulations historiques sur 1 an synchrone (`2025-11-01 → 2026-10-31`) des 8 contrats perpétuels USD-M Binance Vision (klines 5 min + funding réel 8 h / 4 h), capital initial 10 000 $.

| Champ | Valeur |
|---|---|
| Version du code | paquet `ai_trader_optimizer.armand` (`armand-v5.2.0`), branche `armand/v5.2` (issue de Frontier 0.2.0 `20d6188`) |
| Ressource liée | [RL-0012](../01_STRATEGIES/RL-0012.md) — `Strategie_Armand_V5.2_Cash_Machine.pdf` (SHA-256 `ed35271d...`) |
| Spécification | `docs/armand/SPECIFICATION_ARMAND_V52.md` |
| Marchés | 8 contrats perpétuels USD-M : `BTCUSDT`, `ETHUSDT`, `SOLUSDT`, `XRPUSDT`, `ZECUSDT`, `INJUSDT`, `PUMPUSDT`, `HYPEUSDT` |
| Périodes | 1 an synchrone : `2025-11-01 → 2026-10-31` (échauffement `2025-10`) ; horizons 1 j, 2 j, 1 sem, 2 sem, 1 mois, 3 mois, 6 mois, 1 an |
| Source de données | Archive publique Binance Vision USD-M Futures (`klines 5m` + `fundingRate`), sommes SHA-256 vérifiées, CC BY-NC-SA 4.0 (recherche personnelle hors production, hors git) |
| Coûts et microstructure | Commissions maker (2 bps) / taker (5 bps), spread par tier de liquidité (1–8 bps), slippage marché/SL (1,5–8 bps), funding réel, marge isolée, liquidation + frais (50–75 bps), exécutions partielles, précision tick/step ; stress ×1,0, ×1,5 et ×2,5 |
| Variantes pré-enregistrées | `V5.2-ORIG`, `V5.2-R1-LEV10`, `V5.2-R2-EXP`, `V5.2-R3-PROT`, `V5.2-R4-INST` + 8 sensibilités |
| Mesures | Net après coûts, décomposition frais/spread/slippage/funding, Win Rate, Profit Factor, Drawdown max, liquidations, horizons 1 j → 1 an, attribution par symbole, matrice de corrélation |
| Résultat | **rejetée** : `V5.2-ORIG` −9 995,91 $ (−99,96 %, DD −99,97 %, 4 893 trades, WR 35,83 %, PF 0,856, 139 liquidations, solde épuisé le 2026-04-18) ; variantes pré-enregistrées toutes négatives (`R1` −97,80 % PF 0,888 ; `R2` −97,17 % PF 0,887 ; `R3` halt −13,09 % PF 0,597 ; `R4` halt −10,67 %, 0 liq., PF 0,812) ; sensibilités A1/A2/coûts/sous-ensembles toutes négatives (BTC+ETH −72,39 %, Vantage-4 −95,67 %) |
| Résultat, moteur 5.2.1 | `V5.2-ORIG` −99,96 % (DD −99,97 %, 5 828 trades, WR 35,93 %, PF 0,896, **0 liquidation**) ; `R1` −98,18 % ; `R2` −95,18 % ; `R3` −13,30 % (arrêt) ; `R4` −10,31 % (arrêt) ; `docs/armand/results/armand-v5.2.1/` |
| Diagnostic | `EXP-0015` : décomposition des pertes, ablations pré-enregistrées, horizons, instruments (`docs/armand/DIAGNOSTIC_ARMAND_V521.md`) |
| Documents d'origine | `docs/armand/RAPPORT_PERFORMANCES_ET_RISQUES.md`, `docs/armand/results/exp_0014_armand_results.json` |


## Contamination des périodes réservées de Frontier (consignée le 2026-11-25)
EXP-0014 utilise des futures BTCUSDT et ETHUSDT (Binance USD-M) du **2025-10-01 au 2026-10-31**. La période de validation réservée (`val`) du protocole Frontier pour la crypto couvre **2024-08 → 2026-04**, sur les jeux `BTCUSDT_5m_binance` et `ETHUSDT_5m_binance` (spot). Les instruments diffèrent (futures contre spot), mais le marché est le même. **Les mois 2025-10 → 2026-04 de BTC et d'ETH doivent donc être tenus pour consultés.** Une future stratégie candidate de Frontier sur BTC ou ETH ne pourra pas invoquer ces mois comme données jamais vues ; sa validation devra exclure cette sous-période, ou la déclarer. Les mois 2026-05 → 2026-10 étaient hors des périodes réservées de Frontier. Aucun résultat de Frontier n'est modifié.
