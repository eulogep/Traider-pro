# EXP-0016 — calibrer l'évaluateur : protocole fixé le 2026-12-15, avant tout calcul

**Mandat :** propriétaire, 2026-12-15. **Branche :** `research/evaluator-calibration`.
**Données : synthétiques uniquement.** Aucun prix, aucun fichier de marché, aucune période scellée n'est lu. Aucun ordre, aucun appel réseau, 0 €.
Ce protocole est commité avant l'écriture du programme. L'expérience n'est pas dans le catalogue des stratégies (aucune stratégie, aucun marché) et ne compte pas dans les essais d'un jeu de données. Elle **ne change pas** le critère D2 en vigueur : l'écart n° 2 reste une décision du propriétaire.

## 1. Question
Quel critère statistique limite les faux gagnants tout en reconnaissant une vraie stratégie, avec 378 essais et 5 ans de données journalières ?

## 2. Ce qui est déjà su
- Audit du 2026-11-12 (300 mondes sans avantage, coûts dispersés) : le critère officiel ne laisse jamais passer un Sharpe de 2 ; la variance 1/T le laisse passer dans 53 à 73 % des cas ; faux positifs de 0,7 % au plus. Restaient ouverts : la corrélation des essais, les journées sans trade et le texte exact des publications.
- Calcul approché du 2026-12-15 (loi normale, essais indépendants) : 0 % et 59 % de détection à un Sharpe de 2.
- **Textes relus en entier avant ce protocole** (versions des auteurs, davidhbailey.com) :
  - *Sharpe déflaté* (Bailey et López de Prado, 2014) : la variance entre essais suppose une même classe de stratégies, de moyenne commune ; N compte les essais **indépendants** (annexe 3). Nos essais, déplacés par les coûts et corrélés, ne remplissent ni l'une ni l'autre condition.
  - *PBO / CSCV* (Bailey, Borwein, López de Prado, Zhu) : le PBO compare le meilleur essai à la **médiane** des essais, pas à zéro ; des essais « voués à l'échec » faussent le résultat (§ 5.2) ; il peut être élevé quand plusieurs essais sont bons ; il ne doit pas servir d'objectif de sélection.

**Attentes écrites d'avance, sans effet sur les règles :** G0 ne détecte presque rien avec coûts dispersés ; G2 laisse passer trop de faux gagnants dès que les coûts sont dispersés ; G1 et G3 sont proches.

## 3. Mondes simulés
T = 1 260 jours, M = 378 essais en 13 familles (une de 30, douze de 29). Rendements de variance théorique 1 ; Sharpe annualisé par √252.

| Scénario | Corrélation dans la famille | Coûts | Particularité |
|---|---|---|---|
| S1 | 0 | non | loi normale, essais indépendants |
| S2 | 0,6 | non | loi normale |
| S3 | 0,6 | oui | loi normale |
| S4 | 0,6 | oui | pertes extrêmes : Student à 4 degrés, plus un choc de −6 écarts-types avec une probabilité de 1 % par jour, commun à la famille ; 60 % de journées sans trade, communes à la famille |
| S5 | 0,6, plus facteur commun à tous (0,2) | oui | Student à 4 degrés, volatilité groupée (log-volatilité AR(1) de coefficient 0,97, innovations de 0,1), autocorrélation journalière de 0,1 |

- **Coûts :** Sharpe net vrai = −C × U, avec C exponentielle de moyenne 0,9 tirée par famille et U uniforme entre 0,5 et 1,5 tirée par essai. Calage sur deux agrégats déjà publiés (136 essais sur 378 à t ≤ −2 ; seuil de 3,08), pas sur les essais eux-mêmes.
- **Monde nul :** aucun essai n'a un Sharpe net vrai positif.
- **Monde avec une vraie stratégie :** la première famille (30 essais) a des Sharpe nets vrais de s × (1 − j/30), j = 0 à 29 ; les autres restent nulles. s ∈ {1 ; 1,5 ; 2 ; 3}.
- **1 000 mondes par case**, soit 5 scénarios × 5 = 25 cases.
- **S6, témoin hors critère, annoncé d'avance :** type « grille », gains réguliers et krach rare (probabilité 1/1 500 par jour, espérance nulle), essais corrélés à 0,6, sans coûts, monde nul seulement. Aucun test ne peut voir un krach absent de l'échantillon : S6 mesure ce danger, il ne juge pas les critères.

## 4. Critères comparés, quatre et pas un de plus
Tous exigent aussi t ≥ 2,5 (Newey-West, retards automatiques du laboratoire).

| | Critère | Essais acceptés |
|---|---|---|
| G0 | officiel : Sharpe déflaté ≥ 0,90, variance observée entre essais, N = 378 | tous ceux qui passent |
| G1 | écart n° 2a : Sharpe déflaté ≥ 0,90, variance 1/T, N = 378 | tous ceux qui passent |
| G2 | PBO ≤ 0,05 (CSCV, 16 blocs, Sharpe ; seuil usuel cité par l'article) | le meilleur Sharpe seulement |
| G3 | Reality Check studentisé : t de l'essai au-dessus du quantile à 95 % du maximum des t centrés, sur les 378 essais ; bootstrap stationnaire, blocs moyens de 10 jours, 500 tirages, écart type de Newey-West fixe | tous ceux qui passent |

## 5. Mesures et verdict
- **Faux gagnant :** part des mondes nuls où au moins un essai est accepté.
- **Détection :** part des mondes avec une vraie stratégie où au moins un essai de Sharpe vrai positif est accepté.
- **Intervalles** de Wilson à 95 %. Sont aussi rapportés : acceptation d'un essai nul dans les mondes avec vraie stratégie, Sharpe vrai moyen du meilleur essai accepté, et son Sharpe observé.
- **Un critère réussit** si, dans **chacun** des scénarios S1 à S5, le taux observé de faux gagnants est ≤ 5 % **et** la détection à s = 2 est ≥ 50 %. Si l'intervalle contient le seuil, le résultat est marqué « à la limite ».
- **Si plusieurs réussissent :** on recommande celui dont la détection minimale à s = 2 est la plus haute ; à moins de 3 points d'écart, le plus simple à vérifier (G1, puis G3, puis G2).
- **Si aucun ne réussit :** le protocole Frontier reste inchangé et la recherche de stratégies sur les périodes de développement actuelles s'arrête. Aucun seuil n'est retouché pour obtenir un succès.

## 6. Exécution
- Graine de base 20261215 ; chaque monde a sa propre graine dérivée (scénario, s, numéro). Mêmes mondes pour les quatre critères.
- Budget : 6 h de calcul au plus, sur ce Mac. Arrêt au-delà, résultats partiels marqués `INCOMPLET`.
- **Contrôles avant le passage :** le générateur respecte moyenne, variance et corrélation ; les versions vectorisées donnent les mêmes valeurs que `frontier/stats.py` ; le CSCV est vérifié contre un calcul direct ; résultats reproductibles. Un essai de vitesse n'affiche aucun taux.
- **Invalidation :** tout défaut trouvé après coup rend le passage invalide ; il est conservé, puis refait sous une nouvelle version, avec un écart daté.

## 7. Ce que l'expérience ne dira pas
- Elle ne dit rien de la rentabilité d'une stratégie et ne réhabilite aucun essai rejeté.
- D2 n'est qu'un des huit critères : les autres réduisent encore les faux gagnants **et** la détection.
- Les conclusions valent pour 378 essais et 5 ans. Les mondes simulés ne sont pas le marché.

## 8. Écarts
**Précisions de mise en œuvre, 2026-12-15, écrites avant le passage (aucun taux n'a été vu).** Elles ne changent ni les critères ni les seuils.
- CSCV : 16 blocs de 78 jours, soit 1 248 jours ; les 12 derniers jours ne remplissent pas un bloc et sont laissés de côté pour G2 seulement.
- S4 : la corrélation de 0,6 dans la famille **comprend** le choc commun.
- S5 : la corrélation de 0,6 dans la famille **comprend** le facteur commun de 0,2.
- S6 : le krach porte 97 % de la variance.

**Écart n° 1, 2026-12-15, décidé après avoir vu les résultats du passage v1, avant le passage v2.**
- **Défaut.** Dans S4, un coût tiré au-delà de 12,9 de Sharpe annuel rendait négative la variance du bruit des jours actifs, et l'essai devenait NaN. 3 mondes sur 26 000 sont touchés (2 nuls, 1 à s = 1), tous comptés comme « rien d'accepté ».
- **Conséquence.** Le passage v1 (programme `e742ea4`, empreinte `00abcd3931bbd630`) est **invalide** selon le § 6. Il est conservé dans `INVALID_results_v1/`.
- **Correction.** La variance du bruit est bornée à zéro pour ces essais, qui restent fortement perdants. Le programme s'arrête désormais si une valeur n'est pas finie. Critères, seuils, graines et scénarios sont inchangés : les 25 997 autres mondes doivent redonner exactement les mêmes lignes, et ce point est vérifié.
