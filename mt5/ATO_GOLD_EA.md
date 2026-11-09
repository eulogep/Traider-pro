# ATO Gold EA — spécification

Robot MQL5 écrit de zéro, sans lien avec les `.ex5` commerciaux. Il tourne entièrement dans le Strategy Tester, sans
l'API Python.

**État réel et résultats** : voir [`ITERATIONS.md`](ITERATIONS.md). Au 2026-11-08, v0.1.0 a ouvert et clôturé 187 positions
sur 2024 (−379,82 $ en simulation) et 100 sur 2023 (−805,16 $, plus aucune entrée après le 18 juillet) : **techniquement
fonctionnel, non rentable sur ces périodes**. Chaque protection a été vue en action. Une preuve de fonctionnement n'est pas une
preuve de rentabilité.

| Fichier | Rôle |
|---|---|
| `experts/ATO_Gold_EA.mq5` | le robot : ordres, protections, journal |
| `experts/AtoGoldCore.mqh` | règles de décision pures : aucun ordre, aucun fichier, aucun accès au marché |
| `experts/ATO_GoldCore_Tests.mq5` | tests unitaires de ces règles, exécutés dans le testeur |
| `run_gold.py` | compile, lance les scénarios, contrôle chaque run, compare aux robots commerciaux |
| `behaviour.py` | comportement observé d'un robot d'après son rapport MT5 |
| `demo/ATO_Gold_EA_demo.patch` | variante démo, **non appliquée** : voir [`DEMO_PROCEDURE.md`](DEMO_PROCEDURE.md) |

## 1. Stratégie de référence
Une cassure de canal de Donchian dans le sens d'une tendance d'unité supérieure. C'est une hypothèse à tester : **rien
n'indique à ce stade qu'elle soit rentable**. Elle est retenue parce qu'elle est simple à énoncer, reproductible et
sans regard vers le futur.

Tout se calcule sur des bougies **clôturées**. La décision se prend au premier tick d'une nouvelle bougie H1.

| | Achat | Vente |
|---|---|---|
| Tendance (dernière H4 clôturée, EMA 50) | clôture > EMA et EMA en hausse | clôture < EMA et EMA en baisse |
| Signal (dernière H1 clôturée) | clôture > plus haut des 20 H1 précédentes | clôture < plus bas des 20 H1 précédentes |
| Stop | entrée − 2 × ATR14 H1 | entrée + 2 × ATR14 H1 |
| Objectif | entrée + 3 × ATR14 H1 | entrée − 3 × ATR14 H1 |

La bougie du signal est exclue du canal. Des données manquantes ou un historique trop court donnent « pas de décision ».

**Paramètres.** 20, 50, 14, 2 et 3 sont des valeurs courantes, fixées avant tout test et non optimisées. Elles restent
modifiables en entrée du robot.

## 2. Risque
- **Taille** : 0,5 % de l'équité au stop, calculée avec `OrderCalcProfit`, sans valeur de contrat écrite en dur.
  Arrondie **vers le bas**. Sous le lot minimal, l'entrée est **refusée**, jamais arrondie vers le haut.
- **Pas de martingale, pas de grille** : la taille ne dépend que de l'équité actuelle et de la distance du stop. Le robot
  n'ajoute jamais à une position perdante.
- **Pourquoi 0,5 % et non 0,25 %** : sur 10 000 USD, 0,25 % ne permet le lot minimal (0,01 lot, soit 1 once) que pour un
  stop d'au plus 25 $. Choix fait avant le premier run, sans aucun résultat du robot.

## 3. Protections
Chaque protection a un scénario qui **doit la voir se déclencher**. Si elle ne se déclenche pas, le scénario échoue.

| Protection | Valeur par défaut | Effet | Scénario |
|---|---|---|---|
| Perte journalière, sur l'**équité** à chaque tick | 1 % | clôture tout, plus d'entrée jusqu'au lendemain (serveur) | `daily_loss` |
| Budget journalier, risque prévu inclus | 1 % | entrée refusée | `daily_budget` |
| Drawdown depuis le pic, sur l'**équité** à chaque tick | 10 % | clôture tout, arrêt définitif | `drawdown` |
| Budget de drawdown, risque prévu inclus | 10 % | entrée refusée | tests unitaires |
| Positions simultanées | 1 | entrée refusée | `weekend_exit` |
| Entrées par jour | 2 | entrée refusée | `max_trades_day` |
| Lots ouverts | 1,0 | entrée refusée | tests unitaires |
| Pertes consécutives | 4 | pause de 48 h | `loss_streak` |
| Spread à l'entrée | 100 points | entrée refusée | `spread` |
| Taille sous le lot minimal | — | entrée refusée | `min_lot` |
| Durée de détention | 72 h | clôture | `time_exit` |
| Fin de semaine | vendredi 20 h (entrées), 22 h (clôture), heure serveur | refus, clôture | `weekend_exit` |
| Position sans stop | — | clôture immédiate | `missing_stop` |
| Ordre refusé | retentatives seulement si le prix a changé (3 essais) ; arrêt après 5 échecs de suite | arrêt | `exec_error` |
| Clôture refusée | nouvelle tentative jusqu'à la clôture : après 60 s si le marché est fermé, après 1 s sinon | attente | `time_exit` |
| Arrêt d'urgence (fichier `ATO\EMERGENCY_STOP` ou date programmée) | — | clôture tout, arrêt définitif | `emergency_file`, `emergency_time` |

**Leçon de V3.70** : son solde paraissait stable alors que l'équité s'effondrait. Les limites sont donc évaluées sur
l'équité, à chaque tick, et pas seulement sur les pertes clôturées.

Les scénarios `daily_loss`, `drawdown`, `exec_error` et `missing_stop` utilisent `InpDiagFault`, une injection de panne
à 0 par défaut. Sans elle, le budget de risque refuse l'entrée avant que la limite dure soit atteinte, et cette limite ne
pourrait jamais être observée. Toute autre valeur que 0 est refusée hors du testeur par la variante démo.

## 4. Journal des décisions
Un CSV par run, dans les fichiers communs de MT5 puis `results/gold/`. Une ligne par décision : `time_server, event,
direction, reason, lots, price, sl, tp, spread_pts, risk_usd, equity, balance, atr, trend, detail`.

| Événement | Sens |
|---|---|
| `START`, `END` | réglages complets, compteurs finaux |
| `ENTERED`, `REJECTED` | signal exécuté, ou refusé avec **toutes** ses raisons |
| `EXIT_REQUEST`, `CLOSED` | clôture demandée par le robot ; clôture effective avec sa cause MT5 |
| `PROTECTION`, `HALT` | protection déclenchée ; arrêt définitif |
| `EXEC_ERROR` | refus du serveur avec son code |

## 5. Contrôle d'un run
`run_gold.py` écrit `results/gold/<run>.json`, lié au code par une empreinte du source. Il échoue si :
- le journal est incomplet, ou le robot n'a pas tradé alors que le scénario l'exigeait ;
- une entrée n'a pas de stop ou d'objectif, ou dépasse le risque ou le plafond de lots ;
- une limite de positions ou d'entrées par jour est dépassée ;
- une entrée suit un arrêt, ou une limite journalière le même jour, ou tombe dans une pause ;
- le rapport MT5 ne compte pas autant de trades que le journal, ou contient un stop-out.

Le verdict suit vos règles :

| Résultat | Formulation |
|---|---|
| Aucun trade | « aucun trade : le robot n'a rien fait sur cette période, ce n'est pas un succès » |
| Perte ou résultat nul | « techniquement fonctionnel, non rentable sur la période évaluée » |
| Gain | « techniquement fonctionnel, résultat simulé positif sur cette période (ni validation, ni promesse) » |

## 6. Données et discipline
- **Développement : 2023 et 2024**, aux mêmes conditions que la grille des robots commerciaux : XAUUSD, M15, chaque tick
  (modèle 0), 10 000 USD, 1:100.
- **2025 et 2026 sont réservées** à une version gelée, testée une seule fois. `run_gold.py` refuse ces années.
- **Une variante est une hypothèse** (suivi de tendance, retour à la moyenne, cassure, filtre de volatilité, protection
  des séries de pertes, adaptation de la taille) :
  - une seule modification par version, avec ce qu'elle cherche à améliorer, écrits **avant** le run ;
  - mêmes données, mêmes conditions, puis périodes indépendantes ;
  - pas de grille de centaines d'essais ;
  - on ne retient pas une variante parce qu'elle affiche le plus gros bénéfice : le nombre d'essais est compté, et le
    drawdown et la stabilité entre années pèsent autant que le gain.
- **Statuts** : aucune transition sans preuve. La version gelée reste une configuration candidate tant qu'elle n'a pas
  passé 2025 et 2026 ; le statut « fonctionnel sur compte démo » exige votre autorisation explicite.

## 7. Ordre d'exécution quand le testeur est libre
Aucun de ces lancements ne démarre tant que la grille tourne : `run_gold.py` le refuse. Une pause sûre existe
(`python3 mt5/grid_pause.py pause`, puis `resume`) ; elle gèle la grille juste après un essai enregistré et ne tue rien.

| # | Commande | Ce que cela établit |
|---|---|---|
| 1 | `python3 mt5/run_gold.py core` | **fait** : 36 réussis, 0 échec, dans MT5 |
| 2 | `python3 mt5/run_gold.py run base --year 2024` | **fait** : premier historique réel, 187 transactions, 31/31 contrôles |
| 3 | `python3 mt5/run_gold.py run base --year 2023` | **fait sur v0.1.1** : 100 transactions, aucune entrée après le 18 juillet, identique à v0.1.0 |
| 4 | `python3 mt5/run_gold.py protections` | **fait sur v0.1.1** : chaque protection observée en action |
| 5 | `python3 mt5/run_gold.py compare --year 2024` puis `--year 2023` | comparaison à V3.70 et aux deux autres robots |
| 6 | `cd quant && .venv/bin/python ../mt5/behaviour.py --year 2024` | fréquence, regroupement, lots, pertes extrêmes, clôtures |
| 7 | Sélection puis validation des robots commerciaux (`OPTIMIZATION_PLAN.md`) | application du plan, sans le modifier |
| 8 | Version gelée d'ATO Gold EA sur 2025, puis 2026, une seule fois | comparaison directe à V3.70 sur 2026 |

Les réglages enregistrés dans le terminal (6/6 pour X V4.1, 0,1/1,5/30 pour Gold EA) sont déjà dans la grille : aucun
lancement supplémentaire n'est nécessaire pour les étapes 5 et 6. Gold EA n'y est testé que sur 2024, en OHLC M1 et non en chaque tick. Cette différence reste
signalée dans les tableaux, car la comparaison n'est pas strictement à conditions égales.

## 8. Reproduire
```bash
python3 mt5/run_gold.py compile                               # MetaEditor seul : aucun terminal, possible pendant un test
(cd quant && .venv/bin/python -m pytest -q tests/test_mt5_experts.py)
python3 mt5/run_gold.py check gold_base_2024                  # recontrôle un run terminé depuis ses fichiers
```

## 9. Limites connues
- **Simulation optimiste** : pas de commission ni de glissement sur ce serveur, et le spread du modèle 0 vient des
  bougies M1 (le minimum de la minute). Seul le modèle 4 reflète le spread réellement payé, et les ticks réels ne sont
  disponibles localement que depuis 2025-05.
- **Serveur MetaQuotes-Demo** : ce n'est pas le courtier du trader pilote.
- **Granularité** : à 0,01 lot près, le risque effectif peut être très inférieur à la cible. En forte volatilité, les
  entrées sont refusées (`SIZE_BELOW_MIN_LOT`) : une année chère en volatilité peut donner peu de trades. Le journal le
  montre.
- **Reprise après coupure** : une H1 précédente trop ancienne bloque l'entrée (`STALE_SIGNAL_BAR`), donc pas d'entrée à
  la réouverture du lundi ni, en général, à la première heure après la pause quotidienne.
- **Heure sans exécution** : sur les 15 runs, aucune entrée ni clôture entre 23:00 et 23:59 (heure serveur), alors que des
  cotations arrivent. Un signal de 23:00 est refusé par le serveur (10018) et perdu ; il compte dans les erreurs d'exécution
  consécutives. Un arrêt d'urgence déclenché à ce moment n'aboutit qu'à la réouverture, et la position garde son stop.
- **Blocage définitif par le budget de drawdown** : près de 10 % de drawdown, le risque d'un trade dépasse le budget restant et
  chaque signal est refusé. Sans position, l'équité ne bouge plus : le robot ne trade plus, sans écrire de `HALT` (cas de 2023,
  à partir de juillet).
- **Pas de filtre d'actualité économique.**
- **Avertissement de compilation** : MetaEditor signale un format de version « incompatible avec MQL5 Market ». Sans
  effet : le robot n'est pas destiné à y être publié.
