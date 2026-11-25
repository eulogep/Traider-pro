# C-MTF-POI-PULLBACK — Biais multi-unités et repli sur POI à gestion par ROI

Fiche conceptuelle commune : chaque source garde sa propre fiche ; celle-ci rassemble la mécanique, les hypothèses implicites et ce que le projet a mesuré. **Une expérience n'est pas dupliquée : elle se rattache ici.**

## Définition
Stratégie directionnelle multi-unités (biais de tendance sur horizon supérieur H4, filtre d'amplitude et momentum sur horizon intermédiaire M15) qui recherche une entrée sur repli vers un **Point of Interest (POI)** médian d'une impulsion récente, par ordre au marché si le prix traverse le POI ou par ordre limite ajusté sinon. La gestion du risque et des sorties est exprimée en **pourcentage de ROI sur marge isolée** (stop-loss initial, passage au break-even, clôture partielle à mi-parcours, take-profit final différencié par actif).

## Mécanique type et risques structurels
| Composant | Rôle | Points de fragilité connus |
|---|---|---|
| Biais H4 (`net / range`) | Sélection de direction tendancielle | Sensible aux définitions (`close - open` vs `close - close`, `H-L` vs `C-C`) ; bascule en M15 si neutre |
| Filtre M15 (`(haut - bas)/prix ≥ 0,4 %`) | Écarter les marchés plats | Ne mesure pas le régime de coût (spread/slippage sur altcoins peu liquides) |
| Calcul du POI (`win_hi/lo`, `after_hi/lo`) | Cible de repli à 50 % d'impulsion | Souvent sous-spécifié dans les documents narratifs ; risque d'ambiguïté de structure |
| Ordre limite réévalué toutes les 10 min | Suivi dynamique du repli | Risque de churn annulation/replacement si le seuil d'écart est mal défini ; sélection adverse (les trades gagnants filent sans remplir, les retournements remplissent) |
| Marge fixe isolée à fort levier (`×30`) | Dimensionnement rapide | Un SL à −35 % de ROI équivaut à −1,167 % de prix seulement (bruit fréquent sur crypto) ; risque de liquidation isolée en cas de gap/mèche violente ; forte corrélation entre les 8 cryptoactifs pouvant multiplier le risque simultané (jusqu'à 8 × 4 % = 32 % de marge, 9,6× de levier brut) |
| Sorties étagées (BE +35 %, TP partiel 50 % à +50 %, TP final +100 %/+150 %) | Verrouillage psychologique des gains | Un BE au prix d'entrée est **négatif net après frais/spread/funding** ; couper 50 % tôt réduit l'espérance sur les grandes tendances ; asymétrie des sorties à mesurer net de coûts |

## Variantes rencontrées
| Ressource | Marchés | Biais / Fenêtre | Entrée | Stop / Objectif |
|---|---|---|---|---|
| RL-0012 (Armand V5.2 Cash Machine) | 8 crypto futures (BTC, ETH, SOL, XRP, ZEC, INJ, PUMP, HYPE) | H4 (8 bougies, ±0,35) + M15 (16 bougies, range ≥ 0,4 %) | Marché si prix ≤ POI×1,0005 (long) / ≥ POI×0,9995 (short) ; sinon limite POI×0,999 / ×1,001 | SL −35 % ROI, BE +35 % ROI, TP1 50 % à +50 % ROI, TP2 +100 % ROI (+150 % INJ/HYPE/ZEC) |

## Ce que le projet a déjà mesuré sur les actifs crypto
- **EXP-0010** (Frontier, criblage n° 1 de BTCUSDT et ETHUSDT, 2017-08 → 2022-03, 756 configurations) : aucun candidat ne passe les critères D1 à D8 au coût stressé.
- **EXP-0012** (Frontier, bande de bruit sur or, BTC, ETH) : rejetée, sensibilité forte aux coûts.
- **EXP-0014** : mesure dédiée d'Armand V5.2 originale et de ses variantes pré-enregistrées sur les 8 contrats perpétuels crypto (Binance Vision USD-M futures + funding réel).

## Expériences
- [EXP-0014](../../06_EXPERIMENTS/EXP-0014_armand_v52_original_et_variantes.md) : rejetée (moteur corrigé 5.2.1 : version originale −99,96 %, 0 liquidation).
- [EXP-0015](../../06_EXPERIMENTS/EXP-0015_armand_diagnostic_ablations.md) : diagnostic. L'avantage brut est minime (+1,27 % de ROI par trade) et des coûts 3,2 fois supérieurs le détruisent. Le repli au POI réduit fortement le nombre de trades (exploratoire). Stratégie archivée.

Les ressources liées sont tenues à jour dans `catalog.json` et `INDEX.md`. Un résultat négatif n'est jamais effacé.
