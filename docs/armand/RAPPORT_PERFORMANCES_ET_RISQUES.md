# Rapport de performances et de risques — ATO Armand V5.2 (EXP-0014)

**Date :** 2026-11-24  
**Expérience enregistrée :** `EXP-0014` (`trading-research-library/06_EXPERIMENTS/EXP-0014_armand_v52_original_et_variantes.md`)  
**Ressource :** `RL-0012` (`Strategie_Armand_V5.2_Cash_Machine.pdf`, SHA-256 `ed35271d9b615098099d71ee2d2e3fbd8abd481326e275d39d93aa19d24b7ea4`)  
**Moteur :** `ai_trader_optimizer.armand` (`armand-v5.2.0`), worktree indépendant `traider-pro-armand` (branche `armand/v5.2`, issu d'ATO Frontier 0.2.0 `20d6188`).  
**Données :** Archive publique Binance Vision USD-M Perpetual Futures (`klines 5m` + `fundingRate` réel 8 h / 4 h), sommes SHA-256 vérifiées, 114 048 bougies 5 min par actif (`2025-10-01` → `2026-10-31`, simulation du `2025-11-01` au `2026-10-31`, 365 jours synchrones sur les 8 actifs, capital initial **10 000,00 $**).  
**Artefacts reproductibles :** `docs/armand/results/exp_0014_armand_results.json`, `docs/armand/results/V5.2-*_trades.csv`, `docs/armand/results/V5.2-*_equity_daily.csv`.

> **ERRATUM du 2026-11-25 — moteur `armand-v5.2.1`.** Les chiffres ci-dessous ont été produits par `armand-v5.2.0`, qui contenait une erreur de priorité dans chaque bougie de 5 minutes.
> - **L'erreur.** La liquidation était testée avant le stop, sur le plus bas (ou le plus haut) de la bougie. Toute mèche qui dépassait les deux niveaux comptait donc une liquidation, avec perte de toute la marge, alors qu'un prix continu touche le stop d'abord (1,17 % contre environ 2,3 à 2,8 %). De plus, un stop franchi par un écart d'ouverture était exécuté au prix du stop, et non au prix d'ouverture.
> - **La correction.** Une liquidation ne vient plus que d'une bougie qui *ouvre* au-delà du prix de liquidation, et un stop franchi à l'ouverture est exécuté à ce prix. Le test `test_a_wick_beyond_the_liquidation_price_hits_the_stop_first_and_never_liquidates` le prouve : il échoue sur 5.2.0 (134 liquidations sur des données synthétiques) et réussit sur 5.2.1 (0).
> - **Les résultats de 5.2.0 sont conservés tels quels** dans `docs/armand/results/`. Ceux de 5.2.1 sont dans `docs/armand/results/armand-v5.2.1/`. **Le verdict ne change pas : rejetée.**
>
> | Version (moteur 5.2.1) | Net | DD max | Trades | Réussite | PF | Liquidations |
> |---|---|---|---|---|---|---|
> | `V5.2-ORIG` | −9 995,86 $ (−99,96 %) | −99,97 % | 5 828 | 35,93 % | 0,896 | **0** (139 en 5.2.0) |
> | `V5.2-R1-LEV10` | −98,18 % | −98,35 % | 9 840 | 35,97 % | 0,883 | 0 |
> | `V5.2-R2-EXP` | −95,18 % | −95,86 % | 2 719 | 36,52 % | 0,891 | 0 |
> | `V5.2-R3-PROT` | −13,30 % (arrêt) | −15,38 % | 64 | 32,81 % | 0,730 | 0 |
> | `V5.2-R4-INST` | −10,31 % (arrêt) | −11,92 % | 438 | 38,13 % | 0,810 | 0 |
>
> Sensibilités (5.2.1) : coûts ×1,5 −99,96 % (PF 0,871) ; coûts ×2,5 −99,96 % (PF 0,797) ; A1 strict −99,96 % (PF 0,812) ; A2 clôtures −99,96 % (PF 0,901) ; BTC + ETH −71,64 % (PF 0,896) ; 4 symboles Vantage −95,19 % (PF 0,924). **Le diagnostic détaillé (pertes avant frais, ablations, horizons, instruments) est dans `DIAGNOSTIC_ARMAND_V521.md`.**

> **Avertissement :** Tous les chiffres ci-dessous sont des **simulations historiques** soumises aux hypothèses déclarées dans `SPECIFICATION_ARMAND_V52.md`. Un résultat simulé ne constitue jamais une promesse de performance future.

---

## 1. Verdict exécutif : REJETÉE (aucun avantage net démontré)

1. **Stratégie originale `V5.2-ORIG` :** sur 1 an synchrone des 8 contrats perpétuels crypto (10 000 $ initiaux), la stratégie perd **−9 995,91 $ (−99,96 %)**, avec un drawdown maximal de **−99,97 %** et **139 liquidations isolées**. Le compte tombe à **4,09 $** dès le **18 avril 2026** (au bout de **5 mois et demi** et **4 893 trades**), en dessous du notionnel minimal de 5 $.
2. **L'échec n'est PAS un artefact d'ambiguïté ni d'un seul actif :** toutes les analyses de sensibilité confirment une espérance négative (`PF = 0,764 à 0,927`) :
   - Ambiguïté `A1` (`POI strict_after`) : **−99,96 %** (PF `0,784`, 131 liquidations).
   - Ambiguïté `A2` (`H4 close_only`) : **−99,96 %** (PF `0,872`, 142 liquidations).
   - Sous-ensemble `BTC + ETH` uniquement : **−72,39 %** (DD `−76,17 %`, PF `0,897`).
   - Sous-ensemble compatible CFD Vantage (`BTC, ETH, SOL, XRP`) : **−95,67 %** (DD `−97,68 %`, PF `0,927`).
3. **Le piège du court terme (« l'illusion Cash Machine ») :** sur des fenêtres glissantes courtes durant sa vie active, `V5.2-ORIG` affiche **37,1 %** de journées positives (pic **+49,49 %** en 1 jour) et **28,9 %** de fenêtres de 2 jours positives (pic **+65,64 %** en 2 jours) — d'autant plus trompeur si les notifications ne signalent que les trades gagnants. Pourtant, **0,0 %** des fenêtres de 2 semaines (0/11), **0,0 %** des mois (0/5) et **0,0 %** des trimestres sont positifs.
4. **Les 4 variantes améliorées pré-enregistrées (`R1` à `R4`)** démontrent que les garde-fous de risque **protègent efficacement le capital contre la ruine** (`V5.2-R4-INST` : **0 liquidation**, perte plafonnée à **−10,67 %** / DD **−11,84 %** grâce au circuit breaker −12 %), mais **ne rendent pas le signal rentable** (`PF` maximal **0,888** en `R1`, **0,812** en `R4`).
5. **Compatibilité Vantage MT5 et capital 50 € :** **incompatibilité mathématique démontrée** (voir `COMPATIBILITE_MT5_VANTAGE.md`) et limitations majeures non documentées sur **FX Mate** (voir `MATRICE_COMPATIBILITE_FXMATE.md`).

---

## 2. Comparaison complète : Stratégie originale vs Variantes pré-enregistrées (10 000 $ initiaux)

| Variante | Résultat net ($) | Rendement | Max DD | Trades | Fréq. (/j) | Win Rate | Profit Factor | Frais ($) | Spread ($) | Slippage ($) | Funding ($) | Liquidations | Halt / État final |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **`V5.2-ORIG`** (PDF original ×30, 8 actifs) | **−9 995,91 $** | **−99,96 %** | **−99,97 %** | 4 893 | 13,41 | 35,83 % | **0,856** | 8 753,14 | 1 959,79 | 4 130,00 | −0,33 | **139** | Solde épuisé le 2026-04-18 (4,09 $) |
| **`V5.2-R1-LEV10`** (Levier ×10, distances prix identiques) | **−9 780,12 $** | **−97,80 %** | **−98,08 %** | 9 995 | 27,38 | 35,82 % | **0,888** | 9 128,29 | 2 801,30 | 5 899,86 | −45,06 | **2** | Actif 365 j (solde final 219,88 $) |
| **`V5.2-R2-EXP`** (Max 3 pos., marge ≤ 15 %, brut ≤ 4×) | **−9 717,01 $** | **−97,17 %** | **−97,76 %** | 2 726 | 7,47 | 36,54 % | **0,887** | 10 211,29 | 1 784,20 | 4 042,33 | −87,88 | **52** | Actif 365 j (solde final 282,99 $) |
| **`V5.2-R3-PROT`** (Lim. jour −3 %, cooldown, halt −15 % DD) | **−1 308,58 $** | **−13,09 %** | **−15,15 %** | 38 | 0,10 | 28,95 % | **0,597** | 371,67 | 84,96 | 180,35 | −3,62 | **1** | **Halt −15 % DD le 2025-11-04** (8 691,42 $) |
| **`V5.2-R4-INST`** (×5, 3 pos., H4 strict, BE +12 bps, halt −12 %) | **−1 067,43 $** | **−10,67 %** | **−11,84 %** | 472 | 1,29 | **39,41 %** | **0,812** | 644,19 | 159,09 | 348,99 | −4,82 | **0** | **Halt −12 % DD** (8 932,57 $) |

### Lecture opérationnelle des métriques de microstructure (`V5.2-ORIG` vs `V5.2-R4-INST`)
- **`V5.2-ORIG` :** 870 entrées marché, 4 023 entrées limite, **10 824** ajustements (reprice), **2 422** annulations, **88** exécutions partielles (plafond de participation volume 5 min), jusqu'à **8 positions simultanées**, levier brut observé jusqu'à **10,46×**, marge verrouillée max **34,71 %**, pire série de pertes consécutives **23 trades**, gain moyen **+33,87 $** vs perte moyenne **−22,09 $**, espérance nette **−2,04 $/trade**.
- **`V5.2-R4-INST` :** 120 entrées marché, 352 entrées limite, 891 reprices, 263 annulations, 2 exécutions partielles, max **3 positions simultanées**, levier brut max **0,61×**, marge verrouillée max **12,08 %**, **0 liquidation**.

---

## 3. Analyse multi-horizons (1 j, 2 j, 1 sem, 2 sem, 1 mois, 3 mois, 6 mois, 1 an)

### 3.1 `V5.2-ORIG` — Évolution cumulée depuis le départ (`2025-11-01`)

| Horizon | Net ($) | Rendement | Max DD | Trades | Trades / j | Win Rate | Profit Factor | Frais ($) | Funding ($) | Liquidations |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **1 jour** | −1 211,44 $ | −12,11 % | −11,79 % | 34 | 34,00 | 29,41 % | 0,624 | 320,27 | +1,34 | 1 |
| **2 jours** | −2 364,52 $ | −23,65 % | −24,64 % | 65 | 32,50 | 27,69 % | 0,562 | 538,92 | +20,91 | 1 |
| **1 semaine** | −2 041,59 $ | −20,42 % | −30,34 % | 325 | 46,43 | 37,23 % | 0,915 | 3 166,16 | +17,78 | 15 |
| **2 semaines** | −4 724,44 $ | −47,24 % | −57,70 % | 660 | 47,14 | 36,67 % | 0,879 | 5 137,86 | +11,85 | 27 |
| **1 mois** | −7 741,67 $ | −77,42 % | −79,14 % | 1 274 | 42,47 | 36,89 % | 0,865 | 7 291,37 | +15,55 | 38 |
| **3 mois** | −9 799,30 $ | −97,99 % | −98,31 % | 2 809 | 31,21 | 36,60 % | 0,856 | 8 581,48 | −0,09 | 77 |
| **6 mois** | −9 995,91 $ | −99,96 % | −99,96 % | 4 893 | 27,18 | 35,83 % | 0,856 | 8 753,14 | −0,33 | 139 |
| **1 an** | −9 995,91 $ | −99,96 % | −99,96 % | 4 893 | 13,41 | 35,83 % | 0,856 | 8 753,14 | −0,33 | 139 |

### 3.2 Distribution sur fenêtres glissantes — `V5.2-ORIG` (169 j actifs avant ruine) vs `V5.2-R1-LEV10` (365 j complets)

| Horizon | `V5.2-ORIG` Fenêtres | `V5.2-ORIG` % positives | `V5.2-ORIG` Médiane | `V5.2-ORIG` Min / Max | `V5.2-R1-LEV10` Fenêtres | `V5.2-R1-LEV10` % positives | `V5.2-R1-LEV10` Médiane | `V5.2-R1-LEV10` Min / Max |
|---|---:|---:|---:|---|---:|---:|---:|---|
| **1 jour** | 151 | 37,1 % | −5,26 % | −31,43 % / **+49,49 %** | 365 | 36,7 % | −1,08 % | −10,22 % / +18,27 % |
| **2 jours** | 76 | 28,9 % | −9,30 % | −40,96 % / **+65,64 %** | 182 | 34,1 % | −2,22 % | −16,05 % / +18,39 % |
| **1 semaine** | 22 | 13,6 % | −28,56 % | −55,27 % / +36,09 % | 52 | 25,0 % | −7,92 % | −26,63 % / +23,55 % |
| **2 semaines** | 11 | **0,0 %** | −47,24 % | −78,75 % / −10,93 % | 26 | 19,2 % | −15,62 % | −40,67 % / +24,15 % |
| **1 mois** | 5 | **0,0 %** | −74,50 % | −82,10 % / −54,95 % | 12 | 8,3 % | −26,23 % | −52,27 % / +1,83 % |
| **3 mois** | 1 | **0,0 %** | −97,94 % | −97,94 % | 4 | **0,0 %** | −58,18 % | −76,57 % / −33,77 % |
| **6 mois** | — | *(compte vidé)* | — | — | 2 | **0,0 %** | −84,23 % | −86,94 % / −81,53 % |
| **1 an** | — | *(compte vidé)* | — | — | 1 | **0,0 %** | −97,72 % | −97,72 % |

---

## 4. Attribution par instrument (`V5.2-ORIG`) et matrice de corrélation (8 actifs)

### 4.1 Détail par cryptoactif (`V5.2-ORIG`)

| Actif | Trades | Net ($) | Win Rate | Frais ($) | Funding ($) | Liquidations | % BE atteint | % TP1 atteint |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **BTC** | 162 | +471,74 $ | 42,59 % | 329,01 | +4,52 | 0 | 56,8 % | 42,6 % |
| **ETH** | 399 | −1 644,66 $ | 35,84 % | 607,01 | +3,02 | 1 | 51,9 % | 35,8 % |
| **SOL** | 498 | +108,31 $ | 37,15 % | 604,73 | −5,12 | 2 | 53,0 % | 37,3 % |
| **XRP** | 460 | −202,01 $ | 36,96 % | 684,50 | −12,30 | 4 | 52,4 % | 37,0 % |
| **ZEC** | 1 000 | +958,41 $ | 36,40 % | 2 243,47 | +8,00 | **38** | 54,5 % | 36,9 % |
| **INJ** | 621 | −1 041,81 $ | 34,94 % | 957,57 | −3,63 | **13** | 52,7 % | 35,3 % |
| **PUMP** | 1 036 | **−5 396,03 $** | 35,14 % | 2 387,51 | −0,82 | **73** | 53,7 % | 35,5 % |
| **HYPE** | 717 | **−3 249,86 $** | 33,61 % | 939,35 | +6,00 | **8** | 50,2 % | 34,0 % |

*Note sur la volatilité altcoins :* le filtre M15 (`range ≥ 0,4 %`) est quasi systématiquement satisfait sur `PUMP`, `ZEC`, `HYPE` et `INJ`, qui concentrent **69 %** des trades et **95 %** des liquidations isolées (132 sur 139) parce que leurs mèches 5 min dépassent régulièrement les 2,3–2,8 % du seuil de liquidation à ×30.

### 4.2 Matrice de corrélation horaire des rendements logarithmiques (1 an, 2025-11 → 2026-10)

| | BTC | ETH | SOL | XRP | ZEC | INJ | PUMP | HYPE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **BTC** | 1,000 | **0,888** | **0,839** | **0,780** | 0,471 | 0,579 | 0,574 | 0,563 |
| **ETH** | **0,888** | 1,000 | **0,855** | **0,786** | 0,475 | 0,609 | 0,585 | 0,558 |
| **SOL** | **0,839** | **0,855** | 1,000 | **0,810** | 0,494 | 0,625 | 0,631 | 0,576 |
| **XRP** | **0,780** | **0,786** | **0,810** | 1,000 | 0,464 | 0,591 | 0,558 | 0,509 |
| **ZEC** | 0,471 | 0,475 | 0,494 | 0,464 | 1,000 | 0,406 | 0,410 | 0,410 |
| **INJ** | 0,579 | 0,609 | 0,625 | 0,591 | 0,406 | 1,000 | 0,512 | 0,455 |
| **PUMP** | 0,574 | 0,585 | 0,631 | 0,558 | 0,410 | 0,512 | 1,000 | 0,519 |
| **HYPE** | 0,563 | 0,558 | 0,576 | 0,509 | 0,410 | 0,455 | 0,519 | 1,000 |

**Conséquence risque :** les 4 majeurs (`BTC`, `ETH`, `SOL`, `XRP`) présentent des corrélations horaires de **0,78 à 0,89**, et même les 4 altcoins restent corrélés entre **0,41 et 0,63**. Ouvrir simultanément 8 positions à ×30 revient donc à exposer le portefeuille à **un seul facteur crypto concentré** avec jusqu'à **10,46× de levier brut**.

---

## 5. Analyses de sensibilité (ambiguïtés A1/A2, stress de coûts, sous-ensembles)

| Scénario de sensibilité | Net ($) | Rendement | Max DD | Trades | Win Rate | Profit Factor | Frais ($) | Liquidations |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `ORIG_COST_1.5X` (spread & slippage ×1,5) | −9 996,44 $ | −99,96 % | −99,97 % | 4 264 | 36,05 % | 0,835 | 7 409,91 | 129 |
| `ORIG_COST_2.5X` (spread & slippage ×2,5) | −9 995,86 $ | −99,96 % | −99,96 % | 3 019 | 35,84 % | 0,764 | 4 870,30 | 93 |
| `ORIG_POI_STRICT_AFTER` (ambiguïté A1) | −9 995,97 $ | −99,96 % | −99,96 % | 4 177 | 35,12 % | 0,784 | 5 803,84 | 131 |
| `ORIG_H4_CLOSE_ONLY` (ambiguïté A2) | −9 995,94 $ | −99,96 % | −99,97 % | 4 635 | 35,62 % | 0,872 | 10 159,24 | 142 |
| `ORIG_BTC_ETH_ONLY` (BTC + ETH seuls) | −7 238,68 $ | −72,39 % | −76,17 % | 1 276 | 36,29 % | 0,897 | 8 012,56 | 3 |
| `ORIG_VANTAGE4_SUBSET` (BTC, ETH, SOL, XRP) | −9 566,96 $ | −95,67 % | −97,68 % | 3 066 | 36,53 % | 0,927 | 14 828,04 | 14 |
| `R4_COST_1.5X` (variante combinée ×1,5) | −1 146,36 $ | −11,46 % | −11,90 % | 389 | 33,93 % | 0,768 | 515,16 | 0 |
| `R4_COST_2.5X` (variante combinée ×2,5) | −1 161,98 $ | −11,62 % | −11,93 % | 321 | 31,78 % | 0,724 | 413,65 | 0 |

---

## 6. Diagnostic structurel des causes de perte

1. **Friction massive par rotation excessive :** la cadence de 10 min sur 8 actifs génère **13 à 47 trades/jour** (~4 900 à ~10 000 trades/an). Sur un stop à 1,17 % de mouvement prix, les commissions + spread + slippage représentent **~10 % à 25 % de la distance de stop sur chaque trade**, cumulées à **8 753 $ de frais** et **6 090 $ de spread/slippage** en `V5.2-ORIG`.
2. **Asymétrie défavorable du Break-Even brut :** plus de **52 %** des positions atteignent +35 % de ROI puis remontent le SL au prix d'entrée. Les retours sur ce BE (entre +35 % et +50 %) clôturent **en perte nette** après frais aller-retour, spread et slippage — alors que le TP partiel coupe déjà la moitié du potentiel sur les rares trades qui dépassent +50 %.
3. **Inadéquation volatilité / levier ×30 :** sur `PUMP`, `ZEC`, `INJ` et `HYPE`, un stop à 1,17 % est inférieur au bruit normal de quelques bougies 5 min, et les mèches rapides franchissent régulièrement le seuil de liquidation isolée (~2,3–2,8 %), causant **139 liquidations** en 5 mois et demi.
4. **Signal brut lui-même négatif ou nul :** même hors commissions et funding, `V5.2-ORIG` perd −1 242 $ et `V5.2-R1-LEV10` perd −607 $ (légèrement positif à +582 $ en `V5.2-R2-EXP` pour 10 211 $ de frais). La réduction du levier et les garde-fous préservent le capital (`R4`), mais ne créent pas d'avantage statistique.

**Recommandation honnête à communiquer à Thybor :** **ne pas déployer Armand V5.2 en réel ni en copie automatique FX Mate** dans son état actuel. Avant toute reprise de recherche sur cette idée, il faudrait (a) clarifier les 6 questions ouvertes du PDF, (b) réduire drastiquement la fréquence / élargir l'horizon des stops au-delà du bruit 5 min et (c) tester toute nouvelle hypothèse par un nouveau protocole pré-enregistré (`EXP-0015+`) avant d'envisager une exécution démo.
