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
