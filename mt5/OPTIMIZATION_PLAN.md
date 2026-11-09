# Plan d'optimisation des robots du trader pilote (fixé avant tout résultat, 2026-11-08)

**But réel.** Chercher s'il existe un réglage de ces robots qui **survit** sur des périodes qu'il n'a jamais vues. Ce plan
n'autorise aucun trading. Une configuration retenue ici reste une simulation sur le serveur de démo.

**Déjà vu avant ce plan** : les résultats par défaut de V3.70 sur 2026 (perdants, compte liquidé). Rien d'autre sur ces
robots. Les sondes de janvier à mars 2022 n'ont servi qu'à lire les paramètres et mesurer la vitesse, et leurs
résultats n'ont pas été consultés.

## Périodes
| Rôle | Période | Usage |
|---|---|---|
| Sélection | 2023 et 2024, testées séparément | choisir au plus **une** configuration par robot |
| Validation | 2025 | une seule fois, sur la configuration choisie |
| Final | 2026-01-01 → 2026-10-31 | une seule fois, si la validation réussit |

## Réglages testés (grille complète, rien d'autre)
Capital 10 000 USD, levier 1:100, XAUUSD, graphique M15. Tout autre paramètre reste à la valeur d'origine.

| Robot | Paramètres | Configurations | Modèle du testeur |
|---|---|---:|---|
| V3.70 | `InpAutoLotsValue` ∈ {0…6} × `InpDDMode` ∈ {0…6} | 49 | 0 (chaque tick) |
| X V4.1 | `InpAutoLotsValue` ∈ {0…6} × `InpDDMode` ∈ {0…6} | 49 | 0 (chaque tick) |
| Gold EA | `InitialLotSize` ∈ {0,1 ; 0,4} × `SteppedLotMultiplier` ∈ {1,0 ; 1,5} × `MaxFloatingLossPercent` ∈ {30 ; 90} | 8 | 1 (OHLC M1), et **2024 seulement** en sélection, pour des raisons de durée |

Le sens exact de `InpAutoLotsValue` et `InpDDMode` n'est pas documenté dans les fichiers : on teste leurs plages
déclarées par l'éditeur, et leur interprétation reste une hypothèse.

## Critères, fixés maintenant
**Éligible en sélection** si, sur **chaque** période de sélection :
1. aucun stop-out ;
2. drawdown d'équité MT5 ≤ 30 % ;
3. résultat net > 0 ;
4. profit factor ≥ 1,10 ;
5. au moins 50 trades.

**Classement** : parmi les éligibles, le plus grand **minimum sur les périodes** de (rendement % / drawdown d'équité %).
On retient au plus une configuration par robot.

**Réussite en validation, puis au final** : aucun stop-out, drawdown d'équité ≤ 30 %, résultat net > 0. Le final se fait
en modèle 4 (ticks réels) pour V3.70 et X V4.1, et en modèle 1 pour Gold EA.

## Ce qui est interdit après coup
- élargir la grille, modifier un critère ou changer une période d'après les résultats sans **écart daté** écrit ici,
  avec le résultat signalé comme exploratoire ;
- rejouer la validation ou le final avec une autre configuration en présentant le résultat comme validé.

Si aucune configuration n'est éligible ou ne réussit, la conclusion est : **aucun réglage testé ne convient**.

## Lecture des résultats
- Plus de 100 configurations sont essayées : une réussite en sélection peut être due au hasard, d'où les périodes
  réservées.
- Une réussite est une piste à tester en démo, pas une preuve de rentabilité.
- Les modèles 0 et 1 utilisent le spread enregistré dans les bougies, minimal sur la minute, donc optimiste.
- Les conditions sont celles du serveur MetaQuotes-Demo, sans commission : pas celles du courtier du trader.

## Écart daté du 2026-11-08, écrit après la grille et avant toute validation
**Égalités.** Ce plan ne prévoyait pas d'égalité au classement. La grille en produit : `InpDDMode` ne change rien sur V3.70 et X V4.1 dans les 28 groupes
où les autres réglages sont égaux (`InpDDValue` vaut 0). Règle ajoutée : à **chiffres identiques**, on retient le premier réglage (`InpDDMode=0`) et on liste les
autres ; à chiffres différents et même score, aucune sélection. Le choix n'a aucun effet sur les résultats, puisque les réglages égaux se comportent à l'identique.
Code : `mt5/select_grid.py`. Résultat : `results/external/selection.json`.

**Signalé sans changer le critère.** Le réglage retenu sur les deux robots (`InpAutoLotsValue=4`) est le plus grand qui reste sous 30 % de drawdown en 2024 : le
classement par rendement / drawdown favorise ici la taille.

**Résultat de la sélection** (204 essais valides). V3.70 : 35 éligibles sur 49. X V4.1 : 35 sur 49. Gold EA : **aucun réglage testé ne convient** (0 sur 8), il ne
passe donc ni en validation ni au final.

**Modèle de la validation.** Le plan ne le nomme pas. On garde le modèle des périodes de sélection : 0 (chaque tick). Le final reste en modèle 4, comme écrit. Code :
`mt5/run_validation.py`, qui refuse tout second passage d'une étape dont le rapport a été lu.

## Résultat de la campagne, 2026-11-08 : aucun réglage testé ne convient
Fichier source : `results/external/validation.jsonl`. Une seule exécution par étape.

| Robot, réglage `4/0` | Validation 2025, modèle 0 | Final 2026-01-01 → 10-31, modèle 4 (ticks réels) | Décision |
|---|---|---|---|
| Gold Grid V3.70 | +53 516,87 $, DD 24,05 %, PF 5,785, 574 trades, aucun stop-out : **réussie** | **−6 990,16 $, DD 95,75 %, PF 0,918, 309 trades, 8 clôtures en stop-out : échec** | rejeté |
| Gold Grid X V4.1 | +81 269,85 $, DD 17,92 %, PF 6,411, 586 trades, aucun stop-out : **réussie** | **−6 140,96 $, DD 95,08 %, PF 0,931, 339 trades, 8 clôtures en stop-out : échec** | rejeté |
| Gold EA | non testé : aucun réglage éligible | non testé | rejeté |

Sur les deux robots, un seul panier fait l'échec : achat ouvert le 2026-07-29 à 22:18, 9 entrées, fermé le 07-30 à 01:00 en stop-out, −67 748,99 $ sur V3.70 (12,80 lots, 1,115 fois tous ses gains) et
−74 515,68 $ sur X V4.1 (14,08 lots, 1,09 fois). Aucune transaction ensuite.
Ce final n'était pas vierge : l'effondrement de V3.70 sur 2026 était connu avant le plan. Sa réussite aurait donc été faible comme preuve ; son échec reste une conclusion valide.
Aucun rejeu avec un autre réglage n'est permis par ce plan.
