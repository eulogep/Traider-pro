# Protocole de recherche v0.3, fixé le 2026-11-08 avec l'accord du propriétaire, avant toute mesure de H1 et H3

**Décisions du propriétaire :** H3 et H1 en priorité ; H5 comme expérience séparée et explicitement risquée, non traitée ici ; H2, H4, H6 reportées ; drawdown de 10 % comme objectif principal, 15 % seulement comme seuil exploratoire séparé ; risques de nuit, gaps et coûts d'exécution testés ; aucun critère modifié après consultation des résultats. Ce protocole n'autorise aucun ordre sur un compte. Les chiffres resteront des simulations sur le serveur de démo, sans promesse de gain. Contexte : `V03_ROADMAP.md`, `docs/knowledge/KB-002_*`.

## Rôle des périodes
| Période | Statut | Rôle |
|---|---|---|
| 2020-2024 | consultée (S1, Donchian, robots, régimes) | **répétition** : mécanique et information disponible, jamais une preuve |
| 2017-2019 | seules la couverture et le spread vus | **sélection**, une seule fois |
| 2015-2016 | seules la couverture et le spread vus ; 2015 démarre tard, faute d'historique pour l'échauffement | **validation**, une seule fois, si la sélection passe |
| 2025 → 2026-10 | non vierge | **stress** : peut rejeter, ne peut pas valider |
| Après le gel | vierge | **final prospectif**, au moins 6 mois, sans lecture intermédiaire |

Le gel se fait en deux temps : ce protocole et le code sont commités avant la répétition ; l'empreinte `FROZEN_SOURCE` de `run_v03.py` est fixée après la répétition, avant la sélection. Une correction de code entre les deux est écrite ci-dessous, datée, et ne change aucune règle ni aucun critère.

## Conditions communes
XAUUSD M15, modèle 0, 10 000 USD, 1:100, compte hedging, sans commission sur ce serveur. Une position, décision une fois par semaine à la première barre H1 ouverte à partir de 10:00 après la reprise. Les positions traversent nuits et week-ends : c'est le risque mesuré. Limite journalière 2 %, arrêt définitif de drawdown 10 %, pause après pertes neutralisée (chaque décision est hebdomadaire). Arrêts d'urgence et d'erreurs d'exécution inchangés.

## Hypothèses
**H1, momentum lent.** Achat si la clôture D1 précédente dépasse celle d'il y a 63 jours, vente si elle est en dessous, rien si égales. Stop 2 ATR20 D1, risque 1 % de l'équité. Objectif technique à 20 ATR, qui n'est pas la sortie prévue. Sortie au changement de sens ou au stop ; après un stop, plat jusqu'à la décision suivante.
**H3, exposition gérée par la volatilité.** Long or. Chaque semaine, lots = 0,5 % de l'équité / (ATR20 D1 × 100), notionnel au plus égal à l'équité, ajusté si le nombre de lots change. Stop technique à 10 ATR20. Les budgets journaliers se comparent à 1 ATR.
**H3 est un contrôle du risque, pas une source de rendement.** Si elle passe, elle dit seulement que dimensionner ainsi réduit le risque.

## Comparateurs
- **R1, or long à lot fixe**, exécuté par le même expert dans le testeur (`InpFixedLots`), mêmes coûts et swap. Lot = exposition moyenne de la stratégie sur toute la période, arrondi à 0,01, au moins 0,01. Pour H3, c'est son comparateur à lot moyen identique.
- **R2, placebo** : 1 000 tirages, mêmes tailles, sens et durées, départ au hasard dans la même semaine, coûts stressés, graine 20261109.
- **Historique du projet** : v0.1.1 et S1, là où ils existent.

## Coûts et risques mesurés
- **Stressé (décisions) :** spread × 2,5, écart mesuré en ticks réels ; swap × 1,5.
- **Sévère (rapporté) :** en plus, 0,30 $ de glissement par côté, valeur hypothétique.
- **Rapportés :** multiple de spread où le net s'annule, nuits et week-ends tenus, résultat des gaps, pire gap, stops exécutés au-delà de leur niveau, exposition, lots-heures, marge maximale à 1:100 et 1:20, rendement sur marge.

## Critères de sélection, 2017-2019, sur rendements nets journaliers stressés, t sur blocs hebdomadaires
**H1 :** (1) contrôles d'exécution sans échec, aucun stop-out ; (2) net > 0 sur la période et au moins 2 années sur 3 ; (3) différence avec R1, t ≥ 1,65 ; (4) au-dessus du 95ᵉ centile de R2 ; (5) drawdown d'équité < 10 % chaque année ; (6) pire jour ≤ 3 % ; (7) au moins 30 changements de position, sinon **inconclusive**.
**H3 :** (1), (5), (6), et contre son lot fixe : (H3a) drawdown moyen au moins 15 % plus faible, (H3b) net stressé au plus 10 % plus faible.

Verdicts : **REJETÉE**, **INCONCLUSIVE**, **PASSE**. Tout essai est inscrit, y compris s'il échoue.

**Exploratoire, séparé :** si le drawdown atteint 10 % sur une année, un second essai avec arrêt à 15 % peut être lancé et rapporté à part. Il ne change jamais le verdict.

## Validation et final
Si H1 ou H3 passe : validation sur 2015-2016, une fois, mêmes critères, et pour H1 **t ≥ 2,39 sur sélection et validation réunies** (Bonferroni 5 % pour les trois hypothèses retenues : H1, H3, H5). Puis stress sur 2025 → 2026-10, puis final prospectif. Un échec arrête la suite pour cette hypothèse, sans retouche.

## Puissance
t ≈ Sharpe × √années. Passer t ≥ 1,65 sur 3 ans demande un Sharpe proche de 0,95 ; **un vrai avantage de Sharpe 0,5 serait probablement manqué**. Le protocole est donc plus apte à écarter qu'à prouver.

## Ce qu'il faut vérifier avant d'ouvrir 2017-2019 (propriétaire, 2026-11-08)
Hypothèses, protocole et comparateurs figés ; outils validés sur données nulles ; données réellement suffisantes : couverture, barres de décision, et changements de position de H1 attendus à partir de la répétition. **Si H1 ne peut pas atteindre 30 changements en 3 ans d'après la répétition, 2017-2019 n'est pas ouverte pour elle.**

## Écarts
**2026-11-08, après la répétition sur 2020-2024, avant toute période réservée. Comparateur R1.** Le lot moyen (0,011 à 0,018) est plus fin que le pas de 0,01 : un arrondi aurait faussé la comparaison de 30 % ou plus. R1 mélange désormais deux lots voisins exécutés dans le testeur, avec le poids qui donne exactement le lot moyen. Aucune règle, aucun seuil ni aucun verdict n'est changé. Budget : 2 essais de comparateur par année au lieu d'un.

## Résultat de la répétition, 2020-2024 : aucune preuve, chaîne vérifiée
Code `ATO_Gold_EA_v03`, 10 essais des hypothèses et 10 de comparateurs, tous les contrôles d'exécution réussis (règle de lots excusée pour les lots fixes). Rendements nets stressés, 10 000 $ au début de chaque année, sans cumul.

| Année | H1 | Or long, même exposition que H1 | H3 | Or long, même exposition que H3 | DD H1 / H3 |
|---|---|---|---|---|---|
| 2020 | +362,97 | +380,90 | +407,91 | +392,43 | 3,94 / 3,73 % |
| 2021 | −393,77 | −278,73 | −173,24 | −294,63 | 6,97 / 4,12 % |
| 2022 | −107,98 | −106,36 | −185,83 | −120,66 | 4,15 / 6,45 % |
| 2023 | +146,21 | +237,53 | +295,40 | +259,81 | 3,84 / 4,77 % |
| 2024 | +576,23 | +470,55 | +538,64 | +495,92 | 1,79 / 2,10 % |

- **H1 :** différence avec l'or à même exposition, t = −0,12 ; 79,3ᵉ centile du placebo ; 46 changements de position sur 5 ans. Selon le critère écrit : REJETÉE sur la répétition.
- **H3 :** drawdown moyen 4,23 % contre 4,40 % à lot fixe (critère H3a non atteint) ; net stressé +882,88 $ contre +732,86 $. Selon le critère écrit : REJETÉE sur la répétition.
- **Nuits, gaps, exécution :** de 221 à 257 nuits et de 41 à 52 week-ends par an. Pire gap −47,04 $ (0,47 % du capital). Pour H1, 15 stops exécutés au-delà de leur niveau, de 0,09 $ par once au plus : le tester ne reproduit donc pas de vrai gap sur stop. Swap de −39 à −82 $ par an. Marge maximale de 37 à 61 $ à 1:100, 5 fois plus à 1:20. Le spread n'est pas le facteur décisif pour ces stratégies peu actives : un glissement sévère de 0,30 $ par côté retire seulement de 3 à 20 $ par an.

## Décision de la vérification préalable : 2017-2019 reste fermée
- **H1 :** 46 changements sur 5 ans, soit environ 28 sur 3 ans : sous le seuil de 30. Conformément à ce protocole, **la période n'est pas ouverte pour elle**.
- **H3 :** le lot varie entre 0,01 et 0,04, avec de 1 à 4 vrais changements par an hors ajustements. L'effet attendu est mesuré sur 3 valeurs de drawdown seulement. Répétition négative. **La consommation n'est pas justifiée sans décision du propriétaire.**
- `FROZEN_SOURCE` reste vide : le lanceur refuse 2015-2019.
