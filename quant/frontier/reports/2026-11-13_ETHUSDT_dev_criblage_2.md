# Frontier — jugement de ETHUSDT_5m_binance / dev

**Simulations, coûts stressés.** Aucun de ces chiffres n'est une performance réalisable ; un résultat sur DEV n'est jamais une preuve.

- Essais comptés : **382**. Sharpe annualisé maximal attendu par chance, selon le protocole (variance observée des essais) : **3.614**.
- **Candidats selon le protocole d'origine (D1 à D8) : 0.**
- *Analyse exploratoire, hors protocole (écart n° 1 refusé le 2026-11-12) :* avec la variance théorique, le maximum attendu par chance serait 1.148 ; avec D2 remplacé par « t ≥ 2,5 et Reality Check ≤ 0,10 », 0 configuration(s) passeraient. Cette lecture ne donne droit à rien.

## Par famille
| Famille | Essais | Net > 0 | Walk-forward net % | t | Reality Check p |
|---|---|---|---|---|---|
| imom_asia_london | 16 | 4 | 12.1469 | 1.463 | 0.194 |
| imom_close | 8 | 0 | -3.2781 | -2.786 | 1.0 |
| imom_london_ny | 8 | 4 | 4.6459 | 0.797 | 0.278 |
| imom_settle | 8 | 0 | -3.231 | -1.689 | 1.0 |
| meanrev_boll | 48 | 3 | 0.3768 | 0.106 | 0.972 |
| meanrev_rsi2 | 48 | 4 | -2.0466 | -0.52 | 0.948 |
| noise_band | 12 | 12 | 28.696 | 2.027 | 0.022 |
| noise_faithful | 4 | 4 | -1.3958 | -0.505 | 0.576 |
| orb_sessions | 108 | 14 | -31.2484 | -0.788 | 0.557 |
| sweep_asia_london | 16 | 0 | -82.7495 | -4.45 | 1.0 |
| sweep_london_ny | 16 | 1 | -2.8941 | -0.238 | 0.761 |
| sweep_ny_asia | 64 | 42 | 15.998 | 1.562 | 0.291 |
| sweep_prevday | 8 | 0 | -38.9003 | -2.394 | 0.999 |
| tod_windows | 18 | 0 | -6.8893 | -1.288 | 1.0 |

## Les 15 meilleures configurations
| Essai | Famille | Paramètres | Trades | Net % | Sévère % | t | DSR | DD % | Placebo | Plateau | Années + | Critères échoués |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 6ef1dd6f | sweep_ny_asia | bar_min=15, exit_min=600, mode=immediate, ref=ny_late_3, stop_k=0.5, target_r=1.0, trig_end=540, trig_start=0 | 1578 | 21.495 | 1.4913 | 1.847 | 0.0 | 5.7855 | 100.0 | 0.833 | 5/6 | D2 |
| b1e3afc7 | sweep_ny_asia | bar_min=15, exit_min=600, mode=confirm, ref=ny_late_4, stop_k=0.5, target_r=1.0, trig_end=540, trig_start=0 | 1294 | 26.9548 | 9.8483 | 2.523 | 0.0 | 3.7709 | 100.0 | 0.667 | 6/6 | D2, D5 |
| 861c5770 | sweep_ny_asia | bar_min=15, exit_min=600, mode=confirm, ref=ny_late_3, stop_k=0.5, target_r=1.0, trig_end=540, trig_start=0 | 1339 | 21.4345 | 2.5386 | 2.06 | 0.0 | 5.264 | 100.0 | 0.667 | 5/6 | D2, D5 |
| 5ead0cbf | sweep_ny_asia | bar_min=15, exit_min=600, mode=confirm, ref=ny_late_4, stop_k=0.5, target_r=0.0, trig_end=540, trig_start=0 | 1294 | 21.3287 | 3.8128 | 1.909 | 0.0 | 4.6551 | 100.0 | 0.667 | 5/6 | D2, D5 |
| 731c110d | sweep_ny_asia | bar_min=15, exit_min=600, mode=immediate, ref=ny_late_4, stop_k=0.5, target_r=1.0, trig_end=540, trig_start=0 | 1536 | 20.7827 | 2.3347 | 1.716 | 0.0 | 8.2411 | 100.0 | 0.333 | 4/6 | D2, D5 |
| 8278c2ac | sweep_ny_asia | bar_min=15, exit_min=540, mode=confirm, ref=ny_late_4, stop_k=0.5, target_r=1.0, trig_end=540, trig_start=0 | 1290 | 17.3589 | 0.1386 | 1.664 | 0.0 | 5.2537 | 100.0 | 0.5 | 5/6 | D2, D5 |
| da4f0a87 | sweep_ny_asia | bar_min=15, exit_min=600, mode=confirm, ref=ny_late_3, stop_k=0.5, target_r=0.0, trig_end=540, trig_start=0 | 1339 | 17.1735 | -1.1117 | 1.584 | 0.0 | 7.3663 | 100.0 | 0.833 | 5/6 | D2, D7 |
| a925eb86 | noise_band | band=1.5, exit_min=1320, lookback=14, open_min=540, step_min=30, stop_k=0.5 | 887 | 30.9977 | 17.2791 | 2.27 | 0.0 | 11.7619 | 100.0 | 0.667 | 3/6 | D2, D3, D5 |
| a52549a8 | noise_band | band=1.5, exit_min=1320, lookback=14, open_min=540, step_min=30, stop_k=1.0 | 887 | 13.6535 | 7.7454 | 1.829 | 0.0 | 6.0358 | 99.6 | 0.667 | 3/6 | D2, D3, D5 |
| 66fe876a | noise_band | band=1.0, exit_min=1320, lookback=14, open_min=930, step_min=30, stop_k=0.5 | 942 | 20.0224 | 6.1912 | 1.794 | 0.0 | 11.8755 | 99.8 | 0.333 | 3/6 | D2, D3, D5 |
| ecf69512 | imom_asia_london | direction=1, entry_min=540, exit_min=1170, ref_min=-1, sig_min=540, stop_k=1.0, threshold=0.25 | 596 | 10.791 | 6.802 | 1.785 | 0.0 | 4.8551 | 99.0 | 0.5 | 5/6 | D2, D5, D6 |
| 2ff5e70c | imom_asia_london | direction=1, entry_min=540, exit_min=1170, ref_min=0, sig_min=540, stop_k=1.0, threshold=0.25 | 596 | 10.6936 | 6.7088 | 1.669 | 0.0 | 4.6171 | 98.8 | 0.5 | 4/6 | D2, D5, D6 |
| 062af959 | noise_band | band=1.0, exit_min=1320, lookback=14, open_min=930, step_min=30, stop_k=1.0 | 942 | 9.7884 | 3.42 | 1.65 | 0.0 | 5.8393 | 99.6 | 0.333 | 3/6 | D2, D3, D5 |
| 7251900b | noise_band | band=1.0, exit_min=1320, lookback=14, open_min=540, step_min=30, stop_k=1.0 | 1181 | 12.0296 | 4.2937 | 1.456 | 0.0 | 10.3663 | 99.7 | 0.667 | 3/6 | D2, D3, D5 |
| 328774c2 | imom_asia_london | direction=1, entry_min=540, exit_min=1170, ref_min=-1, sig_min=540, stop_k=1.0, threshold=0.0 | 1660 | 14.6993 | 3.5096 | 1.451 | 0.0 | 8.1699 | 99.4 | 0.5 | 4/6 | D2, D5, D6 |
