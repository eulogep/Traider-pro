# Opération Frontier — protocole de recherche, fixé le 2026-11-12 avant toute mesure

**Mandat :** propriétaire, 2026-11-11 (« Opération Frontier »). **Branche :** `frontier/operation`, worktree `../traider-pro-frontier`.
Ce protocole n'autorise aucun ordre sur un compte, réel ou démo. Tous les chiffres produits sont des **simulations**, jamais des promesses de gain. Le robot ATO Gold Pilot 0.3.1 Demo, sa branche et le terminal MT5 qui le porte ne sont pas touchés : **aucun lancement du terminal MT5 avant la fin de la session démo (2026-11-20)**, sauf autorisation écrite pour un terminal isolé.

Le code du laboratoire est dans `quant/src/ai_trader_optimizer/frontier/`. Il ne modifie aucun module scellé (`backtest`, `research`, `strategies`, `risk`) et n'ajoute aucune dépendance.

## 1. Ce qui est déjà connu, et ce que cela interdit de conclure
- **XAUUSD 2020-2024** a servi à S1, S2, S3, H1, H3, au Donchian d'ATO Gold, aux robots commerciaux et à une exploration des régimes (`mt5/V03_ROADMAP.md`). Ce n'est **pas** un échantillon vierge.
- **XAUUSD 2025 → 2026-10** a servi aux répétitions du Pilot et à `ATO_Baseline`. Non vierge.
- **XAUUSD 2015-2019** : seuls la couverture et le spread ont été vus. Le 2026-11-11, les horodatages de 2024 ont été lus pour la pause quotidienne. Aucun prix de 2015-2019 n'a été lu.
- **Le chercheur est un modèle de langage** qui connaît l'histoire générale des marchés jusqu'à mi-2026 (hausse de l'or, cycles du bitcoin). Aucun découpage historique ne supprime ce biais : **seul un test prospectif est vraiment vierge.**
- Résultats négatifs conservés : EXP-0001 à EXP-0007. Aucune de ces règles n'est « re-réglée » ici ; une variante est un nouvel essai, compté.

## 2. Jeux de données et rôle des périodes
Les bornes sont fixées **à l'ingestion, avant toute lecture de prix** de la période. Le chargeur refuse techniquement une période scellée sans enregistrement de descellement dans le registre.

| Jeu | Source | DEV (exploration, optimisation) | SEL (scellée, une fois) | VAL (scellée, une fois) | STRESS (peut rejeter, jamais valider) |
|---|---|---|---|---|---|
| `XAUUSD_M1_mqdemo` | exports M1 du serveur MetaQuotes-Demo, locaux | 2020-01-01 → 2024-12-31 | 2017-01-01 → 2019-12-31 | 2015-01-01 → 2016-12-31 | 2025-01-01 → 2026-10-31 |
| tout nouveau jeu (crypto, forex, indices) | source publique dont les conditions permettent la recherche, notée dans le manifeste | premiers 50 % de l'historique | 25 % suivants | 20 % suivants | derniers 5 %, au moins 6 mois |

- **DEV** sert à tout : criblage, optimisation, walk-forward interne. Un résultat DEV n'est jamais une preuve.
- **SEL** et **VAL** ne servent qu'à des **candidats gelés** (règles, paramètres, coûts et code figés, empreinte enregistrée). Un passage par candidat, sans retouche. **Au plus 3 candidats par jeu de données pour toute la mission.**
- L'ouverture d'une période scellée est **annoncée dans le rapport qui la précède** et exécutée au tour suivant, pour laisser au propriétaire le temps de s'y opposer.
- EURUSD 2017 et USDJPY 2019 (une seule année chacun) : insuffisants pour un découpage ; ils ne servent qu'aux tests du chargeur.

## 3. Simulation
Deux simulateurs déterministes, sans regard vers le futur (test automatique : modifier les barres futures ne change aucune décision passée).
- **Par trades** (intrajournalier) : décision à la clôture d'une barre de signal, entrée à l'ouverture de la barre de base suivante ; stop, objectif et sortie horaire suivis sur les barres de base (M1 pour l'or). Stop et objectif dans la même barre : **le stop gagne**. Ouverture au-delà du stop : exécution à l'ouverture. Une position à la fois par stratégie et par actif.
- **Par positions** (journalier, tendance, ciblage de volatilité) : position décidée à la clôture, appliquée à la barre suivante.
- **Taille normalisée pour comparer :** 0,5 % du capital risqué par trade au stop (capital non composé), ou 10 % de volatilité annualisée ciblée pour les stratégies par positions.

## 4. Coûts (décisions prises sur le scénario « stressé »)
| Scénario | Or (XAUUSD) | Autres actifs |
|---|---|---|
| nominal (rapporté) | spread enregistré de la barre M1 (**minimum de la minute, optimiste**) | spread ou frais de la source |
| **stressé (décide)** | spread enregistré × 2,5, plus 0,05 $ de glissement par ordre au marché ; swap × 1,5 pour toute nuit tenue | coûts du courtier de détail documentés × 1,5, fixés dans le manifeste du jeu avant mesure |
| sévère (rapporté) | spread × 4, glissement 0,30 $ par côté | coûts × 3 |

Les ticks réels n'existent localement que depuis 2025-05 : le spread payé à l'ouverture des séances est donc sous-estimé avant cette date. C'est une **limite connue**, compensée par le multiplicateur et rapportée.

## 5. Hypothèses
- Chaque famille d'hypothèses a une **fiche pré-enregistrée** dans `quant/frontier/hypotheses/`, datée et commitée **avant son premier essai** : mécanisme supposé, source, règle, grille de paramètres, comparateur simple à battre.
- Les sources de la littérature sont citées ; une source citée de mémoire est marquée « à vérifier ».
- Les heures de séance sont calculées en **heure de New York** par conversion de fuseau (le serveur est en `Europe/Athens`, la pause suit New York), ce qui règle le décalage de changement d'heure relevé pour EXP-0008.
- L'apprentissage automatique n'est utilisé que s'il bat une règle simple hors échantillon. Aucun modèle ne peut modifier une limite de risque.

## 6. Comptabilité des essais
- **Un essai = une configuration évaluée sur DEV.** Chaque essai est **réservé dans le registre chaîné** (`quant/frontier/registry/trials.jsonl`, ajout seul, empreinte de chaque ligne liée à la précédente) avant son exécution, puis complété par son résultat. Un résultat négatif n'est jamais effacé ni réécrit.
- Budget : au plus 300 configurations par famille et par jeu au criblage, au plus 200 de plus pour l'optimisation d'un candidat. Tout dépassement est un écart daté, écrit ici avant d'être fait.
- Le nombre d'essais entre dans le **Sharpe déflaté** (Bailey et López de Prado) et dans le test de **White (Reality Check)** par bootstrap stationnaire.

## 7. Critères, fixés maintenant
**Pour devenir candidat (sur DEV, coûts stressés), tous doivent tenir :**

| # | Critère | Seuil |
|---|---|---|
| D1 | Taille de l'échantillon | ≥ 150 trades, ou ≥ 60 changements de position pour une stratégie lente |
| D2 | Significativité | t ≥ 2,5 sur rendements journaliers (erreur type de Newey-West) **et** Sharpe déflaté ≥ 0,90 avec N = tous les essais du jeu |
| D3 | Stabilité temporelle | net > 0 sur ≥ 60 % des années et sur chaque moitié de DEV |
| D4 | Comparateurs | au-dessus du 95ᵉ centile d'un placebo (mêmes instants, sens aléatoire, 1 000 tirages) et au-dessus de l'actif détenu à exposition égale |
| D5 | Plateau de paramètres | ≥ 70 % des configurations voisines (un pas de grille) ont net > 0 et t ≥ 1,0 |
| D6 | Walk-forward ancré, paramètres rechoisis chaque année dans la grille | net hors échantillon > 0 et t ≥ 1,5 |
| D7 | Coûts | net > 0 au scénario sévère |
| D8 | Risque | drawdown maximal ≤ 12 % et pire jour ≤ 3 %, à la taille normalisée |

Classement des candidats : Sharpe déflaté, puis simplicité (moins de paramètres), puis facilité d'exécution. **Si aucun ne passe, aucun gagnant n'est fabriqué.**

**Sur SEL (une fois, candidat gelé) :** net stressé > 0 ; t unilatéral au seuil 5 % / m, m étant le nombre de candidats promus sur ce jeu (1,645 ; 1,96 ; 2,13) ; net > 0 sur ≥ 2 tiers des années ; au-dessus du 90ᵉ centile du placebo ; D8.
**Sur VAL (une fois, si SEL passe) :** net stressé > 0 et t ≥ 2,4 sur SEL et VAL réunies.
**STRESS :** un net stressé négatif ou un drawdown > 12 % rejette.

Verdicts : `rejeté`, `inconclusif`, `candidat DEV`, `passe SEL`, `passe VAL`. **Aucun de ces verdicts ne signifie « rentable ».** Le plus haut ne donne droit qu'à un essai prospectif en démo, sur autorisation écrite.

## 8. Des trois validations à l'éligibilité au réel
| Validation | Preuve exigée | État au 2026-11-12 |
|---|---|---|
| Statistique | `passe VAL`, puis prospectif | aucune stratégie |
| Technique | robot compilé, protections et redémarrages testés dans le Strategy Tester | Pilot 0.3.1 seulement, sur une stratégie sans avantage démontré |
| Opérationnelle | session démo réconciliée, incidents simulés | session du 16 au 20 novembre à venir |

Aucune ne remplace les deux autres. Le passage au réel n'est jamais automatique et ne fait pas partie de ce mandat.

## 9. Écarts
Tout écart à ce protocole est écrit ci-dessous, daté, **avant** d'être exécuté.

**Écart n° 1, 2026-11-12, après le criblage n° 1 de l'or (378 essais, aucun candidat) et avant tout nouvel essai.**
- **Constat.** Le critère D2 calculait le Sharpe déflaté avec la variance *observée* des Sharpe des essais. Cette variance est gonflée par les 136 configurations que les coûts rendent nettement négatives (t ≤ −2) : le maximum « attendu par chance » montait à 3,08 de Sharpe annualisé, un seuil qu'aucune stratégie réelle ne franchit. Avec la variance théorique d'un Sharpe estimé sous l'hypothèse nulle (1/T), ce maximum vaut 1,31.
- **Ce que cela ne change pas.** Aucun verdict du criblage n° 1 : le meilleur essai a t = 2,195 (< 2,5) et un Sharpe déflaté de 0,20 avec la variance théorique (< 0,90). Zéro candidat dans les deux cas.
- **Correction, pour les essais à venir seulement.**
  - Le Sharpe déflaté est calculé avec la variance théorique 1/T. Il est **rapporté et sert au classement** ; il n'est plus éliminatoire.
  - D2 devient : **t ≥ 2,5 et Reality Check de la famille p ≤ 0,10.**
- **Pourquoi.** Le contrôle des fausses découvertes repose sur SEL puis VAL, périodes scellées, avec au plus 3 candidats par jeu et un seuil corrigé du nombre de candidats. DEV ne sert qu'à choisir ces trois essais. Un filtre impossible à franchir sur DEV rendrait SEL et VAL inutiles, sans rien protéger de plus.
- **Limite assumée.** Cet écart est décidé après avoir vu des résultats : il est donc signalé au propriétaire, qui peut le refuser. Les seuils de SEL et de VAL restent inchangés.

**Décision du propriétaire, 2026-11-12 : l'écart n° 1 est REFUSÉ.** Il ne fait pas partie du protocole.
- **Les verdicts officiels restent ceux du protocole d'origine :** D2 = t ≥ 2,5 **et** Sharpe déflaté ≥ 0,90 calculé avec la variance observée des Sharpe des essais. Le juge (`lab.evaluate`) est revenu à cette règle.
- **La variante de l'écart n° 1 est conservée comme analyse exploratoire,** étiquetée comme telle dans chaque rapport (`exploratory_*`). Elle ne donne droit à aucune période scellée et ne peut pas rendre une stratégie admissible.
- **Cause du problème dans l'estimateur.** La formule de Bailey et López de Prado suppose des essais centrés sur zéro sous l'hypothèse nulle. Ici, les coûts déplacent la moyenne de nombreux essais très en dessous de zéro : la variance entre essais mélange alors le bruit d'estimation et la dispersion des coûts, ce qui surestime le « maximum attendu par chance ». La bonne définition n'est pas tranchée ici.
- **Suite.** L'estimateur est soumis à un audit indépendant, qui doit proposer une définition **sur des arguments de principe et sur données synthétiques, sans voir les résultats de la mission.** Toute correction passera par un nouvel écart, daté, validé par le propriétaire avant usage.


**Écart n° 2 — PROPOSÉ le 2026-11-12, NON APPLIQUÉ, en attente de la décision du propriétaire.**
Il vient de l'audit indépendant (`reports/2026-11-12_AUDIT_INDEPENDANT.md`), mené sur données synthétiques, sans vue sur les résultats de la mission. Tant qu'il n'est pas validé, **les verdicts officiels restent ceux du protocole d'origine**.

| Point | Protocole d'origine | Proposition de l'audit | Effet |
|---|---|---|---|
| 2a. Sharpe déflaté (D2) | variance observée des Sharpe des essais | variance théorique 1/T, N = tous les essais du jeu ; **critère gardé éliminatoire à 0,90** | moins sévère que l'origine, plus sévère que l'écart n° 1 refusé |
| 2b. Plateau (D5) | tout voisin à un pas de grille | voisins sur les axes ordonnés seulement, sens opposé exclu, nombre minimal de voisins | moins sévère |
| 2c. Placebo (D4) | sens aléatoire aux mêmes instants | sens conservé, instants décalés ; excès sur la dérive testé et non comparé | **plus sévère** pour les règles acheteuses |
| 2d. Portefeuille | moyenne des actifs qui cotent | poids fixes d'un tiers ou calendrier commun ; placebo aux mêmes poids ; N cumulé sur les jeux | à refaire sous une nouvelle étiquette |
| 2e. Reality Check | statistique brute | version studentisée (Hansen SPA ou maximum des t) | plus puissante |

Aucun essai enregistré ne change de verdict avec 2a : le meilleur Sharpe déflaté sur variance théorique est de 0,33, pour un seuil de 0,90.

**Corrections déjà faites, qui ne touchent aucun critère** (défauts de garde, d'intégrité et de calendrier) : constats 2, 6, 7 et 8 de l'audit. Les essais déjà enregistrés ne sont pas remesurés.
