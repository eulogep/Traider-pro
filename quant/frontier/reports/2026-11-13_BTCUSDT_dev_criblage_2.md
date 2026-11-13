# Frontier — jugement de BTCUSDT_5m_binance / dev

**Simulations, coûts stressés.** Aucun de ces chiffres n'est une performance réalisable ; un résultat sur DEV n'est jamais une preuve.

- Essais comptés : **382**. Sharpe annualisé maximal attendu par chance, selon le protocole (variance observée des essais) : **3.15**.
- **Candidats selon le protocole d'origine (D1 à D8) : 0.**
- *Analyse exploratoire, hors protocole (écart n° 1 refusé le 2026-11-12) :* avec la variance théorique, le maximum attendu par chance serait 1.148 ; avec D2 remplacé par « t ≥ 2,5 et Reality Check ≤ 0,10 », 0 configuration(s) passeraient. Cette lecture ne donne droit à rien.

## Par famille
| Famille | Essais | Net > 0 | Walk-forward net % | t | Reality Check p |
|---|---|---|---|---|---|
| imom_asia_london | 16 | 4 | 0.7773 | 0.133 | 0.466 |
| imom_close | 8 | 0 | -6.8876 | -3.153 | 1.0 |
| imom_london_ny | 8 | 3 | 2.7635 | 0.324 | 0.622 |
| imom_settle | 8 | 0 | -5.4755 | -3.116 | 1.0 |
| meanrev_boll | 48 | 8 | 7.7247 | 1.417 | 0.29 |
| meanrev_rsi2 | 48 | 16 | 5.2669 | 0.75 | 0.527 |
| noise_band | 12 | 12 | 18.6114 | 1.662 | 0.07 |
| noise_faithful | 4 | 0 | -0.1051 | -0.02 | 0.696 |
| orb_sessions | 108 | 2 | -69.0606 | -1.475 | 0.989 |
| sweep_asia_london | 16 | 0 | -62.6555 | -3.398 | 1.0 |
| sweep_london_ny | 16 | 0 | -7.4812 | -0.563 | 0.877 |
| sweep_ny_asia | 64 | 52 | 18.6076 | 1.178 | 0.277 |
| sweep_prevday | 8 | 0 | -27.8032 | -2.406 | 0.999 |
| tod_windows | 18 | 1 | -12.2856 | -2.566 | 1.0 |

## Les 15 meilleures configurations
| Essai | Famille | Paramètres | Trades | Net % | Sévère % | t | DSR | DD % | Placebo | Plateau | Années + | Critères échoués |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 67ab8923 | noise_band | band=1.5, exit_min=1320, lookback=14, open_min=930, step_min=30, stop_k=0.5 | 655 | 23.0882 | 13.3504 | 2.056 | 0.0 | 9.3253 | 99.8 | 1.0 | 4/6 | D2 |
| 570fe530 | noise_band | band=1.5, exit_min=1320, lookback=14, open_min=860, step_min=30, stop_k=0.5 | 711 | 20.7099 | 10.6716 | 1.834 | 0.0 | 6.621 | 99.4 | 0.75 | 5/6 | D2 |
| 589ca0fc | noise_band | band=1.0, exit_min=1320, lookback=14, open_min=930, step_min=30, stop_k=0.5 | 944 | 20.705 | 8.37 | 1.694 | 0.0 | 11.6408 | 99.3 | 1.0 | 5/6 | D2 |
| 71e5e496 | noise_band | band=1.0, exit_min=1320, lookback=14, open_min=860, step_min=30, stop_k=0.5 | 992 | 18.4754 | 6.3516 | 1.455 | 0.0 | 9.3044 | 98.6 | 0.75 | 4/6 | D2 |
| 997f6757 | noise_band | band=1.5, exit_min=1320, lookback=14, open_min=540, step_min=30, stop_k=1.0 | 875 | 16.5295 | 10.7757 | 2.119 | 0.0 | 6.3734 | 99.9 | 0.667 | 4/6 | D2, D5 |
| ef8acc31 | noise_band | band=1.5, exit_min=1320, lookback=14, open_min=540, step_min=30, stop_k=0.5 | 875 | 26.7041 | 15.7754 | 1.841 | 0.0 | 14.3771 | 99.8 | 1.0 | 4/6 | D2, D8 |
| b1d53a26 | noise_band | band=1.5, exit_min=1320, lookback=14, open_min=930, step_min=30, stop_k=1.0 | 655 | 9.7308 | 5.6315 | 1.724 | 0.0 | 4.5237 | 99.2 | 0.667 | 4/6 | D2, D5 |
| 33bccdf4 | noise_band | band=1.0, exit_min=1320, lookback=14, open_min=930, step_min=30, stop_k=1.0 | 944 | 9.0362 | 3.3842 | 1.452 | 0.0 | 5.8418 | 98.3 | 0.667 | 4/6 | D2, D5 |
| dd6db5d9 | sweep_ny_asia | bar_min=15, exit_min=600, mode=confirm, ref=ny_late_3, stop_k=0.5, target_r=0.0, trig_end=540, trig_start=0 | 1324 | 14.9636 | 0.0762 | 1.341 | 0.0 | 7.32 | 99.8 | 0.833 | 4/6 | D2, D6 |
| 3b463598 | sweep_ny_asia | bar_min=15, exit_min=600, mode=confirm, ref=ny_late_4, stop_k=0.5, target_r=1.0, trig_end=540, trig_start=0 | 1271 | 18.1798 | 2.2308 | 1.864 | 0.0 | 8.2176 | 100.0 | 0.833 | 3/6 | D2, D3, D6 |
| 6e972c17 | imom_asia_london | direction=1, entry_min=540, exit_min=1170, ref_min=0, sig_min=540, stop_k=1.0, threshold=0.25 | 566 | 9.4804 | 6.2681 | 1.601 | 0.0 | 3.0352 | 98.3 | 0.0 | 5/6 | D2, D5, D6 |
| e90e5ecc | sweep_ny_asia | bar_min=15, exit_min=600, mode=confirm, ref=ny_late_4, stop_k=0.5, target_r=0.0, trig_end=540, trig_start=0 | 1271 | 16.8614 | 2.703 | 1.574 | 0.0 | 8.4018 | 100.0 | 0.833 | 3/6 | D2, D3, D6 |
| bebbd1c4 | noise_band | band=1.0, exit_min=1320, lookback=14, open_min=540, step_min=30, stop_k=0.5 | 1200 | 19.4835 | 3.7696 | 1.272 | 0.0 | 18.2066 | 98.6 | 1.0 | 4/6 | D2, D3, D8 |
| 57c18e45 | noise_band | band=1.0, exit_min=1320, lookback=14, open_min=540, step_min=30, stop_k=1.0 | 1200 | 9.8168 | 2.2369 | 1.131 | 0.0 | 10.6125 | 96.2 | 0.667 | 4/6 | D2, D3, D5 |
| d8985464 | noise_band | band=1.5, exit_min=1320, lookback=14, open_min=860, step_min=30, stop_k=1.0 | 711 | 4.8796 | 0.7057 | 0.822 | 0.0 | 6.5999 | 89.7 | 0.75 | 4/6 | D2, D3, D4 |
