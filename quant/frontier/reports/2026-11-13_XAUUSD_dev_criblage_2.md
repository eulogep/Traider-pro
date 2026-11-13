# Frontier — jugement de XAUUSD_M1_mqdemo / dev

**Simulations, coûts stressés.** Aucun de ces chiffres n'est une performance réalisable ; un résultat sur DEV n'est jamais une preuve.

- Essais comptés : **382**. Sharpe annualisé maximal attendu par chance, selon le protocole (variance observée des essais) : **3.073**.
- **Candidats selon le protocole d'origine (D1 à D8) : 0.**
- *Analyse exploratoire, hors protocole (écart n° 1 refusé le 2026-11-12) :* avec la variance théorique, le maximum attendu par chance serait 1.314 ; avec D2 remplacé par « t ≥ 2,5 et Reality Check ≤ 0,10 », 0 configuration(s) passeraient. Cette lecture ne donne droit à rien.

## Par famille
| Famille | Essais | Net > 0 | Walk-forward net % | t | Reality Check p |
|---|---|---|---|---|---|
| imom_asia_london | 16 | 5 | 8.6921 | 1.566 | 0.207 |
| imom_close | 8 | 0 | -6.3966 | -5.384 | 1.0 |
| imom_london_ny | 8 | 0 | -7.8794 | -1.569 | 1.0 |
| imom_settle | 8 | 0 | -3.5246 | -3.223 | 1.0 |
| meanrev_boll | 48 | 4 | -2.1929 | -0.684 | 0.953 |
| meanrev_rsi2 | 48 | 0 | -10.5627 | -1.575 | 0.981 |
| noise_band | 12 | 11 | 6.955 | 1.007 | 0.327 |
| noise_faithful | 4 | 0 | -0.2429 | -0.086 | 0.77 |
| orb_sessions | 108 | 13 | -9.82 | -0.699 | 0.959 |
| sweep_asia_london | 16 | 0 | -25.1795 | -1.836 | 0.944 |
| sweep_london_ny | 16 | 0 | -22.723 | -1.51 | 0.998 |
| sweep_ny_asia | 64 | 4 | -5.158 | -0.542 | 0.93 |
| sweep_prevday | 8 | 0 | -14.9167 | -0.99 | 0.872 |
| tod_windows | 18 | 0 | -5.6898 | -0.776 | 1.0 |

## Les 15 meilleures configurations
| Essai | Famille | Paramètres | Trades | Net % | Sévère % | t | DSR | DD % | Placebo | Plateau | Années + | Critères échoués |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| a9067ccd | imom_asia_london | direction=1, entry_min=540, exit_min=1170, ref_min=-1, sig_min=540, stop_k=1.0, threshold=0.25 | 417 | 13.3473 | 8.2238 | 2.195 | 0.0 | 4.9926 | 99.5 | 0.25 | 4/5 | D2, D5 |
| a27fa3c4 | imom_asia_london | direction=1, entry_min=540, exit_min=1170, ref_min=0, sig_min=540, stop_k=1.0, threshold=0.0 | 364 | 11.6245 | 7.024 | 2.005 | 0.0 | 4.0949 | 99.6 | 0.25 | 2/5 | D2, D3, D5 |
| 2d922575 | noise_band | band=1.5, exit_min=1320, lookback=14, open_min=860, step_min=30, stop_k=1.0 | 509 | 7.1938 | 0.5997 | 1.496 | 0.0 | 2.5407 | 98.4 | 0.25 | 4/5 | D2, D5, D6 |
| a9ce9e3f | imom_asia_london | direction=1, entry_min=540, exit_min=1170, ref_min=0, sig_min=540, stop_k=1.0, threshold=0.25 | 125 | 5.199 | 3.644 | 1.613 | 0.0 | 2.8254 | 95.6 | 0.5 | 2/5 | D1, D2, D3, D5 |
| 92c59747 | noise_band | band=1.5, exit_min=1320, lookback=14, open_min=860, step_min=30, stop_k=0.5 | 509 | 13.118 | -1.2911 | 1.443 | 0.0 | 5.4148 | 95.5 | 0.5 | 5/5 | D2, D5, D6, D7 |
| 34e55d47 | orb_sessions | bar_min=5, exit_min=1320, open_min=860, range_min=60, stop_mode=range, target_r=2.0 | 1164 | 20.1304 | -34.5772 | 1.345 | 0.0 | 9.4255 | 98.7 | 0.286 | 4/5 | D2, D5, D6, D7 |
| 44f2a700 | orb_sessions | bar_min=5, exit_min=1320, open_min=860, range_min=60, stop_mode=range, target_r=1.0 | 1164 | 12.4541 | -35.7501 | 0.959 | 0.0 | 10.4091 | 99.3 | 0.167 | 3/5 | D2, D5, D6, D7 |
| 6863f334 | noise_band | band=1.0, exit_min=1320, lookback=14, open_min=860, step_min=30, stop_k=1.0 | 753 | 5.5741 | -4.5399 | 0.957 | 0.0 | 4.2944 | 95.9 | 0.5 | 5/5 | D2, D5, D6, D7 |
| ee9497d1 | meanrev_boll | bar_min=15, kind=boll, level=2.5, max_bars=8, stop_k=0.5, trend=200 | 901 | 3.5278 | -19.4816 | 0.709 | 0.0 | 6.5569 | 100.0 | 0.0 | 3/5 | D2, D5, D6, D7 |
| 99aa789d | orb_sessions | bar_min=5, exit_min=1170, open_min=860, range_min=60, stop_mode=range, target_r=0.0 | 1165 | 10.1254 | -43.4315 | 0.615 | 0.0 | 11.7247 | 97.4 | 0.167 | 3/5 | D2, D5, D6, D7 |
| da12abd7 | meanrev_boll | bar_min=15, kind=boll, level=2.5, max_bars=24, stop_k=1.0, trend=200 | 876 | 2.0525 | -9.2322 | 0.613 | 0.0 | 4.0186 | 99.3 | 0.0 | 3/5 | D2, D5, D6, D7 |
| cb46707a | noise_band | band=1.0, exit_min=1320, lookback=14, open_min=930, step_min=30, stop_k=0.5 | 709 | 5.0726 | -12.6666 | 0.599 | 0.0 | 5.5361 | 95.7 | 0.333 | 4/5 | D2, D5, D6, D7 |
| 3e45d232 | orb_sessions | bar_min=5, exit_min=1170, open_min=860, range_min=60, stop_mode=range, target_r=2.0 | 1165 | 7.1452 | -46.9102 | 0.509 | 0.0 | 9.261 | 97.1 | 0.143 | 3/5 | D2, D5, D6, D7 |
| 4eae9511 | noise_band | band=1.0, exit_min=1320, lookback=14, open_min=860, step_min=30, stop_k=0.5 | 753 | 12.5086 | -9.1374 | 1.185 | 0.0 | 7.2213 | 92.9 | 0.25 | 5/5 | D2, D4, D5, D6, D7 |
| 618e6964 | orb_sessions | bar_min=5, exit_min=1320, open_min=860, range_min=60, stop_mode=range, target_r=0.0 | 1164 | 20.4719 | -35.2282 | 1.147 | 0.0 | 12.7688 | 97.1 | 0.167 | 3/5 | D2, D5, D6, D7, D8 |
