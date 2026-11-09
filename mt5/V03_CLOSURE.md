# Clôture de H1 et H3 — décision du propriétaire du 2026-11-09

**H1 et H3 sont closes avec un résultat négatif.** Elles n'ont démontré aucun avantage. Aucune stratégie n'est retenue pour un robot. La clôture ne change ni un critère, ni un chiffre, ni le code de la branche `experiment/ato-gold-v03`.

## Résultats, sur la seule répétition 2020-2024
Rendements nets stressés, 10 000 $ au début de chaque année, sans cumul. Détail et conditions : `V03_PROTOCOL.md`.

| Hypothèse | Critère écrit | Mesure | Verdict selon le critère écrit |
|---|---|---|---|
| H1, momentum lent | différence avec l'or à même exposition, t ≥ 1,65 | t = −0,12 | **rejetée** |
| H1 | au-dessus du 95ᵉ centile du placebo | 79,3ᵉ centile | **rejetée** |
| H1 | au moins 30 changements de position en 3 ans | 46 sur 5 ans, soit environ 28 sur 3 ans | période non ouverte |
| H3, exposition gérée par la volatilité | drawdown moyen au moins 15 % plus faible que le lot fixe | 4,23 % contre 4,40 % | **rejetée** (H3a) |

Net stressé, à titre d'information : H1 +583,66 $ contre +703,89 $ pour l'or à même exposition, H3 +882,88 $ contre +732,86 $. Le gain de H3 ne compense pas son critère : elle était définie comme un contrôle du risque, et son drawdown moyen n'a baissé que de 3,9 %, pour 15 % demandés.

**Portée de ces verdicts.** La répétition n'est pas une preuve : 2020-2024 avait déjà été consultée. Ces résultats suffisent à arrêter, pas à conclure que ces idées sont fausses sur toute période. Le protocole annonçait déjà qu'un vrai avantage de Sharpe 0,5 serait probablement manqué.

## Ce qui reste valable
- **Mesures de nuit, de gaps et de coûts** (`V03_PROTOCOL.md`), réutilisables pour toute stratégie à détention longue.
- **Chaîne d'outils :** `compare_v03.py` et `run_v03.py`, testés, y compris sur données nulles.

## Périodes encore disponibles
| Période | État au 2026-11-09 | Usage |
|---|---|---|
| 2017-2019 | **non consommée** : seuls la couverture et le spread ont été vus | sélection d'une future stratégie, une fois |
| 2015-2016 | **non consommée** : seuls la couverture et le spread ont été vus ; 2015 démarre tard | validation, une fois, si la sélection passe |
| 2020-2024 | consultée | répétition seulement |
| 2025 → 2026-10 | non vierge | stress : peut rejeter, ne peut pas valider |
| Après un gel | vierge | final prospectif, au moins 6 mois |

`FROZEN_SOURCE` reste vide : le lanceur refuse 2015-2019. Il n'a jamais été rempli.

## Hypothèses non lancées
- **H5 :** non construite, non lancée, sur décision du propriétaire. Aucun essai n'a été fait.
- **H2, H4, H6 :** reportées, non construites.

**Une prochaine stratégie devra être justifiée d'abord**, par écrit et avant tout essai : source, mécanisme attendu, critères, comparateurs. Elle ne reprend pas H1 ou H3 sous un autre réglage, et aucune variante n'est testée pour sauver ces deux hypothèses.

## Ce qui n'a pas été fait
Aucun essai supplémentaire pour cette clôture. Aucune période réservée ouverte. Aucun critère modifié. Aucun résultat présenté comme réalisable.
