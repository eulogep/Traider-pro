# Frontier — jugement de FX7_D_ecb / dev

**Simulations, coûts stressés.** Aucun de ces chiffres n'est une performance réalisable ; un résultat sur DEV n'est jamais une preuve.

- Essais comptés : **8**. Sharpe annualisé maximal attendu par chance, selon le protocole (variance observée des essais) : **0.269**.
- **Candidats selon le protocole d'origine (D1 à D8) : 0.**
- *Analyse exploratoire, hors protocole (écart n° 1 refusé le 2026-11-12) :* avec la variance théorique, le maximum attendu par chance serait 0.387 ; avec D2 remplacé par « t ≥ 2,5 et Reality Check ≤ 0,10 », 0 configuration(s) passeraient. Cette lecture ne donne droit à rien.

## Par famille
| Famille | Essais | Net > 0 | Walk-forward net % | t | Reality Check p |
|---|---|---|---|---|---|
| tsmom_fx | 8 | 3 | 21.6757 | 0.904 | 0.467 |

## Les 15 meilleures configurations
| Essai | Famille | Paramètres | Trades | Net % | Sévère % | t | DSR | DD % | Placebo | Plateau | Années + | Critères échoués |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| d39740bc | tsmom_fx | lookback=252, rebalance=21, vol_window=60 | 109 | 22.3747 | 0.8822 | 0.934 | 0.4602 | 18.2719 | 99.9 | 0.0 | 8/14 | D2, D3, D5, D6, D8 |
| de7934cc | tsmom_fx | lookback=252, rebalance=5, vol_window=60 | 230 | 12.0085 | -10.2072 | 0.504 | 0.3041 | 25.0193 | 100.0 | 0.0 | 8/14 | D2, D3, D5, D6, D7, D8 |
| 7b45bd5a | tsmom_fx | lookback=126, rebalance=5, vol_window=60 | 413 | 2.3485 | -21.5032 | 0.097 | 0.1794 | 21.7498 | 99.4 | 0.0 | 6/14 | D2, D3, D5, D6, D7, D8 |
| c2a970a5 | tsmom_fx | lookback=126, rebalance=21, vol_window=60 | 220 | -4.2057 | -27.0378 | -0.179 | 0.1169 | 14.632 | 92.0 | 0.0 | 7/14 | D2, D3, D4, D5, D6, D7, D8 |
| 821e27b6 | tsmom_fx | lookback=63, rebalance=21, vol_window=60 | 317 | -10.1086 | -33.7573 | -0.435 | 0.0742 | 28.2436 | 84.6 | 0.0 | 6/14 | D2, D3, D4, D5, D6, D7, D8 |
| 597b42c4 | tsmom_fx | lookback=63, rebalance=5, vol_window=60 | 659 | -11.1137 | -36.4931 | -0.473 | 0.0688 | 26.4481 | 93.2 | 0.0 | 8/14 | D2, D3, D4, D5, D6, D7, D8 |
| 1750c298 | tsmom_fx | lookback=21, rebalance=5, vol_window=60 | 1139 | -22.7789 | -50.1958 | -0.994 | 0.0234 | 29.3732 | 76.9 | 0.0 | 7/14 | D2, D3, D4, D5, D6, D7, D8 |
| 2e634c6f | tsmom_fx | lookback=21, rebalance=21, vol_window=60 | 600 | -25.7497 | -50.5832 | -1.178 | 0.0165 | 31.3259 | 45.4 | 0.0 | 4/14 | D2, D3, D4, D5, D6, D7, D8 |
