# EXP-0016 — résultats, 2026-12-15

**Verdict : G1 (écart n° 2a) est le critère recommandé, selon la règle écrite avant le calcul. Le critère officiel G0 échoue.**
Rien n'est changé dans le protocole Frontier : la décision appartient au propriétaire. Données synthétiques seulement ; ces chiffres ne disent rien de la rentabilité d'une stratégie.

Passage valide : v2, programme `e2c3742` (empreinte `709e133c5bdbc9d5`), 26 000 mondes, 23 min. Le passage v1 est invalide (écart n° 1) et conservé ; 25 997 mondes sont identiques dans les deux, et aucun taux ne change.

## Verdict par critère (scénarios S1 à S5)
| Critère | Pire taux de faux gagnants (≤ 5 %) | Plus faible détection à un Sharpe de 2 (≥ 50 %) | Verdict |
|---|---|---|---|
| G0 officiel | 0,5 % | **0,2 %** | échoue |
| **G1 écart n° 2a** | 0,5 % | 71,9 % | **réussit, recommandé** |
| G2 PBO ≤ 0,05 | 3,4 % | 57,5 % | réussit |
| G3 Reality Check studentisé | **6,5 %** | 90,7 % | échoue |

## Détail
Faux gagnants en % des mondes nuls [intervalle à 95 %], puis détection en % selon le Sharpe vrai de la meilleure règle.

| Critère | Scénario | Faux gagnants | 1 | 1,5 | 2 | 3 |
|---|---|---|---|---|---|---|
| G0 | S1 | 0,5 [0,2 ; 1,2] | 8,5 | 37,5 | 84,2 | 100,0 |
| G0 | S2 | 0,2 [0,1 ; 0,7] | 3,1 | 19,9 | 57,9 | 99,1 |
| G0 | S3 | 0,0 [0,0 ; 0,4] | 0,0 | 0,1 | 0,2 | 10,3 |
| G0 | S4 | 0,0 [0,0 ; 0,4] | 0,0 | 0,1 | 0,9 | 10,0 |
| G0 | S5 | 0,0 [0,0 ; 0,4] | 0,0 | 0,2 | 1,1 | 12,5 |
| G1 | S1 | 0,5 [0,2 ; 1,2] | 13,3 | 65,6 | 99,4 | 100,0 |
| G1 | S2 | 0,4 [0,2 ; 1,0] | 6,8 | 37,6 | 80,8 | 100,0 |
| G1 | S3 | 0,1 [0,0 ; 0,6] | 6,9 | 36,9 | 79,9 | 99,9 |
| G1 | S4 | 0,0 [0,0 ; 0,4] | 9,5 | 34,6 | 71,9 | 99,3 |
| G1 | S5 | 0,2 [0,1 ; 0,7] | 12,1 | 42,1 | 81,4 | 99,0 |
| G2 | S1 | 0,0 [0,0 ; 0,4] | 0,5 | 22,4 | 92,5 | 100,0 |
| G2 | S2 | 0,1 [0,0 ; 0,6] | 2,2 | 16,2 | 57,5 | 98,9 |
| G2 | S3 | 3,4 [2,4 ; 4,7] | 33,4 | 72,2 | 92,9 | 100,0 |
| G2 | S4 | 2,9 [2,0 ; 4,1] | 30,2 | 61,0 | 88,1 | 99,6 |
| G2 | S5 | 2,2 [1,5 ; 3,3] | 38,7 | 73,5 | 93,6 | 99,8 |
| G3 | S1 | 6,5 [5,1 ; 8,2] | 47,1 | 94,8 | 100,0 | 100,0 |
| G3 | S2 | 6,3 [5,0 ; 8,0] | 27,1 | 71,8 | 95,6 | 100,0 |
| G3 | S3 | 0,8 [0,4 ; 1,6] | 26,2 | 72,6 | 95,2 | 100,0 |
| G3 | S4 | 1,4 [0,8 ; 2,3] | 31,3 | 71,2 | 93,9 | 100,0 |
| G3 | S5 | 0,6 [0,3 ; 1,3] | 24,7 | 61,0 | 90,7 | 99,9 |

**Témoin S6 (grille à krach rare, espérance nulle), hors critère :** faux gagnants de 0,6 % (G0), **99,9 % (G1)**, 0,1 % (G2), **99,9 % (G3)**.

## Lecture
1. **Le critère officiel est inutilisable dès que les coûts varient d'un essai à l'autre.** Il ne reconnaît même un Sharpe de 3 qu'une fois sur dix.
2. **G1 reste limité.** À un Sharpe de 1, il ne reconnaît une vraie stratégie que dans 7 à 13 % des cas. « Aucun candidat » ne prouve donc pas qu'il n'existe aucun avantage modeste.
3. **Aucun critère statistique ne protège seul des robots à grille.** G1 et G3 acceptent presque toujours une stratégie au krach caché. G0 et G2 l'écartent ici pour des raisons propres à ce montage (dispersion des Sharpe, plusieurs familles qui se ressemblent), pas parce qu'ils voient le krach. Il faut une règle de structure : perte maximale bornée par un stop, pas d'ajout à une position perdante.
4. **Attentes démenties :** G2 devait laisser passer trop de faux gagnants ; il reste sous 5 %. G1 et G3 devaient être proches ; G3 détecte mieux mais dépasse 5 % sans coûts.

## Limites
- G3 échoue de peu ; S2 est à la limite. Baisser son niveau pour le faire réussir serait un réglage choisi d'après les résultats : il faudrait une nouvelle expérience.
- D2 n'est qu'un des huit critères ; l'ensemble détecte moins et se trompe moins.
- Mondes simulés, 378 essais, 5 ans. G1 compte tous les essais comme indépendants, ce qui le rend prudent quand ils sont corrélés.

## Décision demandée au propriétaire
Adopter ou refuser le **point 2a seulement** de l'écart n° 2. Les points 2b à 2e n'ont pas été testés ici. L'adoption ne réhabilite aucun essai : selon l'audit du 2026-11-12, le meilleur Sharpe déflaté sur variance théorique est de 0,33, pour un seuil de 0,90.
