# Rapport REA — contre-audit de la correction 2a (G1 : variance 1/T)

## Verdict : CONFIRMÉ SOUS CONDITIONS
Dans le cas de référence (rendements indépendants, N = 378, T = 1 260), G1 tient ses deux promesses.
La garantie « faux gagnants ≤ 5 % » est toutefois **fausse** dès que les rendements sont autocorrélés (≥ 0,15),
que la moyenne dépend d'un régime persistant, ou que les gains sont réguliers avec un krach rare.
G1 ne fait alors plus rien : il croit que la variance entre Sharpe est 1/T alors qu'elle est plus grande.

## Méthode
Simulateur indépendant (`rea/sim.py`, graine 90210), porte réimplémentée. Accord avec `stats.py` : même ensemble d'essais acceptés sur 3 séries de 40 essais (écart de t ≤ 8e-4, dû à ddof). Mondes à vrai Sharpe zéro, 2 000 mondes par case, intervalle de Wilson 95 %. Puissance : 500 mondes, un seul essai vrai, les autres nuls.

## Taux de faux gagnants (N = 378, T = 1 260 sauf mention), G1 [IC 95 %] ; G0 entre crochets
| Monde | G1 | G0 |
|---|---|---|
| iid, N = 10 / 50 / 378 / 1 532 | 1,9 % / 0,65 % / 0,6 % / 0,1 % (max IC 2,6 %) | 0,35 / 0,3 / 0,45 / 0,1 % |
| activité 10 / 5 / 2 % des jours | 0,45 / 0,5 / 0,6 % | 0,3 / 0,3 / 0,4 % |
| t(3) ; corrélation commune 0,5 ; coûts dispersés | 0,5 / 0,25 / 0 % | 0,4 / 3,9 / 0 % |
| AR(1) 0,05 / 0,1 / 0,15 | 0,8 / 2,4 [1,8 ; 3,2] / 5,1 [3,9 ; 6,6] % | 0,4 / 0,5 / 1,0 % |
| **AR(1) 0,2 / 0,3** | **10,2 [8,9 ; 11,6] / 28,9 [26,9 ; 30,9] %** | 1,0 / 1,4 % |
| AR(1) 0,2, N = 50 | 10,0 [8,3 ; 12,0] % | |
| **régime de moyenne commun (± Sharpe 2, persistance 0,98)** | **9,3 [8,1 ; 10,6] %** | 9,7 % |
| **régime de moyenne indépendant par essai** | **20,0 [18,3 ; 21,8] %** | 1,4 % |
| régimes de volatilité (commun / indépendant) | 0,65 / 0,35 % | 0,5 / 0,35 % |
| asymétrie positive (gains rares) | 0 % | 0 à 0,2 % |
| **asymétrie négative, gains réguliers + bruit, krach 1/250, part de variance 0,5** | **5,7 [4,4 ; 7,3] %** | 3,5 % |
| asymétrie négative, krach 1/750, part 0,5 | **11,8 %** | 6,3 % |
| asymétrie négative, krach 1/1 500, part 0,5 | **6,5 %** | 3,0 % |
| asymétrie négative, part 0,97, krach 1/250 / 1/750 / 1/1 500 | **91,2 % / 100 % / 100 %** | 91,2 / 18,1 / 0,1 % |

(Mes premières cellules d'asymétrie sans bruit donnaient 0 % : artefact, les essais sans krach ont une variance nulle et sont rejetés. Refaites avec bruit, cf. `results.json`, `skew2`.)

## Puissance (un essai vrai, N = 378) — G1 / G0, [IC 95 % G1]
| Sharpe annuel vrai | 0,5 | 1 | 1,5 | 2 | 3 |
|---|---|---|---|---|---|
| N = 10 | 5 / 2 % | 29 / 12 % | 70 / 44 % | 95 / 79 % | 100 / 100 % |
| N = 50 | 2 / 1 % | 8 / 5 % | 42 / 31 % | 85 / 76 % | 100 / 99 % |
| **N = 378** | 0,6 / 0,6 % | 3,4 / 2,2 % | 19 / 17 % | **62,0 [57,7 ; 66,1] / 59,6 %** | 98,8 / 98,8 % |
| N = 1 532 | 0,2 / 0,2 % | 1 / 0,6 % | 8 / 7,8 % | **44,0 [39,7 ; 48,4] / 43,2 %** | 97,2 / 97,2 % |

La promesse « ≥ 50 % à Sharpe 2 » vaut pour N = 378 (62 %) ; elle est **fausse à N = 1 532 (44 %)**. À Sharpe 1,5 la détection est de 19 % seulement.

## Domaine de validité
- Valable : rendements à peu près indépendants (autocorrélation journalière ≲ 0,1), moyenne stable, volatilité variable, queues épaisses, journées sans trade, essais corrélés, coûts dispersés, asymétrie positive, N de 10 à 1 532.
- Non valable (> 5 %) : autocorrélation ≥ 0,15 (5,1 %), 0,2 (10 %), 0,3 (29 %) ; régimes de moyenne persistants (9 à 20 %) ; stratégies à gains réguliers et krach rare (6 à 100 % selon la part du krach dans la variance). Note : en cas d'autocorrélation ou de régimes indépendants, G0 (variance observée) est meilleur que G1 (1,0 à 1,4 % contre 10 à 29 %). 1/T ignore ce que la variance observée capte.
- Mécanisme : le t de Newey-West corrige l'autocorrélation, mais le Sharpe déflaté de G1 suppose une variance 1/T qui ne la corrige pas. Les essais corrélés vers le haut sont éliminés par t, mais leur Sharpe réel varie plus que 1/T.

## Défauts de l'expérience EXP-0016 (calibrate.py et RESULTATS.md)
1. **Moyenne, élevé.** Le critère de succès (faux gagnants ≤ 5 % sur S1 à S5) porte sur des mondes très favorables : S3, S4, S5 ont tous un Sharpe net vrai fortement négatif (coût moyen environ 0,9) ; seuls S1 et S2 sont réellement à zéro, et S5 n'a que 0,1 d'autocorrélation. Les taux de 0,0 à 0,2 % n'éprouvent pas la porte. À vrai Sharpe zéro, AR 0,1 donne 2,4 % ici ; 0,2 donne 10 %. Aucun scénario de régime de moyenne.
2. **Moyenne, élevé.** Détection « à Sharpe 2 » = au moins un des 30 essais d'une famille de Sharpe 2 à 0,07 est accepté (S1 : 99,4 %). Un seul essai de Sharpe 2 est détecté à 62 % (N = 378), et à 44 % à N = 1 532. 71,9 % en S4 ne se transpose pas à une stratégie isolée.
3. **Moyenne.** S6 (gains réguliers + krach rare) donne 99,9 % de faux gagnants pour G1. RESULTATS.md le dit, mais le verdict « G1 réussit, recommandé » le laisse hors critère. Mon calcul montre qu'avec un krach qui pèse la moitié de la variance, G1 dépasse déjà 5 %. Le texte l'écarte avec « règle de structure », sans borne chiffrée.
4. **Faible.** « G1 compte tous les essais comme indépendants, ce qui le rend prudent » : vrai pour la corrélation (mon test : 0,25 %), faux pour l'autocorrélation et les régimes.
5. **Faible.** Les trois mondes défectueux sont traités correctement (ci-dessous). La définition de succès sur « ≤ 5 % observé » n'utilise pas la borne haute : S2 de G3 est « à la limite » alors que G1 est loin de 5 %. Rien d'autre à signaler.

## Vérifications du dossier (réussies)
- G1 implémenté tel que défini (t ≥ 2,5, DSR avec `1/len(x)`, N = 378, `stats.deflated_sharpe`). 
- Les 26 000 lignes de `results/worlds.csv.gz` recomputent les taux publiés (G1 faux gagnants S1 5/1000, S2 4, S3 1, S4 0, S5 2 ; détection à 2 : 994, 808, 799, 719, 814 ; S6 999/1000 ; G0 5, 2, 0, 0, 0 ; détection 842, 579, 2, 9, 11).
- v1 contre v2 : exactement 3 lignes diffèrent, S4 nul mondes 280 et 376, S4 s = 1 monde 444, et seulement la colonne `max_sharpe` (NaN en v1). Les colonnes de décision des quatre critères sont identiques. Traitement correct, aucun taux ne bouge. Les 3 mondes sont des mondes nuls, ou à s = 1 sans détection.
- Nouveau calcul de 200 mondes tirés au hasard (graine 31337) par `calibrate.one` : 0 champ différent.

## Non vérifié
G2 et G3 (PBO, Reality Check), la procédure de `calibrate.py` hors G1, le contrôle des générateurs de l'auteur, les points 2b à 2e, les sept autres critères de D2, le comportement avec de vraies données (interdites), les autres choix de retards de Newey-West, T différent de 1 260, vrais essais corrélés avec vrai Sharpe positif. Mes régimes de moyenne utilisent un Sharpe de ± 2 et une persistance de 0,98 sans balayage. « Vrai Sharpe zéro » est une espérance du processus : dans les mondes de régime commun la moyenne réalisée n'est pas nulle.

## Fichiers
/private/tmp/claude-501/s/182501546171/scratchpad/rea/ : PLAN.md, sim.py, extra.py, skew2.py, resample.py, results.json, raw_*.json, RAPPORT_REA.md
