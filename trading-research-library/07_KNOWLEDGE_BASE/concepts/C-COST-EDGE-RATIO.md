# C-COST-EDGE-RATIO — Rapport entre avantage brut et coût par trade

Mesurer, **avant** de regarder un résultat net, l'avantage brut moyen par trade (sans aucun coût) et le coût moyen par trade (commissions, spread, glissement, financement), dans la même unité (R, ou ROI sur marge).

## Ce que le projet a mesuré
| Cas | Avantage brut par trade | Coût par trade | Rapport coût / avantage | Issue |
|---|---|---|---|---|
| Armand V5.2, 27 trades par jour (EXP-0015) | +1,27 % de ROI | 4,05 % de ROI | 3,2 | perte nette dans tous les passages |
| Frontier, cassure ETH `d9deabff` | +0,161 R (espérance nette 0,089 R + coût 0,072 R) | 0,072 R | 0,45 | perd au coût sévère |
| Frontier, Bollinger BTC `c3088596` | +0,031 R | 0,010 R | 0,32 | perd au coût sévère |
| Frontier, or : 382 configurations | — | — | — | 190 positives au coût nominal, 37 au stressé, 4 au sévère |

## Règle d'usage
Rapporter systématiquement les deux nombres. **Hypothèse exploratoire, non validée :** tant que le coût dépasse la moitié de l'avantage brut, une hausse modeste des frais suffit à inverser le résultat.

Voir `07_KNOWLEDGE_BASE/ENSEIGNEMENTS_2026-11-25.md`, E1 et E2.
