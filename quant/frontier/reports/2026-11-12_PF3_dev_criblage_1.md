# Frontier — jugement de PF3_XAU_BTC_ETH / dev

**Simulations, coûts stressés.** Aucun de ces chiffres n'est une performance réalisable ; un résultat sur DEV n'est jamais une preuve.

- Essais comptés : **378**. Sharpe annualisé maximal attendu par chance, selon le protocole (variance observée des essais) : **3.421**.
- **Candidats selon le protocole d'origine (D1 à D8) : 0.**
- *Analyse exploratoire, hors protocole (écart n° 1 refusé le 2026-11-12) :* avec la variance théorique, le maximum attendu par chance serait 0.962 ; avec D2 remplacé par « t ≥ 2,5 et Reality Check ≤ 0,10 », 0 configuration(s) passeraient. Cette lecture ne donne droit à rien.

## Par famille
| Famille | Essais | Net > 0 | Walk-forward net % | t | Reality Check p |
|---|---|---|---|---|---|
| imom_asia_london | 16 | 4 | 8.6211 | 1.457 | 0.182 |
| imom_close | 8 | 0 | -8.5015 | -5.186 | 1.0 |
| imom_london_ny | 8 | 2 | 0.7499 | 0.087 | 0.991 |
| imom_settle | 8 | 0 | -7.2641 | -4.495 | 1.0 |
| meanrev_boll | 48 | 6 | 1.2617 | 0.291 | 0.875 |
| meanrev_rsi2 | 48 | 11 | -6.2384 | -1.141 | 0.888 |
| noise_band | 12 | 12 | 22.7796 | 1.618 | 0.063 |
| orb_sessions | 108 | 2 | -46.9824 | -1.228 | 0.989 |
| sweep_asia_london | 16 | 0 | -75.5086 | -3.405 | 1.0 |
| sweep_london_ny | 16 | 0 | -36.1856 | -2.534 | 0.996 |
| sweep_ny_asia | 64 | 33 | 2.1769 | 0.215 | 0.672 |
| sweep_prevday | 8 | 0 | -46.4893 | -2.637 | 0.999 |
| tod_windows | 18 | 0 | -20.3699 | -2.6 | 1.0 |

## Les 15 meilleures configurations
| Essai | Famille | Paramètres | Trades | Net % | Sévère % | t | DSR | DD % | Placebo | Plateau | Années + | Critères échoués |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 22bd26c0 | noise_band | band=1.5, exit_min=1320, lookback=14, open_min=860, step_min=30, stop_k=0.5 | 1945 | 22.7528 | 4.1471 | 1.946 | 0.0 | 5.4148 | 99.9 | 1.0 | 6/8 | D2 |
| b42197b4 | noise_band | band=1.5, exit_min=1320, lookback=14, open_min=930, step_min=30, stop_k=0.5 | 1821 | 18.0031 | 0.2083 | 1.775 | 0.0 | 7.7748 | 100.0 | 1.0 | 5/8 | D2 |
| 59f3089d | noise_band | band=1.5, exit_min=1320, lookback=14, open_min=860, step_min=30, stop_k=1.0 | 1945 | 10.2639 | 1.5955 | 1.671 | 0.0 | 3.7489 | 99.7 | 1.0 | 5/8 | D2 |
| 93cf391f | noise_band | band=1.0, exit_min=1320, lookback=14, open_min=860, step_min=30, stop_k=0.5 | 2735 | 22.5706 | -3.8903 | 1.718 | 0.0 | 7.5359 | 100.0 | 1.0 | 6/8 | D2, D7 |
| 9b955267 | imom_asia_london | direction=1, entry_min=540, exit_min=1170, ref_min=0, sig_min=540, stop_k=1.0, threshold=0.25 | 1287 | 12.9199 | 8.278 | 2.302 | 0.0 | 3.0719 | 99.9 | 0.5 | 6/8 | D2, D5, D6 |
| a598a604 | imom_asia_london | direction=1, entry_min=540, exit_min=1170, ref_min=-1, sig_min=540, stop_k=1.0, threshold=0.25 | 1580 | 13.9579 | 7.3114 | 2.081 | 0.0 | 4.4454 | 100.0 | 0.5 | 6/8 | D2, D5, D6 |
| f6fe7dc5 | noise_band | band=1.5, exit_min=1320, lookback=14, open_min=540, step_min=30, stop_k=0.5 | 2515 | 31.4761 | 6.7884 | 1.982 | 0.0 | 14.737 | 100.0 | 1.0 | 5/8 | D2, D3, D8 |
| fd819687 | noise_band | band=1.0, exit_min=1320, lookback=14, open_min=930, step_min=30, stop_k=0.5 | 2595 | 22.6572 | -1.3307 | 1.921 | 0.0 | 9.167 | 100.0 | 1.0 | 5/8 | D2, D3, D7 |
| 779375ba | imom_asia_london | direction=1, entry_min=540, exit_min=1170, ref_min=0, sig_min=540, stop_k=1.0, threshold=0.0 | 3684 | 16.1486 | 2.2597 | 1.77 | 0.0 | 5.0569 | 99.9 | 0.5 | 5/8 | D2, D5, D6 |
| 3953d8f9 | noise_band | band=1.5, exit_min=1320, lookback=14, open_min=540, step_min=30, stop_k=1.0 | 2515 | 15.1529 | 3.1319 | 1.749 | 0.0 | 8.7206 | 100.0 | 0.667 | 4/8 | D2, D3, D5 |
| b1c61c40 | noise_band | band=1.0, exit_min=1320, lookback=14, open_min=930, step_min=30, stop_k=1.0 | 2595 | 8.5364 | -3.5427 | 1.359 | 0.0 | 4.9237 | 100.0 | 1.0 | 5/8 | D2, D3, D7 |
| 5be0c0c0 | noise_band | band=1.5, exit_min=1320, lookback=14, open_min=930, step_min=30, stop_k=1.0 | 1821 | 6.7566 | -1.8084 | 1.249 | 0.0 | 4.6563 | 99.8 | 1.0 | 4/8 | D2, D3, D7 |
| 44fd5e15 | noise_band | band=1.0, exit_min=1320, lookback=14, open_min=860, step_min=30, stop_k=1.0 | 2735 | 8.1943 | -4.2961 | 1.158 | 0.0 | 6.0036 | 99.9 | 0.75 | 6/8 | D2, D3, D7 |
| 60f618aa | meanrev_boll | bar_min=15, kind=boll, level=2.5, max_bars=24, stop_k=1.0, trend=200 | 2948 | 5.1891 | -9.0323 | 1.391 | 0.0 | 1.7902 | 100.0 | 0.167 | 6/8 | D2, D5, D6, D7 |
| cb4f42e5 | meanrev_boll | bar_min=15, kind=boll, level=2.5, max_bars=24, stop_k=0.5, trend=200 | 2981 | 6.7474 | -22.5685 | 1.031 | 0.0 | 3.0331 | 100.0 | 0.167 | 6/8 | D2, D5, D6, D7 |
