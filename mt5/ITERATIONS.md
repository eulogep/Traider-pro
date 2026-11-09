# Journal des itérations d'ATO Gold EA

Une ligne par version, remplie **depuis les fichiers de run** (`results/gold/*.json`), jamais de mémoire. Un chiffre
absent signifie que le run n'a pas eu lieu.

| Version | Stratégie ou changement | Compilation | Trades exécutés | Résultat simulé | Drawdown équité | Décision |
|---|---|---|---|---|---|---|
| v0.1.0 | Cassure Donchian H1 + tendance EMA H4, stop 2 ATR, objectif 3 ATR, risque 0,5 % | 0 erreur, 1 avertissement (format de version) | **187** (2024), **100** (2023, plus aucune entrée après le 18 juillet) | **−379,82 $** (2024), **−805,16 $** (2023) | **7,52 %** (2024), **9,87 %** (2023) | **Techniquement fonctionnel, non rentable sur les deux années.** Conservé comme référence. Défaut trouvé : clôtures refusées répétées à chaque tick |
| v0.1.1 | Une seule modification, sans effet sur la stratégie : attente après une clôture refusée | 0 erreur, 1 avertissement (format de version) | **187** (2024), **100** (2023) | **−379,82 $** (2024), **−805,16 $** (2023) | **7,52 %** (2024), **9,87 %** (2023) | Vérifiée : base identique à v0.1.0 sur les deux années, 13 scénarios de protection et 36 tests du cœur réussis, au plus une clôture refusée par minute (59 refus sur le scénario `time_exit`). Techniquement fonctionnelle, non rentable sur les périodes évaluées |
| Pilot 0.3.0 | Même stratégie que v0.1.1, avec panneau, fichier d'état, courbe de capital, journal d'ordres, reprise après redémarrage, plafond de 0,10 lot, contrôle du contrat | 0 erreur, 1 avertissement | **187** (2024), **100** (2023), identiques à v0.1.1 ; répétition en ticks réels **133** (2025-05 à 12), **125** (2026) | **−379,82 $**, **−805,16 $** ; répétitions +635,68 $ et +346,51 $, périodes non vierges | **7,52 %**, **9,87 %** ; répétitions 4,01 %, 6,24 % | **Prêt pour la démo, techniquement fonctionnel, rentabilité NON démontrée.** 13 protections et 12 contrôles de redémarrage réussis. En attente d'autorisation écrite |
| v0.2.0 | Trois hypothèses du protocole `V02_PROTOCOL.md`, même stop, objectif, risque et protections : S1 séance asiatique, S2 repli dans la tendance, S3 cassure du range | 0 erreur, 1 avertissement | S1 **245 / 249**, S2 **269 / 258**, S3 **183 / 187** (2023 / 2024) | S1 **+163,53 / +655,68 $**, S2 **+600,53 / −913,43 $**, S3 **−59,14 / +187,73 $** | S1 **6,29 / 2,73 %**, S2 **4,13 / 9,63 %**, S3 **9,57 / 6,41 %** | **Abandonnées toutes les trois : aucune ne remplit les 9 critères, aucune amélioration démontrée.** Techniquement fonctionnel. Détail : `RESEARCH_V02.md` |

## v0.1.0, premier run dans MetaTrader 5 (2026-11-08)
XAUUSD, M15, chaque tick (modèle 0), du 2024-01-01 au 2024-12-31, 10 000 USD, 1:100, qualité d'historique 100 %, 38 025 509
ticks. Serveur MetaQuotes-Demo, dans le testeur uniquement. Empreinte du source : `fee7cc9c5ba8be5c`.

| Pièce (`results/gold/`, hors Git) | SHA-256, début |
|---|---|
| `gold_base_2024.htm`, rapport MT5 | `d7a0b9cf722cbd97` |
| `gold_base_2024_journal.csv`, journal du robot | `42e00f3df055ddca` |
| `gold_core_tests.txt`, tests des règles dans MT5 : **36 réussis, 0 échec** | `e9ad343dab26077d` |

### Preuve : transactions complètes, lignes brutes du rapport MT5
```
Orders
2024.01.02 08:00:00  ordre 2  XAUUSD buy   0.06/0.06  S/L 2066.33  T/P 2086.90  filled  ATO-GOLD 0.1.0
2024.01.03 14:00:00  ordre 4  XAUUSD sell  0.06/0.06  S/L 2054.94  T/P 2036.82  filled  ATO-GOLD 0.1.0

Deals
2024.01.02 08:00:00  deal 2  buy   in   0.06  2074.56           ATO-GOLD 0.1.0
2024.01.02 14:03:41  deal 3  sell  out  0.06  2066.16  -50.40   sl 2066.33
2024.01.03 14:00:00  deal 4  sell  in   0.06  2047.69           ATO-GOLD 0.1.0
2024.01.03 16:11:05  deal 5  buy   out  0.06  2036.81  +65.28   tp 2036.82
```

Vérification à la main de la première : ATR 4,11 ; stop à 2 ATR = 8,23 $ ; 0,06 lot × 8,23 $ × 100 onces = 49,38 $, pour
50,00 $ permis ; 0,07 lot donnerait 57,61 $, refusé. Sortie à 2066,16, soit 0,17 $ sous le stop.

### Contrôles : 31 sur 31
| Point demandé | Constat |
|---|---|
| Compilation | 0 erreur |
| Ouverture automatique | 187 entrées, toutes avec le commentaire du robot |
| Clôture | 187 sorties : 105 au stop, 62 à l'objectif, 19 par le robot (16 fin de semaine, 2 durée, 1 limite journalière), 1 par le testeur en fin de période |
| SL et TP placés | 187/187 dans le tableau Orders du rapport, tous du bon côté du prix |
| Calcul des lots | recalculé depuis le rapport : 0 dépassement, 0 lot trop petit sur 187. De 0,01 à 0,10 lot. Risque prévu : de 0,26 % à 0,499 %, médiane 0,439 % |
| Restrictions | jamais plus d'1 position ; limites d'entrées par jour respectées ; aucune entrée pendant les 13 pauses ni après la limite journalière |
| Journal | 682 lignes ; heure, lots, stop et objectif identiques au rapport MT5 pour les 187 entrées |
| Concordance MT5 | 23/23 entre les opérations et le résumé du rapport |

Comme aucun stop n'a de garantie d'exécution exacte, la pire perte réalisée est de −50,40 $ (0,504 % du dépôt) pour un
maximum prévu de 0,5 %.

### Refus et protections vus sans panne injectée
| Événement | Nombre |
|---|---|
| Signaux refusés (271), raisons : `MAX_POSITIONS` | 214 |
| `DAILY_LOSS_BUDGET` | 37 |
| `MAX_TRADES_PER_DAY` | 35 |
| `LOSS_STREAK_PAUSE` | 31 |
| `BEFORE_WEEKEND` | 24 |
| `STALE_SIGNAL_BAR` | 4 |
| `NO_ADDING_TO_LOSERS` | 1 |
| Pauses après 4 pertes consécutives | 13 |
| Limite journalière le 2024-10-31 à 15:50:40 : équité 9 443,07 pour 9 538,59 en début de journée, position clôturée à −42,61 $ | 1 |
| Refus du serveur : code 10018 « market closed », à 23:00 les 2024-04-02, 04-11 et 07-31 | 3 |

Un signal peut être refusé pour plusieurs raisons à la fois. Les 3 refus du serveur ont été journalisés, sans nouvelle
tentative ; le robot a continué au signal suivant, mais ces 3 signaux ont été perdus. Voir plus bas : aucune exécution
n'a lieu entre 23:00 et 23:59 sur l'ensemble des runs.

### Résultat financier simulé : perdant
Net **−379,82 $** (−3,80 %), 187 trades, 40,64 % de gagnants, facteur de profit 0,916, gain moyen 54,82 $, perte moyenne
−40,95 $. Swap total −30,36 $. Drawdown : équité 7,52 %, solde 7,10 %. 5 mois positifs sur 12 :

| Janv. | Févr. | Mars | Avr. | Mai | Juin | Juil. | Août | Sept. | Oct. | Nov. | Déc. |
|---|---|---|---|---|---|---|---|---|---|---|---|
| −283,41 | −297,90 | +201,57 | +296,69 | −105,77 | −23,14 | −70,33 | −198,06 | −101,62 | +25,04 | +168,57 | +8,54 |

Le lecteur de rapports classe ce run `RISK_SIGNS` pour un seul signal : la position fermée par le testeur en fin de
période (+2,40 $). Le résultat reste optimiste : pas de commission ni de glissement sur ce serveur, et un spread de modèle 0.

### Comparaison, 2024, mêmes conditions
| | ATO Gold EA v0.1 | Gold Grid V3.70, réglage du rapport de référence (`InpAutoLotsValue=3`) |
|---|---|---|
| Net | −379,82 $ | +16 376,25 $ |
| Trades | 187 | 494 |
| Gagnants, recalculé depuis les opérations | 40,64 % | 77,94 % (MT5 affiche 78,14 % : il compte comme gagnant un trade clôturé à 0,00 $) |
| Facteur de profit | 0,916 | 3,735 |
| Drawdown équité | 7,52 % | 20,54 % |
| Lots ouverts au maximum | 0,10 | 3,51 |
| Positions simultanées au maximum | 1 | 9 |
| Pire trade | −50,40 $ | −376,66 $ |
| Jours de perte (clôtures) | 87 | 0 |
| Clôtures : stop / objectif / robot sans motif | 105 / 62 / 19 | 0 / 0 / 494 |
| Comportements détectés | aucun lié à la stratégie | empilement, moyenne à la baisse |

**Lecture.** Sur 2024, V3.70 gagne nettement plus que notre robot, et notre robot perd. Une seule année ne classe pas les
deux : V3.70 a aussi été liquidé sur 2026 avec 91,62 % de drawdown, alors que son résultat de 2024 n'en montre rien. Notre
robot n'a pas été testé sur 2026. L'algorithme de V3.70 reste inconnu : ce tableau décrit ce qu'il a fait, pas pourquoi.
La comparaison avec X V4.1 et Gold EA est plus bas.

### Décision
- **Prouvé** : le robot ouvre, gère et clôture des positions de façon autonome dans MT5, avec un risque explicite.
- **Non prouvé** : la rentabilité. Rien ici n'indique un avantage ; les limites restent à observer entièrement.
- **Suite** : aucune modification de la stratégie avant le run de 2023 et les 13 scénarios de protection.

## v0.1.0, seconde année et protections (2026-11-08)
Mêmes conditions, seconde pause de la grille autorisée par le propriétaire. Source `fee7cc9c5ba8be5c`, tous les fichiers
conservés dans `results/gold/v0.1.0/` avec `SHA256SUMS`.

### Base 2023 : le robot cesse d'entrer après le 18 juillet
Net **−805,16 $**, 100 trades, 34 % de gagnants, facteur de profit 0,706, drawdown équité **9,87 %**, solde 9,71 %, tous les
contrôles passent. 1 mois positif sur 7 : janvier −212,55, février −5,54, mars +236,72, avril −349,50, mai −84,33, juin
−166,92, juillet −223,04.

**Ce résultat ne couvre pas l'année.** Dernière entrée le 2023-07-18 à 18:00, dernière clôture le lendemain à 14:18. À ce
niveau de drawdown, le risque d'un trade dépasse ce qui reste du budget de 10 % : `DRAWDOWN_BUDGET` refuse alors chaque
signal jusqu'au 2023-12-28 (212 refus au total). Sans position, l'équité ne bouge plus, donc le blocage est **définitif**. Le
robot se comporte comme s'il avait atteint sa limite, mais le journal n'écrit aucun `HALT`. C'est conforme à la
spécification et protecteur ; cela signifie aussi que le robot ne se remet jamais d'une telle série sans intervention.

### Protections : chacune vue en action, 13 scénarios sur 2024
| Protection | Réglage du scénario | Preuve dans le journal |
|---|---|---|
| Arrêt d'urgence programmé | date dans une position ouverte | `HALT EMERGENCY_STOP` le 2024-01-02 à 09:00, position clôturée, 0 entrée ensuite |
| Arrêt d'urgence par fichier | fichier présent au départ | `HALT EMERGENCY_STOP` au premier tick utile, 0 trade |
| Perte journalière sur l'équité | limite 0,10 %, budget neutralisé par panne injectée | 134 déclenchements, le premier à 9 989,92 $ pour 10 000 $ |
| Budget journalier | limite 0,20 % | 461 signaux refusés, 0 trade |
| Drawdown maximal | limite 0,30 %, budget neutralisé par panne injectée | `HALT MAX_DRAWDOWN` à 9 983,50 $, position clôturée, 0 entrée ensuite |
| Pertes consécutives | 1 perte, pause 48 h | 72 pauses, aucune entrée pendant une pause |
| Durée de détention | 2 h | 1 674 demandes de sortie, dont 1 464 refusées pendant l'heure sans exécution |
| Fin de semaine et positions simultanées | stops lointains, risque 2 % | 48 clôtures du vendredi, 388 refus `MAX_POSITIONS` |
| Entrées par jour | 1 par jour, détention 1 h | 269 refus `MAX_TRADES_PER_DAY` |
| Spread | maximum 0 | 461 refus, 0 trade |
| Lot minimal | dépôt de 100 USD | 461 refus, 0 trade, jamais d'arrondi vers le haut |
| Erreurs d'exécution | stops invalides injectés | 5 refus 10016, puis `HALT EXEC_ERRORS`, 0 trade |
| Position sans stop | ordre sans stop injecté | 219 clôtures `SL_MISSING` immédiates |

Les réglages abaissés et les pannes injectées forcent le déclenchement : ils prouvent le mécanisme, pas le comportement
aux réglages par défaut. Aux réglages par défaut, les runs de base n'ont pas atteint le drawdown maximal, et n'ont vu ni arrêt d'urgence, ni spread trop large, ni lot minimal, ni arrêt après erreurs, ni position sans stop.

**Correction d'un contrôle.** Le premier passage donnait 11 scénarios réussis et 2 échecs (`time_exit`, `max_trades_day`,
« 2 positions simultanées »). Le rapport MT5 montre au plus 1 position : la clôture est écrite dans le journal après la
nouvelle entrée du même tick. La limite reste 1. Le contrôle ne compte plus une position dont la clôture du même tick a
abouti, et un contrôle plus strict mesure les positions sur l'ordre des transactions du rapport MT5. Ces 2 runs ont été
recontrôlés depuis leurs fichiers, sans nouveau test, et passent.

### Défaut trouvé : clôture refusée répétée à chaque tick
- **Fait mesuré** : sur les 15 runs, **aucune entrée ni clôture entre 23:00 et 23:59, heure serveur**, alors que des
  cotations arrivent encore. Tous les refus 10018 tombent à cette heure-là. Les entrées restent sans nouvelle tentative.
- **Défaut** : une clôture demandée pendant cette heure était retentée à chaque tick : 1 464 refus dans `time_exit`, 8 142
  dans `max_trades_day`, jusqu'à 3 345 en un seul épisode de 59 minutes. Acceptable nulle part sur un vrai serveur.
- **Sans effet sur les runs de base** : 0 clôture refusée sur 2023 et 2024.
- **La position n'est jamais abandonnée** : le robot retente jusqu'à la clôture et elle garde son stop. Mais un arrêt
  d'urgence déclenché pendant cette heure ne peut aboutir qu'à la réouverture.

### Comparaison, 2024 et 2023, mêmes conditions (fichiers d'essais)
| 2024 | Net | Trades | PF | DD équité | Lots max | Dernier trade |
|---|---|---|---|---|---|---|
| ATO Gold EA v0.1.0, modèle 0 | −379,82 | 187 | 0,916 | 7,52 % | 0,10 | 2024-12-30 |
| V3.70, rapport de référence (3/0), modèle 0 | +16 376,25 | 494 | 3,735 | 20,54 % | 3,51 | 2024-12-20 |
| V3.70, réglage enregistré (6/6), modèle 0 | +55 794,41 | 492 | 3,666 | 38,97 % | 14,48 | 2024-12-20 |
| X V4.1, même valeur (3/0), modèle 0 | +18 762,20 | 484 | 4,207 | 20,17 % | 3,87 | 2024-12-26 |
| X V4.1, réglage enregistré (6/6), modèle 0 | +65 720,03 | 481 | 4,046 | 39,37 % | 16,80 | 2024-12-26 |
| Gold EA, réglage enregistré (0,1/1,5/30), **modèle 1** | −9 048,63 | 2 060 | 0,630 | 95,69 % | 3,21 | 2024-12-30 |

| 2023 | Net | Trades | PF | DD équité | Lots max | Dernier trade |
|---|---|---|---|---|---|---|
| ATO Gold EA v0.1.0, modèle 0 | −805,16 | 100 | 0,706 | 9,87 % | 0,09 | 2023-07-19 |
| V3.70, rapport de référence (3/0), modèle 0 | +7 544,50 | 356 | 4,590 | 10,42 % | 1,56 | 2023-12-26 |
| X V4.1, même valeur (3/0), modèle 0 | +10 384,38 | 365 | 5,745 | 9,19 % | 2,24 | 2023-12-26 |

**Lecture.** Sur 2023 et 2024, V3.70 et X V4.1 gagnent nettement et ATO Gold EA perd. Leurs gains viennent avec de
l'empilement et de la moyenne à la baisse (jusqu'à 10 entrées dans une série sur X V4.1 en 2024), et V3.70 a été liquidé sur
2026 avec le réglage de référence. Gold EA perd presque tout son dépôt sur 2024 avec son réglage enregistré ; il est testé
en modèle 1, donc la comparaison n'est pas à conditions strictement égales. Rien ici ne prouve qu'un de ces robots soit
rentable à l'avenir. Le seul avantage observé d'ATO Gold EA est sa perte bornée : c'est une limite de risque, pas une
performance.

## v0.1.1, modification écrite avant son run (2026-11-08)
**But** : ne plus envoyer une clôture refusée à chaque tick. **Changement** : après un refus, attente de
`InpCloseRetrySeconds` (60 s) si le marché est fermé, 1 s sinon, puis nouvelle tentative jusqu'à la clôture. **Prévision
vérifiable** : le run de base donne exactement le même résultat que v0.1.0 sur 2023 et 2024, puisque aucune clôture n'y est
refusée ; `time_exit` et `max_trades_day` passent à au plus une tentative par minute. Si la base change, la version est à
réexaminer. Résultats de v0.1.0 conservés dans `results/gold/v0.1.0/`.

## Pause de la grille pour ce run
Autorisée par le propriétaire le 2026-11-08, avec `grid_pause.py`. Durée 118 s : gel juste après l'essai 83
(`grid_v370_2023_InpAutoLotsValue5_InpDDMode6`), aucun essai suivant lancé. À la reprise, le même processus a écrit
l'essai attendu (`grid_v370_2024_InpAutoLotsValue5_InpDDMode6`, rapport valide). Les enregistrements antérieurs sont
identiques à la copie prise avant la pause, et l'ordre du plan est respecté. Seul effet : le champ `seconds` de cet essai
vaut 169 s, car il inclut la pause. Aucun critère de la grille ne l'utilise.

## v0.1.0, avant le premier run
- **Date** : 2026-11-08. Écrite et compilée pendant que la grille des robots commerciaux occupait le testeur.
- **Choix sans aucun résultat du robot** : risque par trade porté de 0,25 % à 0,5 %, parce qu'à 0,25 % le lot minimal interdit
  tout stop de plus de 25 $ sur 10 000 USD.
