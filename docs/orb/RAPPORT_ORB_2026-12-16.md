# ATO ORB Lab — rapport du 2026-12-16 (EXP-0017)

**Conclusion : aucune stratégie ORB n'est retenue.** 204 essais sur l'or, BTC et ETH ; 0 candidat. Aux coûts stressés, qui servent au verdict, la référence perd sur les dix combinaisons de marché et de séance ; aux coûts nominaux, elle perd sur neuf. Le filtre d'actualités n'apporte rien de mesurable. Tout est en simulation ; aucun ordre n'a été envoyé.

## 1. Trois niveaux à ne pas confondre
| Niveau | Ce qu'on sait |
|---|---|
| **Fait publié** | Sur ~7 000 actions américaines (2016-2023), la cassure d'ouverture **seule** rapporte 3,2 % par an, Sharpe 0,48, moins que l'indice. Le gain (41,6 % par an) vient du choix quotidien des 20 actions au volume le plus inhabituel. Commissions comptées, ni spread ni glissement ([Zarattini, Barbon et Aziz, 2024](https://www.alexandria.unisg.ch/handle/20.500.14171/122125), lu en entier) |
| **Résultat historique limité** | Pétrole brut : gain rapporté par [Holmberg et al., 2013](https://ideas.repec.org/a/eee/finlet/v10y2013i1p27-33.html) ; résumé lu seulement. Futures sur indices : [Tsai et al., 2019](https://api.crossref.org/works/10.1109/ACCESS.2019.2899177), connu par des sources secondaires, sans stop |
| **Hypothèse de transfert** | « Cela marche aussi sur l'or, le Forex ou Bitcoin » : aucune étude évaluée par des pairs trouvée. C'est ce que ce labo a testé |

Sur un seul instrument, on ne peut pas choisir chaque jour les 20 plus actifs parmi 7 000 : **le moteur du gain publié n'existe pas ici.**

**Ce n'est pas une idée neuve pour le projet.** 108 ORB par jeu avaient déjà été rejetés par Frontier (FH-01, 21, 41, 61). Les nouveaux essais s'ajoutent au compte total, qui sert à corriger la chance : 478 sur l'or, 436 sur BTC et sur ETH.

## 2. Méthode
- **Règle de base :** range des 15 premières minutes, entrée à la cassure, une par jour, stop de l'autre côté du range, objectif 2 fois le risque, sortie en fin de séance. Un facteur changé à la fois, plus deux copies de la règle publiée.
- **Données :** or M1 2020-2024 (serveur démo MetaQuotes), BTC et ETH 5 min (Binance), période de développement seulement. Les périodes scellées n'ont pas été ouvertes.
- **Risque :** 0,5 % du capital de départ par trade, sans composition. Une perte au-delà de 100 % signifie un compte vidé avant la fin.
- **Coûts :** « nominal », « stressé » (le verdict), « sévère ». Sur BTC et ETH, le spread est modélisé, pas observé.
- **Pré-enregistrement :** hypothèses commitées (`fef252a`) avant toute mesure.

## 3. Résultats
### Référence, coûts stressés
| Marché | Séance | Trades | Réussite | Profit factor | Gain moyen par trade |
|---|---|---|---|---|---|
| Or | Tokyo | 1 273 | 31 % | 0,78 | −0,154 R |
| Or | Londres | 1 274 | 28 % | 0,75 | −0,184 R |
| Or | COMEX | 1 272 | 36 % | 0,88 | −0,070 R |
| Or | New York | 1 269 | 39 % | 0,96 | −0,021 R |
| BTC | 00:00 UTC | 1 662 | 32 % | 0,91 | −0,061 R |
| BTC | Londres | 1 649 | 29 % | 0,77 | −0,162 R |
| BTC | New York | 1 642 | 33 % | 0,87 | −0,086 R |
| ETH | 00:00 UTC | 1 661 | 32 % | 0,91 | −0,062 R |
| ETH | Londres | 1 644 | 31 % | 0,85 | −0,103 R |
| ETH | New York | 1 652 | 33 % | 0,88 | −0,076 R |

R = le montant risqué sur un trade.

**L'exception aux coûts nominaux : or, séance de New York, +22,4 % sur cinq ans (t = 1,06).** Trop faible pour se distinguer de la chance, et −13,4 % dès que le spread est multiplié par 2,5 avec 0,05 $ de glissement par ordre. C'est la moins mauvaise piste du lot, pas une stratégie.

### Tous les essais
| | Or | BTC | ETH |
|---|---|---|---|
| Essais | 96 | 54 | 54 |
| Positifs, coûts nominaux | 46 | 10 | 17 |
| Positifs, coûts stressés | 11 | 8 | 10 |
| Positifs, coûts sévères | 1 | 0 | 0 |
| Meilleur t (il faut 2,5) | 0,81 | 0,65 | 0,95 |
| Meilleur Sharpe annuel | 0,36 | 0,26 | 0,35 |
| Sharpe maximal attendu **par chance** | 3,0 | 3,1 | 3,5 |
| Taux de réussite à 2 pour 1, médiane ; maximum* | 35 % ; 45 % | 32 % ; 42 % | 33 % ; 44 % |
| Candidats | **0** | **0** | **0** |

\* configurations d'au moins 150 trades. **Aucune n'atteint 50 % de réussite à 2 pour 1.**

### Ce que change chaque facteur
- **Moins mauvais dans les dix combinaisons :** un range de 30 ou 60 minutes plutôt que 5.
- **Moins mauvais dans neuf sur dix :** attendre la clôture d'une bougie de 5 minutes ; un stop à un quart de l'ATR journalier.
- **Sans effet stable :** objectif, volume relatif, VWAP, tendance, volatilité, retest. Les rares moyennes positives tiennent à peu de trades ou à une seule séance.
- **Aucun de ces changements n'a produit de candidat.**

Ces lectures sont exploratoires : les choisir après coup fabriquerait un faux gagnant.

### Avec ou sans actualités (or)
159 annonces américaines de date connue à l'avance (inflation, emploi, Fed). Témoin : le même calendrier décalé de 7 jours.

**Douze comparaisons, douze intervalles à 95 % qui contiennent zéro.** Éviter les annonces n'aide pas ; ne trader que ces jours-là non plus. Exemple : la copie de l'article à COMEX gagne +0,20 R les jours d'annonce, mais +0,25 R les jours témoins.

### Les courtes périodes trompent
Même règle, or, séance de Londres, jusqu'à fin 2024 :

| 1 jour | 2 jours | 1 semaine | 2 semaines | 1 mois | 3 mois | 6 mois | 1 an | 5 ans |
|---|---|---|---|---|---|---|---|---|
| +1,0 % | +2,0 % | +0,5 % | +0,9 % | −4,6 % | −1,8 % | −8,3 % | −27,3 % | **−117,1 %** |

### Exécution dégradée (or, New York, référence)
Net −13,4 % sur cinq ans. Spread × 5 : −165,8 %. Glissement × 10 : −133,2 %. Entrée retardée de 5 minutes : −21,5 %. Stop exécuté une heure trop tard : −16,4 %. Déconnexion avec sortie 24 h plus tard : −3,9 %.

### Petits capitaux (or 2024, lot minimal supposé de 0,01, New York, référence)
| Capital | Trades possibles à 0,5 % de risque | à 1 % | Risque réel médian au lot minimal |
|---|---|---|---|
| 20 € | 0 % | 0 % | 28 % |
| 50 € | 0 % | 0 % | 11 % |
| 100 € | 0 % | 0 % | 5,6 % |
| 250 € | 1 % | 6 % | 2,3 % |
| 500 € | 6 % | 40 % | 1,1 % |
| 1 000 € | 40 % | 92 % | 0,56 % |
| 2 500 € | 97 % | 100 % | 0,22 % |
| 5 000 € et 10 000 € | 100 % | 100 % | 0,11 % ; 0,06 % |

Hypothèses : 1 lot = 100 onces, levier 1:20, 1 € = 1,10 $. **Les vraies valeurs de Vantage ne sont pas connues.**

## 4. Les quatre robots demandés
| Robot | État |
|---|---|
| A. ORB Classic | **construit et mesuré** en Python ; prototype MT5 pour le testeur |
| B. ORB + filtre d'actualités | **construit et mesuré** en Python : aucun gain. Pas porté dans MT5 |
| C. ORB News Intelligence | **non construit.** Il faudrait le consensus tel qu'il était connu avant chaque annonce. Aucune source gratuite et datée trouvée ; l'inventer rendrait le test faux |
| D. ORB Adaptive | **non construit**, selon la règle écrite d'avance : il n'y a aucun candidat à adapter |

## 5. Prototype MetaTrader 5
`mt5/experts/ATO_ORB_Classic.mq5` refuse de démarrer hors du Strategy Tester. Comparaison avec Python sur 2024 :

| Réglage | Entrées identiques | Même cause de sortie | Python | MT5 |
|---|---|---|---|---|
| New York, référence | 255 sur 255 | 98,8 % | −17,5 R | −13,2 R |
| Londres, règle publiée | 249 sur 249 | 99,6 % | −26,8 R | −26,2 R |

Le testeur utilisait les bougies d'une minute, pas les ticks réels. L'accord prouve que les deux programmes appliquent la même règle ; il ne prouve pas que la règle gagne.

## 6. Le reste des livrables ORB
- **Signaux Telegram simulés :** `quant/orb_lab/reports/signaux_telegram_simules_2024-12-02.txt`. Aucun message envoyé ; chaque entrée rappelle que la méthode est rejetée.
- **Configuration Vantage : bloquée.** Nom du symbole, taille du contrat, lot minimal, distance minimale des stops, spread et marge doivent être lus sur un compte démo identifié.
- **Coût d'IA à l'exécution : zéro.** Ni les robots ni les mesures n'appellent un modèle.

## 7. Limites
- Un seul fournisseur par marché ; la période s'arrête en 2024 pour l'or et en 2022 pour BTC et ETH.
- Le Forex a depuis été testé sur deux paires : EUR/USD 2017 et USD/JPY 2019, 108 essais, **rejeté lui aussi** (`RAPPORT_ORB_FOREX_2026-12-16.md`, EXP-0020). GBP/USD reste non testé, faute d'export.
- Le critère D2 est sévère : il peut manquer un avantage faible. Ici, le meilleur t vaut 0,95 : le refus ne tient pas à un seuil trop strict.

## 8. Reproduire
```bash
export ATO_FRONTIER_DIR=…/traider-pro-frontier/quant/data/frontier
cd quant
PYTHONPATH=src .venv/bin/python -m ai_trader_optimizer.orb_lab judge XAUUSD_M1_mqdemo
PYTHONPATH=src .venv/bin/python -m pytest -q tests/test_orb_lab.py tests/test_orb_mt5.py
cd .. && quant/.venv/bin/python mt5/run_orb.py test --session us     # Strategy Tester
```
Les séries des essais sont dans `quant/data/orb_lab` (hors git) ; leurs empreintes sont dans `quant/orb_lab/registry/trials.jsonl`.
