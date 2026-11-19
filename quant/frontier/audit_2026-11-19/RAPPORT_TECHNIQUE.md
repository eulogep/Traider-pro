# AI Trader Optimizer — audit des performances et de l'état d'avancement (2026-11-19)

**Nature des chiffres.** Tout ce qui suit est **simulé** : Strategy Tester de MetaTrader 5, ou laboratoire Python Frontier. Aucun chiffre ne vient d'un compte, démo ou réel, et aucun n'est une promesse de gain.

**Ce qui a été fait.** Rien n'a été optimisé de nouveau et aucun historique n'a été modifié. Les seuls calculs sont des relectures et des agrégats des résultats enregistrés, plus le rejeu à l'identique de 22 configurations déjà mesurées, pour retrouver leurs trades.

## 0. Méthode et sources
| Source | Contenu | Utilisé pour |
|---|---|---|
| `quant/frontier/registry/trials.jsonl` | registre chaîné de 1 532 essais (3 067 entrées, chaîne vérifiée le 2026-11-19) | totaux aux coûts nominal, stressé et sévère, trades, taux de réussite, profit factor, années |
| `quant/data/frontier/results/<jeu>/dev/<essai>.parquet` | série journalière au coût stressé de chaque essai, empreinte vérifiée à la lecture | durées, drawdowns, fenêtres, chronologies |
| `quant/frontier/reports/*criblage*.json`, `*tendance*.json` | jugement de chaque essai selon les critères D1 à D8 du protocole d'origine | critères réussis et échoués |
| Rejeu de 22 configurations avec le code de leur commit (`audit_trades.py`) | 27 319 trades ; **les 22 séries reproduites sont identiques à leur empreinte enregistrée** | gain et perte moyens, séries de pertes, concentration des gains |
| Rapports du Strategy Tester (copie principale et worktrees v0.2 et v0.3), lus transaction par transaction avec le lecteur du projet | 41 rapports analysés, 420 inventoriés | ATO Gold, S1 à S3, H1 et H3, robots commerciaux |
| `mt5/results/external/grid_selection.jsonl`, `validation.jsonl` | résumés rapprochés des 208 réglages commerciaux | tous les réglages des robots de Thybor |
| Courbes d'équité horaires du Pilot (`mt5/results/gold/pilot_*_equity.csv`) | équité positions ouvertes comprises | pertes latentes |

**Unités, sans capital inventé :**
- **Laboratoire Frontier : % du capital initial, non composé.**
  - Familles intrajournalières : 0,5 % du capital risqué par trade au stop. Un « R » = la perte prévue d'un trade, soit 0,5 % du capital.
  - Suivi de tendance sur le change : 10 % de volatilité visée par paire.
- **Strategy Tester : dollars**, pour un dépôt de 10 000 $ fixé par chaque rapport.

**Niveaux de coûts :**
- **nominal** (or : spread minimal de la minute, optimiste) ;
- **stressé** (or : spread × 2,5 plus 0,05 $ de glissement ; crypto : spread modélisé × 1,5) : c'est lui qui décide ;
- **sévère** (spread × 4 et glissement de 0,30 $ pour l'or, × 3 pour la crypto).
- **« Avant coûts » : non calculable.** Aucun essai n'a été mesuré sans coûts.

**Configuration, famille, essai.**
- Une *configuration* est un jeu de paramètres d'une *famille* de stratégies, mesuré sur un *jeu de données*. Chaque mesure enregistrée est un *essai*.
- Les 378 essais « portefeuille » réutilisent les mêmes configurations que l'or, le BTC et l'ETH : **ce ne sont pas des preuves indépendantes.**
- Les variantes d'une même famille sont fortement corrélées entre elles.

Tous les exports sont dans ce dossier (section 13).

## 1. Réponse courte
1. **Sur 1 532 essais, 296 sont positifs au coût stressé**, dont 70 du portefeuille, qui ne sont pas indépendants. **Aucun ne satisfait les huit critères du protocole.** Sur 1 154 configurations à un seul actif, 226 sont positives.
2. **Les gains existent, mais ils sont faibles, instables ou concentrés.**
   - Le meilleur résultat en pourcentage, une cassure du range d'ouverture sur l'ETH, fait +73,9 % en 4,6 ans au coût stressé.
   - Pour cela, il gagne un trade sur cinq, subit un drawdown de 39 points, perd −124 % au coût sévère, et sans ses 5 meilleurs trades il perdrait 41 R.
3. **Les gains de court terme ne prédisent pas le long terme.**
   - 271 des 345 configurations perdantes sur l'or ont connu au moins une fenêtre de 3 mois à plus de +2 %.
   - Une cassure du range d'ouverture sur le BTC était à +50 % après 18 mois, puis à −65 % trois ans plus tard.
4. **Les robots commerciaux ont gagné presque tout le temps, puis tout perdu.** Les 196 réglages testés de Gold Grid V3.70 et X V4.1 sont tous positifs en 2023 et 2024. Le réglage choisi passe de 10 000 $ à 67 939 $ le 23 juillet 2026, puis le compte est liquidé le 30 juillet : 3 010 $ à la fin.
5. **Le robot : un cadre technique solide, mais sans stratégie à lui confier.**
   - ATO Gold Pilot 0.3.1 est **testé techniquement**, mais aucune session démo n'est observée à ce jour.
   - ATO Frontier 0.1.0 est **en développement** : il compile, mais n'a jamais tourné dans le Strategy Tester.
   - **Rien n'est éligible au réel.**

## 2. Bilan global des expériences Frontier
### 2.1 Par marché
| Marché | Période DEV | Essais | Positifs coût nominal | Positifs coût stressé | Positifs coût sévère | Meilleur net stressé | Net médian | Meilleur t | Candidats |
|---|---|---|---|---|---|---|---|---|---|
| Or (XAUUSD) | 2020-01 → 2024-12 | 382 | 190 (49,7 %) | **37 (9,7 %)** | 4 | +22,3 % | −13,7 % | 2,20 | 0 |
| BTC | 2017-08 → 2022-03 | 382 | 138 | 98 (25,7 %) | 16 | +30,8 % | −16,3 % | 2,67 | 0 |
| ETH | 2017-08 → 2022-03 | 382 | 131 | 88 (23,0 %) | 17 | +73,9 % | −19,8 % | 2,52 | 0 |
| Change, 7 paires (cours BCE, indicatifs) | 1999-01 → 2012-12 | 8 | 4 | 3 | 1 | +22,4 % | −7,2 % | 0,93 | 0 |
| Portefeuille or + BTC + ETH (non indépendant) | 2017-08 → 2024-12 | 378 | 118 | 70 | 8 | +31,5 % | −31,8 % | 2,30 | 0 |

**Les 37 positives de l'or sont vérifiées** dans le registre :
- 13 cassures du range d'ouverture ;
- 11 bandes de bruit à stop fixe ;
- 5 momentums Asie → Londres ;
- 4 balayages de fin de New York ;
- 4 retours à la moyenne Bollinger.

Les 4 essais ajoutés depuis le criblage n° 1 (bande de bruit fidèle) sont tous négatifs.

### 2.2 Par famille
Le tableau complet, avec les causes principales de rejet, est dans `global_by_market_family.csv` (56 lignes). Les familles se rangent en trois groupes :

| Résultat | Familles |
|---|---|
| **Positives presque partout au coût stressé, sans significativité** | bande de bruit à stop fixe (35 sur 36 sur trois actifs) ; balayage de fin de New York sur la crypto (52 sur 64 pour le BTC, 42 sur 64 pour l'ETH) |
| **Mélangées : quelques configurations très positives, la médiane très négative** | cassure du range d'ouverture : médiane −26,5 % pour l'or, −101,9 % pour le BTC, −74,0 % pour l'ETH ; momentum Asie → Londres ; Bollinger |
| **Négatives partout, sur les trois actifs** | balayage du range asiatique par Londres (RL-0001), balayage des extrêmes de la veille, momentum de fin de séance, fenêtres horaires fixes, RSI(2) sur l'or, bande de bruit fidèle à la publication sur l'or et le BTC |

### 2.3 Pourquoi les 296 essais positifs n'ont pas été retenus
Les comptes viennent de `rejection_reasons.csv`, critères du protocole d'origine :

| Critère échoué | Essais positifs concernés | Sens |
|---|---|---|
| D2, significativité (t ≥ 2,5 et Sharpe déflaté ≥ 0,90) | **296 / 296** | le gain observé est compatible avec le hasard, vu le nombre d'essais |
| D5, réglage isolé | 272 | les réglages voisins ne tiennent pas |
| D7, perd au coût sévère | **250** | le gain disparaît si l'exécution est un peu plus chère |
| D6, échec du walk-forward | 213 | choisir le meilleur réglage année après année ne rapporte rien |
| D3, instable dans le temps | 206 | gagne sur une partie de la période seulement |
| D8, drawdown > 12 % ou pire jour < −3 % | 97 | risque trop élevé |
| D4, pas mieux que le hasard ou la dérive | 41 | |

**Seuls 8 essais positifs n'échouent qu'à la significativité.** L'audit indépendant du 2026-11-12 a montré que ce critère, tel qu'il est calculé, est quasiment infranchissable. Sa correction (écart n° 2) attend la décision du propriétaire. Même corrigé, le meilleur Sharpe déflaté serait de 0,33 pour un seuil de 0,90.

## 3. Combien les meilleures configurations ont-elles gagné ?
Valeurs au coût stressé, % du capital initial non composé, sur la période DEV du jeu. Les statistiques par trade viennent du rejeu à l'identique (`trade_statistics.csv`).

| Configuration | Période | Net stressé | Net nominal / sévère | Trades | Réussite | Gain moyen / perte moyenne (R) | Espérance par trade (R) | Profit factor | DD max (points) | Pire série de pertes | Part du gain due aux 5 meilleurs trades | Critères échoués |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ETH, cassure du range d'ouverture, Londres, range 15 min, sortie 13:30 NY (`d9deabff`) | 2017-08 → 2022-03 | **+73,9 %** | +133,4 % / −124,3 % | 1 661 | 22,2 % | +3,86 / −0,99 | +0,089 | 1,12 | 39,0 | 25 trades (−25 R) | **128 %** : sans eux, −41 R | D2, D3, D5, D6, D7, D8 |
| BTC, balayage fin de New York, confirmation (`53e9d714`) | idem | +30,8 % | +44,1 % / −2,8 % | 1 269 | 49,3 % | +0,84 / −0,73 | +0,049 | 1,13 | 15,5 | 13 (−11,3 R) | 78 % | D2, D3, D5, D6, D7, D8 |
| ETH, balayage fin de New York, confirmation (`b1e3afc7`) | idem | +27,0 % | — / +9,8 % | 1 294 | 53,6 % | +0,47 / −0,45 | +0,042 | — | 3,8 | 8 (−2,9 R) | **9 %** | D2, D5 |
| BTC, Bollinger 15 min, tendance 200 (`c3088596`) | idem | +22,7 % | — / −2,5 % | 2 191 | 69,5 % | +0,23 / −0,45 | +0,021 | — | 5,4 | 5 (−3,3 R) | 26 % | D2, D5, D6, D7 |
| Or, cassure du range d'ouverture, COMEX, objectif 2 R (`66d4ad23`) | 2020-01 → 2024-12 | +22,3 % | +41,5 % / −38,0 % | 1 210 | 43,1 % | +1,14 / −0,80 | +0,037 | 1,08 | 14,0 | 12 (−11,5 R) | 22 % | D2, D5, D6, D7, D8 |
| Portefeuille, bande de bruit, Londres (`f6fe7dc5`) | 2017-08 → 2024-12 | +31,5 % | +40,6 % / +6,8 % | 2 515 | 47,2 % | — | — | 1,15 | 14,7 | — | — | D2, D3, D8 |
| Or, momentum Asie → Londres (`a9067ccd`) | 2020-01 → 2024-12 | +13,3 % | +15,3 % / +8,2 % | 417 | 50,1 % | +0,54 / −0,41 | +0,064 | — | 5,0 | 8 (−3,9 R) | 43 % | D2, D5 |
| Change, tendance 12 mois, révision mensuelle (`d39740bc`) | 1999-01 → 2012-12 | +22,4 % | +29,5 % / +0,9 % | 109 changements | — | — | — | — | 18,3 | — | — | D2, D3, D5, D6, D8 |

« — » : donnée non disponible pour cette configuration (pas rejouée, ou famille sans trades individuels).

**Lecture :**
- **Ce que vaut un point.** À 0,5 % de risque par trade, +73,9 % correspond à 147,8 R gagnés en 1 661 trades : 0,089 R par trade, soit 0,04 % du capital.
- **Le coût d'exécution est du même ordre que le gain.** Il vaut 0,072 R par trade pour la cassure ETH, contre une espérance de 0,089 R. Au coût sévère, tout s'inverse.
- **Les gains sont concentrés :**
  - pour les cassures ETH, 5 trades sur 1 661 font plus que tout le gain ;
  - pour les balayages BTC, 5 trades font 78 à 87 % du gain ;
  - seuls le balayage ETH (`b1e3afc7`, 9 %) et Bollinger BTC (26 %) ont des gains répartis.

## 4. Durées : courts termes et longs termes
Fenêtres **non chevauchantes** (indépendantes en première approximation) et **glissantes** (corrélées : à ne pas compter comme des observations indépendantes), pour 50 configurations : `rolling_performance.csv`. Chronologies trimestrielles : `chronology_quarterly.json`.

### 4.1 Des stratégies qui gagnent à court terme et perdent à long terme
| Jeu | Configurations perdantes sur toute la période | …dont au moins un mois positif | …dont une fenêtre de 3 mois > +2 % | …dont une fenêtre de 3 mois > +5 % | Positives sur la 1ʳᵉ moitié, perdantes au total |
|---|---|---|---|---|---|
| Or | 345 | 345 | 271 | 165 | 29 |
| BTC | 284 | 284 | 248 | 144 | 39 |
| ETH | 294 | 294 | 232 | 130 | 28 |

**Exemple : BTC, cassure du range d'ouverture à Londres, range 30 min, stop au milieu (`d532f09b`).** Gain cumulé, % du capital :

| fin 2017 | T1 2018 | T1 2019 | T3 2019 | fin 2020 | T3 2021 | fin 2021 | T1 2022 |
|---|---|---|---|---|---|---|---|
| +14,9 | +28,6 | **+50,3** | +25,7 | −2,0 | −10,6 | −35,2 | **−65,0** |

Une personne qui l'aurait jugée sur ses 18 premiers mois l'aurait crue excellente. Elle a fini à −65 % (−194 % au coût sévère) avec un drawdown de 129 points. Les deux configurations voisines (`f204927b`, `fb76411f`) ont atteint +63 % et +62 % sur un trimestre, et finissent à −91 % et −75 %.

**Exemple inverse : la cassure ETH (`d9deabff`)** était à −8,7 % fin 2018. Elle passe à +48,5 % au seul T4 2019, puis à +74,2 % au T1 2020. Deux trimestres font tout le résultat.

### 4.2 Régularité des meilleures configurations, en fenêtres non chevauchantes
Les moyennes et les extrêmes de chaque horizon sont dans `rolling_performance.csv` (colonnes `pct_positive_of_active`, `best_pct`, `worst_pct`).

| Configuration | Mois positifs | Semaines perdantes consécutives au plus | Meilleure et pire fenêtre de 21 jours | Plus longue période sous un ancien sommet |
|---|---|---|---|---|
| ETH balayage `b1e3afc7` | 66,1 % | 7 | +3,6 / −2,7 % | 209 jours (depuis le 2017-12-24) |
| Portefeuille, momentum Asie → Londres `9b955267` | 66,7 % | 8 | +2,7 / −1,7 % | **1 013 jours** (depuis le 2021-02-24) |
| BTC Bollinger `c3088596` | 64,3 % | 7 | +4,1 / −2,7 % | 325 jours (depuis le 2020-02-11, puis rattrapé) |
| Or, momentum Asie → Londres `a9067ccd` | 50,0 % | 5 | +3,4 / −2,3 % | **1 120 jours** (depuis le 2021-09-17) |
| ETH cassure `d9deabff` | 42,9 % | 7 | **+30,1 / −10,5 %** | 301 jours (depuis le 2021-06-03) |

Même les configurations les plus régulières passent **près de trois ans sans dépasser leur ancien sommet** (momentum Asie → Londres), et perdent 4 mois sur 10.

**Meilleur et pire bloc de 2 jours, toutes configurations détaillées : +34,8 % et −1,5 % du capital.** Le +34,8 % vient d'un seul trade de la cassure ETH (+51,5 R). C'est le plus fort gain sur deux jours de toutes nos données ; il est **sans rapport avec un « ×60 »**.

## 5. Ce qu'on appelle une perte, avec nos données
| Notion | Définition | Exemple tiré de nos données |
|---|---|---|
| Perte sur une opération | un trade fermé en négatif | cassure ETH : 1 292 trades perdants sur 1 661, perte moyenne −0,99 R, soit −0,49 % du capital |
| Perte cumulée | sur une période, les pertes dépassent les gains | Pilot 2023 : 6 mois perdants sur les 7 où il a tradé |
| Perte latente | position ouverte en négatif, pas encore fermée | Pilot : jusqu'à −47,73 $ en 2026 (équité horaire) ; Gold Grid V3.70 : 95,75 % d'équité perdue en 2026 avant la liquidation |
| Drawdown | baisse depuis le plus haut précédent | cassure ETH : 39 points ; Pilot 2023 : 9,72 % de l'équité |
| Résultat final négatif | capital final < capital initial | Pilot 2023 : 9 194,84 $ pour 10 000 $ ; Gold EA (lot 0,1, multiplicateur 1, 90 %) : 131,86 $ |
| Positif mais non validé | gagne en simulation, échoue à un critère de robustesse | les 296 essais de la section 2.3 |

**Une stratégie perdait-elle tout son capital ?**
- **Dans le laboratoire Frontier, la taille ne diminue jamais** : chaque trade risque 0,5 % du capital *initial*.
- **199 configurations finissent à −100 % ou pire** en cumul, jusqu'à −406 % (RSI(2) en portefeuille, 65 278 trades). Sur un vrai compte, elles auraient vidé le capital, ou été arrêtées avant par une limite de drawdown.
- **Dans le Strategy Tester,** 4 réglages commerciaux sont **liquidés par le courtier**, avec 8 à 16 clôtures en stop-out (section 8).
- **Aucune version d'ATO Gold n'a perdu plus de 9,9 % de son équité.** Son budget de drawdown de 10 % l'a arrêtée avant.

**Cause du rejet, pour les configurations importantes :**

| Configuration | Cause principale |
|---|---|
| Cassure du range d'ouverture (tous actifs) | coûts excessifs, gain concentré sur quelques trades, médiane très négative |
| Balayage fin de New York, or | coûts : 52 positives sur 64 au nominal, 4 au stressé |
| Balayage fin de New York, crypto | insuffisance de preuve (t < 2,5, famille indiscernable du hasard) ; perd au coût sévère dans 58 à 61 cas sur 64 |
| Momentum Asie → Londres, or | insuffisance de preuve, réglage isolé |
| Bande de bruit à stop fixe | insuffisance de preuve ; la règle publiée ne la confirme pas |
| Bollinger BTC | perd au coût sévère, réglage isolé |
| Change, tendance | gain faible pour le risque (1,6 % par an pour 18 points de drawdown) |
| ATO Gold, S1, S2, S3, H1, H3 | pertes effectives ou années alternées (section 6) |
| Robots commerciaux | liquidation, exposition non bornée (section 8) |

## 6. Or (XAUUSD) en détail
### 6.1 Selon le coût
| | Coût nominal | Coût stressé | Coût sévère |
|---|---|---|---|
| Configurations positives | 190 / 382 (49,7 %) | 37 / 382 (9,7 %) | 4 / 382 (1,0 %) |

Au coût optimiste, une configuration sur deux gagne, comme à pile ou face. **C'est le coût d'exécution, pas l'absence de signal, qui fait basculer presque tout.**

### 6.2 Les dix meilleurs nets, les dix plus faibles drawdowns, les meilleurs rendements ajustés du risque
Les trois listes complètes sont dans `performance_summary.csv`. Points saillants :
- **Meilleurs nets :** les 5 premiers sont des cassures du range d'ouverture du COMEX, de +16 à +22 % en 5 ans, toutes négatives au coût sévère (−35 à −50 %). Viennent ensuite le momentum Asie → Londres (+13,3 %, sévère +8,2 %) et la bande de bruit (+13,1 %).
- **Plus faibles drawdowns** (au moins 150 trades) : de 1,9 à 3,8 points, mais **7 des 10 sont négatives**. Seules la bande de bruit `2d922575` (+7,2 %, drawdown 2,5), le momentum `96d450cd` (+2,3 %) et Bollinger `02ddfe58` (+1,7 %) sont positives.
- **Meilleur Sharpe annualisé :** momentum Asie → Londres `a27fa3c4`, 0,96, et `a9067ccd`, 0,93 ; puis la bande de bruit, 0,64. Pour comparer : sur 378 essais, la chance seule donnerait un maximum d'environ 1,3 (variance théorique) à 3,1 (variance observée).

### 6.3 Momentum Asie → Londres (`a9067ccd`)
| | |
|---|---|
| Règle | si l'or a bougé de plus de 0,25 ATR depuis la clôture de la veille à 03:00 New York, suivre ce sens jusqu'à 13:30 |
| Trades | 417 (7,1 par mois), réussite 50,1 % |
| Gain et perte moyens | +0,54 R / −0,41 R ; espérance +0,064 R |
| Pire série | 8 pertes (−3,9 R) |
| Par année | +4,7 ; +3,7 ; +0,7 ; −0,8 ; +5,1 % |
| Chronologie | +9,0 % mi-2021, **plateau de 3 ans** (+6,5 à +9,3 %), puis +13,3 % fin 2024 |
| Pourquoi pas retenue | t = 2,20, réglages voisins faibles ; positive aussi en portefeuille, mais rien de significatif sur la crypto seule |

### 6.4 Balayage de fin de New York (idée d'EXP-0008, RL-0002)
- **Sur l'or :** 64 variantes. 52 positives au coût nominal, **4 au coût stressé**, aucune au coût sévère ; meilleur t = 0,17. L'effet brut est réel mais plus petit que le coût du spread à cette heure.
- **Sur la crypto :** voir la section 7.
- **EXP-0008 reste « proposée », non lancée.**

### 6.5 S1 et S3 (v0.2), relus dans les rapports MT5
| Essai | Net | Trades | Réussite | Profit factor | DD équité | Mois positifs |
|---|---|---|---|---|---|---|
| S1 achat pendant l'Asie, 2020 | +123,90 $ | 235 | 50,2 % | 1,05 | 3,50 % | 5 / 12 |
| S1, 2021 | +177,88 $ | 251 | 51,0 % | 1,06 | 3,21 % | 8 / 12 |
| S1, 2022 | **−593,36 $** | 247 | 44,5 % | 0,79 | 9,19 % | **2 / 12** |
| S1, 2023 | +163,53 $ | 245 | 50,2 % | 1,06 | 6,29 % | 9 / 12 |
| S1, 2024 | +655,68 $ | 249 | 53,8 % | 1,24 | 2,73 % | 7 / 12 |
| S2 repli dans la tendance, 2023 / 2024 | +600,53 $ / **−913,43 $** | 269 / 258 | 63,2 / 59,7 % | 1,21 / 0,71 | 4,13 / 9,63 % | 7 / 4 sur 12 |
| S3 cassure du range asiatique, 2023 / 2024 | −59,14 $ / +187,73 $ | 183 / 187 | 43,2 / 46,5 % | 0,99 / 1,04 | 9,57 / 6,41 % | 5 / 6 sur 12 |

**S1 gagne 4 années sur 5 mais ne fait pas mieux que la simple hausse de l'or** (EXP-0001). L'année 2022, où l'or n'a pas monté, efface 3 ans de gains.

### 6.6 Les versions ATO Gold, sur des périodes courtes
| Essai | Net de l'année | Semaines positives | Mois positifs | Meilleur mois | Pire mois |
|---|---|---|---|---|---|
| ATO Gold 0.1.1 et Pilot 0.3.1, 2023 (résultats identiques) | **−805,16 $** | 8 / 29 | 1 / 7 | +236,72 $ (mars) | −349,50 $ (avril) |
| idem, 2024 | **−379,82 $** | 26 / 53 | 5 / 12 | +296,69 $ (avril) | −297,90 $ (février) |
| Pilot 0.3.0, répétition en ticks réels, 2025 | +635,68 $ | 19 / 35 | 5 / 8 | +380,70 $ | −149,26 $ |
| idem, 2026 jusqu'à octobre | +346,51 $ | 20 / 39 | 7 / 10 | +313,52 $ | −428,55 $ |

- **Oui, il y a eu des périodes courtes positives malgré des années négatives.** En 2024, 26 semaines sur 53 et 5 mois sur 12 ont été positifs.
- **En 2023, le robot n'a tradé que 7 mois :** le budget de drawdown de 10 % a bloqué les entrées après une plus longue baisse de 205 jours ouvrés.
- **2025 et 2026 sont positifs, mais ces périodes n'étaient pas vierges** pour le chercheur, et il n'existe pas de période de validation indépendante.
- Les répétitions en ticks réels utilisent une version technique (0.3.0) dont la stratégie est identique.

## 7. BTC, ETH, change et portefeuille
| Piste | Positives au coût nominal / stressé / sévère | Meilleur net stressé | Meilleur t | Verdict |
|---|---|---|---|---|
| Bollinger, BTC | 11 / 8 / 0 sur 48 | +22,7 % (`c3088596`, 70 % de réussite, gain moyen 0,23 R, perte moyenne 0,45 R) | 2,67 | rejeté : perd au coût sévère, réglage isolé |
| Balayage fin de New York, BTC | 58 / 52 / 3 sur 64 | +30,8 % | 1,86 | rejeté : 78 à 87 % du gain sur 5 trades |
| Balayage fin de New York, ETH | 53 / 42 / 6 sur 64 | +27,3 % ; `b1e3afc7` : +27,0 %, 6 années positives sur 6, drawdown 3,8, gain réparti | 2,52 | rejeté : seule configuration au-dessus de 2,5, famille indiscernable du hasard (p = 0,29), voisins à 67 % |
| Momentum (Asie → Londres, Londres → New York) | 6 à 4 positives sur 16 et 8 | +14,7 % | 1,78 | rejeté |
| Bande de bruit à stop fixe | 12 / 12 / 11 (BTC), 12 / 12 / 6 (ETH) | +34,8 % | 2,29 | inconclusif, puis **déclassé** : la règle publiée (EXP-0012) ne la confirme pas |
| Change, tendance (cours BCE indicatifs, sans portage) | 4 / 3 / 1 sur 8 | +22,4 % en 14 ans | 0,93 | rejeté |
| Portefeuille à réglage unique | 118 / 70 / 8 sur 378 | +31,5 % | 2,30 | inconclusif, **mesure à refaire** (audit, constat 5) |

**Les coûts crypto et change sont modélisés, pas observés.** Les cours de la BCE ne sont pas des prix exécutables.

## 8. Robots commerciaux de Thybor
| Robot, réglage, période | Net | Trades | Réussite | Profit factor | Gain moyen / perte moyenne | Plus forte perte | DD équité (MT5) | Lots max par ordre | Stop-out |
|---|---|---|---|---|---|---|---|---|---|
| Gold Grid V3.70, 3/0, 2023 | +7 544,50 $ | 356 | 80,1 % | 4,59 | +33,85 / −29,60 $ | −155,10 $ | 10,42 % | 0,28 | non |
| Gold Grid V3.70, 3/0, 2024 | +16 376,25 $ | 494 | 77,9 % | 3,74 | +58,09 / −55,45 $ | −376,66 $ | 20,54 % | 0,44 | non |
| Gold Grid V3.70, **4/0**, 2025 | **+53 516,87 $** | 574 | 81,2 % | 5,79 | +138,85 / −103,56 $ | −975,84 $ | 24,05 % | 1,24 | non |
| Gold Grid V3.70, **4/0**, 2026-01 → 10 | **−6 990,16 $** | 309 | **82,2 %** | 0,92 | +306,84 / **−1 544,13 $** | **−10 402,64 $** | **95,75 %** | 1,43 | **8 clôtures, le 2026-07-30** |
| Gold Grid X V4.1, 3/0, 2023 / 2024 | +10 384,38 / +18 762,20 $ | 365 / 484 | 79,5 % | 5,75 / 4,21 | | −116 / −407 $ | 9,19 / 20,17 % | 0,34 / 0,48 | non |
| Gold Grid X V4.1, 4/0, 2025 | +81 269,85 $ | 586 | 82,4 % | 6,41 | | −745,92 $ | 17,92 % | 1,78 | non |
| Gold Grid X V4.1, 4/0, 2026-01 → 10 | **−6 140,96 $** | 339 | 82,3 % | 0,93 | | **−11 428,25 $** | **95,08 %** | 1,58 | **8, le 2026-07-30** |
| Gold EA (commercial), 8 réglages, 2024 | **−4 042 à −9 868 $ : les 8 perdent** | 58 à 2 242 | 64 à 82 % | 0,19 à 0,87 | +9 à +46 / −45 à −433 $ | jusqu'à −2 914 $ | 78 à 99 % | 0,10 à 1,35 | **2 réglages liquidés** (2024-01-08, 2024-08-12) |

**Sur tous les réglages testés :**
- Gold Grid V3.70 et X V4.1 sont positifs dans 196 cas sur 196 en 2023 et 2024. Médianes : +7 545 $ et +16 376 $ pour V3.70 ; +10 384 $ et +18 762 $ pour X V4.1.
- L'audit de comportement signale dans 208 cas sur 208 l'empilement de positions et la moyenne à la baisse (`commercial_robots_all_configs.csv`).

**Chronologie de 2026 (V3.70, réglage 4/0, 10 000 $ au départ) :**
- 67 939 $ le 23 juillet ;
- 8 clôtures forcées par le courtier le 30 juillet, dont trois de −10 349, −9 518 et −9 036 $ ;
- 3 010 $ à la fin d'octobre.

X V4.1 suit le même chemin : 75 241 $, puis 3 859 $.

**Comment gagner 82 % de ses trades et finir en perte.**
- Un robot à grille ferme vite ses petites positions gagnantes : environ +300 $ en moyenne en 2026.
- Il garde ses positions perdantes et en ajoute à mesure que le prix s'éloigne.
- Le jour où le prix ne revient pas, la perte d'un seul paquet de positions (−10 400 $) efface des centaines de petits gains.
- Le taux de réussite mesure la fréquence des gains, pas leur taille.

## 9. Le scénario « 50 € → 3 000 € en deux jours »
**N'a jamais existé**, comme l'a confirmé le propriétaire le 2026-11-19.
- Sur les 420 rapports du Strategy Tester du projet, **415 démarrent avec 10 000 $ et 5 avec 100 $.** Ces 5 derniers sont des tests du lot minimal, au résultat nul.
- Aucun document, rapport ni journal ne le mentionne, hormis notre journal de mission, qui le notait déjà comme non vérifié.
- **Le plus fort gain sur deux jours de toutes nos données est de +34,8 % du capital**, sur un seul trade et dans une configuration rejetée.

## 10. Classements descriptifs
Ces classements décrivent le passé simulé. **Ce ne sont pas des conseils, et aucune configuration n'est éligible à un compte.** Fichier complet, 10 lignes par classement : `strategies_ranking.csv`. Filtre : au moins 150 trades, et toutes les configurations du change.

| Classement | 1ʳᵉ | 2ᵉ | 3ᵉ | Ce qui empêche l'usage |
|---|---|---|---|---|
| A, plus profitable par an | ETH, cassure Londres `d9deabff` : +16,0 %/an | ETH, cassure `af4b150d` : +15,0 %/an | ETH, cassure `26a3bf0d` : +9,5 %/an | −124 % au coût sévère, gain dû à 5 trades, DD 39 |
| B, drawdown le plus faible (net > 0) | ETH, Bollinger `770010f4` : DD 1,4 | Portefeuille, Bollinger `60f618aa` : 1,8 | Portefeuille, Bollinger `fc40a945` : 2,1 | gains minuscules (0,1 à 0,7 %/an), négatifs au coût sévère |
| C, mois les plus régulièrement positifs | Portefeuille, momentum Asie → Londres `9b955267` : 66,7 % | ETH, balayage `b1e3afc7` : 66,1 % | BTC, Bollinger `c3088596` : 64,3 % | significativité, voisins |
| D, résistance aux coûts | ETH, bande de bruit `a925eb86` : +17,3 % au sévère | ETH, bande de bruit `c6a45592` : +16,7 % | BTC, bande de bruit `ef8acc31` : +15,8 % | la règle publiée ne confirme pas ; instable |
| E, meilleur t | BTC, Bollinger `c3088596` : 2,67 | ETH, balayage `b1e3afc7` : 2,52 | BTC, Bollinger `196651ce` : 2,39 | 2 sur 1 532 au-dessus de 2,5 : moins que le hasard (environ 0,6 %) |
| F, bonnes sur 3 mois, perdantes au total | BTC, cassure `f204927b` : +63,4 % en 3 mois, −91,4 % au total | BTC, cassure `fb76411f` : +61,7 %, −75,5 % | BTC, cassure `d532f09b` : +59,0 %, −65,0 % | perte totale |

**Les cinq configurations historiquement les plus intéressantes**, au sens « gain, régularité et robustesse aux coûts réunis » :
1. ETH, balayage fin de New York, confirmation (`b1e3afc7`) ;
2. or, momentum Asie → Londres (`a9067ccd`) ;
3. portefeuille, bande de bruit au COMEX (`22bd26c0`) ;
4. BTC, Bollinger (`c3088596`) ;
5. change, tendance 12 mois (`d39740bc`).

Aucune n'a passé les huit critères. Toutes ne sont que des pistes, à re-tester sur des périodes jamais consultées.

## 11. État technique au 2026-11-19
Détail et preuves : `technical_readiness.json`.

| Composant | État | Preuve |
|---|---|---|
| ATO Gold Pilot 0.3.1 Demo | **TESTÉ TECHNIQUEMENT** | contrôle préalable 22 / 22 relancé aujourd'hui ; binaire `0b034b77…` inchangé ; protections et redémarrages testés dans le Strategy Tester |
| Session démo du 16 au 20 novembre | **NON COMMENCÉE à ce jour** | aucun fichier du robot écrit depuis le 9 novembre ; aucun journal du terminal du 16 au 19 (seulement les 13 et 14) |
| ATO Frontier EA 0.1.0 (MQL5) | **EN DÉVELOPPEMENT** | compilé le 12 novembre (0 erreur) ; jamais exécuté dans le Strategy Tester |
| Moteur de risque, spécification Python | **TESTÉ TECHNIQUEMENT** | 26 tests d'incidents |
| Moteur de risque MQL5 | **EN DÉVELOPPEMENT** | compilé seulement |
| Simulateurs Python | **TESTÉ TECHNIQUEMENT** | audit indépendant ; 22 rejeux identiques aujourd'hui |
| Tests Python | **455 réussis, 1 ignoré** aujourd'hui | `quant/tests` |
| Connexion Vantage | **NON COMMENCÉE** | `mt5/BROKER_CHECKLIST.md` vide |
| **Éligibilité au réel** | **AUCUNE** | aucune stratégie candidate |

## 12. Ce qui manque avant MT5 puis le réel
| # | Obstacle | Criticité | Nature | Dépend de |
|---|---|---|---|---|
| 1 | **Aucune stratégie avec un avantage démontré** | bloquant | nouvelles données et observations, pas du code | — |
| 2 | Coûts réels du courtier inconnus (spread aux ouvertures, commissions, swaps, glissement) | bloquant | information du courtier | compte Vantage, liste `BROKER_CHECKLIST.md` |
| 3 | Données propres pour les indices, actions et ETF, et pour le change intrajournalier | élevée | données sous licence ou historique du courtier | 2 |
| 4 | Robot Frontier jamais exécuté dans le Strategy Tester ni comparé à la simulation | élevée | logiciel, après connexion d'un compte démo distinct par le propriétaire | — |
| 5 | Session démo du Pilot non observée | élevée | observation | décision du propriétaire |
| 6 | Écart n° 2 du protocole (critère de significativité) | moyenne | décision | — |
| 7 | Mesure en portefeuille à refaire | moyenne | logiciel | 6 |
| 8 | Tests de résistance du robot MQL5 dans le testeur (refus, coupure, redémarrage, ordre en double) | élevée | logiciel | 4 |
| 9 | Spécifications Vantage par symbole (volume, pas, niveau des stops, marge) branchées dans le moteur de risque | élevée | information, puis logiciel | 2 |
| 10 | Validation sur les périodes scellées, puis prospectif en démo | bloquant pour le réel | observations | 1 |

**Ce que le développement seul peut résoudre :** 4, 7, 8, et la partie logicielle de 9.

**Ce qui exige des données ou des observations :** 1, 2, 3, 5, 10.

## 13. Fichiers de cet audit
Dossier : `quant/frontier/audit_2026-11-19/`

| Fichier | Contenu |
|---|---|
| `performance_summary.csv` | les 1 532 essais : paramètres, nets aux trois niveaux de coût, t, Sharpe, drawdown, mois positifs, fenêtres de 21 et 63 jours, critères |
| `rolling_performance.csv` | horizons de 1 jour à toute la période, fenêtres non chevauchantes et glissantes, pour 50 configurations |
| `drawdown_analysis.csv` | profondeur, creux, plus longue période sous un ancien sommet, fin sous l'eau, épisodes > 2 points |
| `strategies_ranking.csv` | classements A à F |
| `rejection_reasons.csv` | chaque critère échoué de chaque essai |
| `technical_readiness.json` | état de chaque composant et ses preuves |
| `global_by_market.csv`, `global_by_market_family.csv` | bilans de la section 2 |
| `trade_statistics.csv`, `trades_reconstructed.csv.gz` | 22 configurations rejouées à l'identique, 27 319 trades |
| `short_vs_long.json`, `chronology_quarterly.json` | section 4 |
| `mt5_runs_performance.csv`, `mt5_runs_horizons.csv`, `mt5_balance_curves.json`, `pilot_equity_floating.csv` | 41 rapports MT5 transaction par transaction |
| `commercial_robots_all_configs.csv` | les 208 réglages commerciaux |
| `mt5_reports_deposits.csv` | dépôt initial des 420 rapports |
| `graphiques/*.svg` | courbes de gain cumulé et de solde |
| `audit_frontier.py`, `audit_trades.py`, `audit_mt5.py`, `build_charts.py` | scripts qui reproduisent tout ce qui précède |
