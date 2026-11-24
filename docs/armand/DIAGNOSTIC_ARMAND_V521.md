# Armand V5.2 — pourquoi la stratégie perd : diagnostic mesuré (EXP-0015)

**Date :** 2026-11-25. **Protocole :** `trading-research-library/06_EXPERIMENTS/EXP-0015_armand_diagnostic_ablations.md`, figé avant tout calcul, avec trois corrections techniques datées. **Moteur :** `armand-v5.2.2`. Il reproduit à l'identique la version originale publiée en 5.2.1 : 5 828 trades et solde final de 4,14 $ des deux côtés. **Données :** celles d'EXP-0014, 8 perpétuels USD-M du 2025-11-01 au 2026-10-31. **Résultats :** `docs/armand/results/diagnostic_armand-v5.2.2/` (`diagnostic.json`, `ablations.csv`, `decomposition.csv`, `instruments.csv`, `daily_pct_unite.csv`).

**Nature des chiffres.** Ce sont des simulations historiques. Les ablations, les horizons et les instruments sont **exploratoires** : 27 passages sur une seule année déjà consultée, aucune règle nouvelle n'en est validée.

**Unité.** Sauf mention « composé », les résultats sont exprimés dans une **unité de recherche à taille fixe** : chaque trade engage 4 % de 10 000 $ de marge à ×30, sans capitalisation. Un résultat de « −1 013 % de l'unité » veut dire que la somme des résultats des trades vaut 10,1 fois 10 000 $. Ce n'est pas une perte qu'un compte peut subir ; c'est une mesure qui permet de comparer des variantes sans que la ruine du compte ne fausse tout.

## 1. Réponses
| # | Question | Réponse mesurée |
|---|---|---|
| 1 | Avantage avant frais ? | **Oui, minime et fragile.** Sans coûts, la version originale gagne **+1,27 % de ROI sur marge par trade**, soit **0,042 % de mouvement de prix**, et +424 % de l'unité sur l'année. L'intervalle à 95 % de la moyenne journalière, [+0,011 ; +2,32] point, frôle zéro. **Les coûts moyens valent 4,05 % de ROI par trade, 3,2 fois cet avantage** : ce sont eux qui détruisent le résultat. |
| 2 | Composants utiles ? | **L'entrée sur repli au POI** : sans elle (entrée au marché à chaque contrôle), la perte est multipliée par 5 (−5 257 % au lieu de −1 013 %). **Le TP final** : tout fermer au TP partiel fait pire (−1 414 %). **La règle de direction** : au hasard, on fait pire au coût nominal (−1 653 %), mais l'écart n'est pas démontré sans coûts. |
| 3 | Composants qui causent les pertes ? | **La fréquence et le coût d'exécution**, non le signal : 27 trades par jour, à 0,135 % du notionnel chacun. Retirer le break-even (−744 %) ou le repli sur le momentum M15 (−775 %) réduit la perte, mais ces écarts restent du même ordre que le bruit de chemin (section 3.3) et disparaissent sans coûts. |
| 4 | Différences entre instruments ? | **Pas avant coûts** : aucun instrument n'est significatif seul (t de −0,08 à +1,94, pour 8 tests). **Après coûts, oui** : ZEC, INJ, PUMP et HYPE font **78 % de la perte nette**. La cause est leur fréquence (69 % des trades) et leur spread plus large, pas un signal plus mauvais : sans coûts, ils sont tous positifs. |
| 5 | Le court terme est-il reproductible ? | **Non : sur 1 et 2 jours, il est indiscernable du hasard.** 35,9 % de journées positives, contre 34,5 % avec un sens tiré au hasard. Le meilleur jour (+47,9 %) et la meilleure semaine (+87 %) ont un équivalent dans le placebo (+32 % et +52 %). |
| 6 | Notre implémentation est-elle fidèle ? | **Fidèle au texte là où il est explicite, invérifiable ailleurs.** Dix règles sont ambiguës. Les deux lectures testées pour les plus importantes (A1, A2) donnent le même verdict. Seul l'historique réel de l'agent de Thybor permettra de trancher (`QUESTIONS_THYBOR.md`). |
| 7 | Une optimisation ciblée est-elle justifiée ? | **Non.** Il faudrait diviser les coûts par 3,2, ou multiplier l'avantage par trade d'autant. Même en n'utilisant que des ordres limites des deux côtés (0,04 % aller-retour, sans spread), le coût égalerait l'avantage brut. C'est une autre stratégie qu'il faudrait (moins de trades, objectifs plus éloignés), sur des données jamais vues : un nouveau protocole, pas un réglage. |
| 8 | Poursuivre ou archiver ? | **Archiver la stratégie** (statut « rejeté » maintenu), en conservant le moteur, les modules Telegram et FX Mate et l'outil d'import. **La rouvrir seulement si** l'historique réel de Thybor montre un comportement différent de notre reproduction : une règle mal comprise, pas un réglage. |

## 2. Décomposition des pertes
### 2.1 Comptes composés d'EXP-0014 (5.2.1, 10 000 $ au départ)
| Passage | Trades | Profit brut avant coûts | Pertes brutes avant coûts | Résultat sans coûts de transaction | Commissions | Spread | Glissement | Funding | **Net** | Espérance par trade : sans coûts / nette | Coût moyen par trade |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Originale | 5 828 | +90 276 $ | −81 992 $ | **+8 284 $** | 9 446 $ | 2 844 $ | 5 986 $ | −4 $ | **−9 996 $** | +1,42 / −1,72 $ | 3,14 $ |
| R1 levier ×10 | 9 840 | +77 820 $ | −71 229 $ | **+6 591 $** | 8 410 $ | 2 566 $ | 5 408 $ | −25 $ | **−9 818 $** | +0,67 / −1,00 $ | 1,67 $ |
| R2 exposition | 2 719 | +81 885 $ | −76 151 $ | **+5 734 $** | 9 084 $ | 1 866 $ | 4 221 $ | −81 $ | **−9 518 $** | +2,11 / −3,50 $ | 5,61 $ |
| R3 protections | 64 | +3 812 $ | −4 262 $ | **−450 $** | 495 $ | 121 $ | 261 $ | −2 $ | **−1 330 $** | −7,04 / −20,77 $ | 13,74 $ |
| R4 enveloppe | 438 | +4 817 $ | −4 784 $ | **+32 $** | 593 $ | 146 $ | 320 $ | −5 $ | **−1 031 $** | +0,07 / −2,35 $ | 2,43 $ |

**Lecture.**
- **Avant coûts, la version originale et R1, R2 et R4 gagnent ou sont à l'équilibre**, et seule R3 perd. **Ce sont les coûts qui font tout basculer** : à eux seuls, ils représentent 2,2 fois le résultat brut de l'originale.
- En ROI sur marge, indépendant de la taille du compte, l'originale gagne +1,27 % par trade avant coûts, perd −2,74 % après, et paie 4,01 % de coûts par trade.

### 2.2 Contrôle de double comptage
Le spread et le glissement sont **inclus dans les prix d'exécution** ; les colonnes `spread_cost` et `slippage_cost` du journal ne font que les mesurer. Le contrôle indépendant porte sur 12 102 trades sans TP partiel ni liquidation, sur les cinq passages. Le résultat recalculé à partir des prix et des quantités y égale « net + commissions − funding » **à 0,000001 $ près, sans aucune exception**. **Aucun coût n'est compté deux fois.** Les tableaux additionnent spread et glissement au résultat net pour retrouver le « sans coûts », et ne les soustraient jamais une seconde fois.

## 3. Composant par composant (unité fixe, 9 895 trades en B0)
### 3.1 Résultats
| ID | Composant retiré ou modifié | Coût nominal : net (% de l'unité) | Écart / jour vs B0 [IC 95 %] | Sans coûts : net | Écart / jour vs B0 [IC 95 %] |
|---|---|---|---|---|---|
| B0 | référence | **−1 013** (PF 0,857, réussite 35,9 %) | — | **+424** (PF 1,072) | — |
| B1 | biais H4 supprimé | −899 | +0,31 [−0,78 ; +1,45] | +386 | −0,10 [−1,14 ; +0,97] |
| B2 | repli sur le momentum M15 supprimé | −775 | +0,65 [+0,03 ; +1,27] | +296 | −0,35 [−0,93 ; +0,21] |
| B3 | filtre de range M15 supprimé | −1 013 | 0 | +426 | 0 |
| B4 | POI supprimé (marché à chaque contrôle) | **−5 257** | **−11,63 [−13,37 ; −9,95]** | +226 | −0,54 [−1,97 ; +0,88] |
| B5 | ordres limites supprimés | −1 003 | +0,03 [−0,79 ; +0,86] | +205 | −0,60 [−1,44 ; +0,21] |
| B6 | cadence de 60 min | −830 | +0,50 [−0,26 ; +1,25] | +201 | −0,61 [−1,31 ; +0,09] |
| B7 | stop à −70 % | −923 (688 liquidations) | +0,25 [−0,59 ; +1,06] | +506 | +0,22 [−0,54 ; +1,02] |
| B8 | break-even supprimé | −744 | +0,74 [+0,18 ; +1,31] | +249 | −0,48 [−1,01 ; +0,04] |
| B9 | TP partiel supprimé | −1 030 | −0,05 [−0,51 ; +0,41] | +512 | +0,24 [−0,20 ; +0,67] |
| B10 | tout fermé au TP partiel | **−1 414** | **−1,10 [−1,83 ; −0,36]** | +378 | −0,13 [−0,85 ; +0,61] |
| B11 | direction inversée | −1 688 | −1,85 [−4,00 ; +0,32] | **−50** | −1,30 [−3,42 ; +0,71] |
| B12 | direction au hasard | −1 653 | −1,75 [−3,33 ; −0,22] | **−63** | −1,34 [−2,75 ; +0,10] |
| B13 | bougies ambiguës lues de façon optimiste | −1 265 | −0,69 [−0,89 ; −0,51] | — | — |

### 3.2 Ce que chaque composant fait réellement
- **Biais H4 (B1) :** effet indéterminé. La direction issue du seul momentum M15 donne à peu près le même résultat.
- **Repli sur le momentum M15 (B2) :** il ajoute environ 2 500 trades par an. Au coût nominal, le retirer réduit la perte, mais **sans coûts, il n'apporte rien de mesurable** : c'est un générateur de frais.
- **Filtre de range M15 (B3) :** **il ne bloque jamais rien**, puisque le retirer laisse les mêmes trades. Sur ces 8 cryptos, le range de 16 bougies de 15 minutes dépasse toujours 0,4 %. Ce filtre est sans effet dans la pratique.
- **POI (B4) :** **c'est le composant le plus utile.** Sans repli, on entre au marché à chaque contrôle qui passe les filtres : le nombre de trades double (20 424), l'avantage brut tombe à +0,29 % de ROI par trade et la perte nette est multipliée par 5.
- **Ordres limites (B5) :** les supprimer divise les trades par deux, mais aggrave la perte par trade (−5,27 % de ROI contre −2,85 %), et le net reste le même. Les entrées limites, payées en frais maker, sont les moins chères.
- **Fréquence (B6) :** passer à un contrôle par heure réduit les trades de 20 %, mais son effet est indéterminé.
- **Stop initial (B7) :** à ×30, un stop deux fois plus large tombe au-delà du prix de liquidation des altcoins et provoque **688 liquidations**. Le taux de réussite monte (46,8 %), mais l'effet net reste indéterminé.
- **Break-even (B8) :** il fait sortir à l'entrée, en payant les frais de deux ordres, des trades qui auraient fini par gagner. Au coût nominal, le retirer réduit la perte, mais **sans coûts, il n'est pas significatif**. Son défaut est de payer les frais d'un aller-retour pour un résultat nul.
- **TP partiel (B9) :** sans effet mesurable.
- **TP final (B10) :** le laisser courir jusqu'à +100 % ou +150 % améliore le résultat. **Tout fermer à +50 % fait pire**, au-delà du bruit.
- **Direction (B11, B12) :** sans coûts, la règle gagne +424 % de l'unité, quand l'inverse et le hasard sont à l'équilibre (−50 et −63 %). **La règle porte donc un peu d'information, mais l'écart n'est pas démontré** : l'intervalle frôle zéro sans l'exclure.

### 3.3 Le bruit de chemin, et pourquoi la plupart des effets sont indéterminés
B13 ne change la lecture que de **11 bougies de 5 minutes sur l'année**, celles où le stop et un objectif sont touchés ensemble. Il déplace pourtant le résultat annuel de −252 points. Changer l'issue d'un trade libère ou bloque l'instrument, et toute la suite des trades diverge. **Un écart entre deux variantes du même ordre, environ 0,7 point par jour, ne prouve donc rien**, même quand son intervalle bootstrap exclut zéro : cet intervalle ne tient pas compte de cette divergence.
- **Seuls dépassent nettement ce plancher :** l'entrée au POI (B4), le TP final (B10, de justesse) et la direction au hasard au coût nominal (B12).
- **B2 et B8 restent dans le bruit.**
- Le moteur traite les bougies ambiguës de façon prudente. Comme elles ne sont que 11, cette convention ne change ni le signe ni l'ordre de grandeur des résultats.

## 4. Court terme, recalculé avec le moteur corrigé
### 4.1 Version originale, unité fixe, coût nominal, comparée au placebo B12
| Horizon | Blocs (non chevauchants) | Positifs : B0 / placebo | Meilleur : B0 / placebo | Pire (B0) | Médiane (B0) | DD moyen dans le bloc (B0) | Trades par bloc (B0) |
|---|---|---|---|---|---|---|---|
| 1 jour | 365 | **35,9 % / 34,5 %** | +47,9 % / +32,3 % | −37,1 % | −3,5 % | 6,0 pts | 27 |
| 2 jours | 182 | **30,8 % / 25,3 %** | +54,9 % / +28,0 % | −42,6 % | −6,9 % | 12,0 pts | 54 |
| 5 jours | 73 | 21,9 % / 15,1 % | +73,0 % / +25,2 % | −66,7 % | −14,9 % | 27,5 pts | 136 |
| 1 semaine | 52 | 26,9 % / 13,5 % | +42,0 % / +40,2 % | −86,9 % | −21,2 % | 34,9 pts | 190 |
| 2 semaines | 26 | 19,2 % / 0 % | +64,4 % / −1,1 % | −144,4 % | −33,1 % | 59,6 pts | 380 |
| 1 mois | 12 | 8,3 % / 0 % | +21,6 % / −39,4 % | −183,0 % | −75,8 % | 107,0 pts | 814 |

**Sans coûts**, la même version a 51,0 % de journées positives, 53,8 % de semaines positives et 9 mois positifs sur 12 (médiane mensuelle +41 % de l'unité).

**Compte composé réel (5.2.1)**, sur les 139 jours précédant la ruine : 40,3 % de journées positives, meilleur jour +40,2 %, pire jour −32,8 %, médiane −3,7 %.

**Lecture.**
- Sur un ou deux jours, la stratégie et un tirage au hasard ont **la même proportion de journées gagnantes**, et chacune a ses « jours à +30 % ou plus ». **Un bon jour ne dit rien.**
- À partir d'une semaine, la stratégie fait un peu mieux que le hasard, mais elle reste **perdante 3 semaines sur 4 et 11 mois sur 12** au coût nominal.

### 4.2 Les cinq meilleures semaines (exploratoire)
| Période | Net (unité) | Trades | Réussite | Instruments principaux | BTC sur la période |
|---|---|---|---|---|---|
| 2026-06-04 → 06-10 | +87,1 % | 297 | 43,8 % | ZEC +28,5, SOL +20,3, XRP +11,8 | −4,3 % |
| 2026-01-29 → 02-04 | +61,0 % | 326 | 41,1 % | ZEC +22,5, SOL +22,0, PUMP +18,1 (HYPE −25,1) | **−18,0 %** |
| 2026-08-16 → 08-22 | +54,0 % | 166 | 47,6 % | SOL +17,0, ZEC +11,7, INJ +10,4 | **+22,4 %** |
| 2025-12-03 → 12-09 | +40,2 % | 188 | 41,5 % | ZEC +16,2, HYPE +9,8, SOL +9,4 | +1,6 % |
| 2026-09-13 → 09-19 | +34,6 % | 196 | 41,3 % | INJ +13,1, ETH +7,8, HYPE +7,4 | +5,1 % |

**Lecture.**
- Deux des cinq meilleures semaines coïncident avec un fort mouvement directionnel du marché (BTC −18 %, BTC +22 %), les trois autres non.
- Le taux de réussite monte de 36 % à 41-48 %.
- **Le placebo a lui aussi sa semaine à +52 %** (2026-03-02 → 03-08).
- Aucune condition simple ne permet de prévoir ces semaines à l'avance. Chercher à les isoler après coup serait de l'ajustement sur le passé.

## 5. Les huit cryptomonnaies (B0, unité fixe)
| Instrument | Trades | Gains bruts | Pertes brutes | Coûts | **Net nominal** | **Net sans coûts** | DD max | Semaines positives (nominal / sans coûts) | t journalier (sans coûts) | Part des pertes nettes |
|---|---|---|---|---|---|---|---|---|---|---|
| BTC | 502 | +365 | −357 | 60 | **−53** | −3 | 83 | 43 % / 51 % | −0,08 | 5,2 % |
| ETH | 771 | +564 | −520 | 94 | **−50** | +46 | 57 | 45 % / 58 % | +0,97 | 4,9 % |
| SOL | 927 | +712 | −620 | 126 | **−36** | +98 | 76 | 43 % / 57 % | +1,94 | 3,6 % |
| XRP | 851 | +633 | −591 | 119 | **−80** | +34 | 111 | 43 % / 53 % | +0,69 | 7,9 % |
| ZEC | 1 884 | +1 421 | −1 314 | 301 | **−195** | +111 | 252 | 28 % / 58 % | +1,38 | 19,2 % |
| INJ | 1 454 | +640 | −629 | 148 | **−135** | +12 | 166 | 32 % / 45 % | +0,25 | 13,3 % |
| PUMP | 2 198 | +1 182 | −1 084 | 327 | **−230** | +104 | 234 | 23 % / 49 % | +1,70 | 22,7 % |
| HYPE | 1 308 | +904 | −897 | 242 | **−234** | +22 | 236 | 30 % / 51 % | +0,38 | 23,1 % |

Valeurs en % de l'unité. Les gains et les pertes bruts sont avant coûts de transaction, au coût nominal.

**Lecture.**
- **Les quatre altcoins font 78 % de la perte nette.** Ils concentrent 69 % des trades, parce que leur volatilité active toujours les filtres, et leurs coûts par trade sont plus élevés.
- **Sans coûts, ces mêmes altcoins sont positifs, et aucun instrument n'est significatif seul** (le meilleur t vaut 1,94 pour SOL, sur 8 tests).
- Choisir aujourd'hui « SOL, ETH, ZEC » parce qu'ils sont les meilleurs sans coûts serait une **sélection après coup, donc exploratoire** : ce choix ne vaut rien sans données nouvelles.

## 6. Ce qui reste ouvert
- **Fidélité au PDF :** voir `QUESTIONS_THYBOR.md` (dix questions) et l'outil `quant/scripts/armand_import_thybor.py`, qui rapproche l'historique réel de l'agent de notre reproduction, sans aucun identifiant.
- **Coûts :** ce sont des hypothèses Binance. Les coûts réels de la plateforme de Thybor (MoonX) sont inconnus. Ils décident de tout : l'avantage brut ne vaut que 0,042 % de prix par trade.
- **Contamination :** cette année de données est désormais consultée pour BTC et ETH (voir EXP-0014). Toute nouvelle idée tirée de ce diagnostic devra être testée sur une autre période.
