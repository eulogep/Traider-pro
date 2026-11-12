# Opération Frontier — criblage n° 1 de BTCUSDT et ETHUSDT (2026-11-12)

**Simulations sur la période DEV (2017-08-17 → 2022-03-31).** Aucun chiffre n'est une performance réalisable. Tableaux complets : `2026-11-12_BTCUSDT_dev_criblage_1.md`, `2026-11-12_ETHUSDT_dev_criblage_1.md`.

## Ce qui a été fait
- **Données :** barres de 5 minutes de l'archive publique de Binance, 111 fichiers mensuels par actif, somme de contrôle vérifiée pour chacun. Conservées hors git.
- **Périodes fixées avant mesure :** DEV 2017-08 → 2022-03 ; SEL 2022-04 → 2024-07 et VAL 2024-08 → 2026-04, **scellées et non ouvertes** ; STRESS 2026-05 → 2026-10.
- **Hypothèses :** les 13 familles de l'or, transposées telles quelles (mêmes règles, mêmes grilles), commitées avant le premier essai : 378 configurations par actif.

## Limites à lire avant les chiffres
- **Les coûts sont modélisés, pas observés.** L'archive n'a pas de cotations. Le spread est fixé à 4 points de base pour BTC et 6 pour ETH, multiplié par 1,5 pour décider ; le financement à 0,05 % par nuit à l'achat. Ces ordres de grandeur sont cités de mémoire : **à vérifier auprès d'un courtier MT5 réel** avant toute conclusion.
- **Le robot s'exécuterait sur un CFD crypto,** pas sur Binance : prix, spreads, week-ends et financement diffèrent.
- **Conditions de la source :** recherche personnelle hors production seulement. Un usage commercial demanderait une autre source de données.
- **DEV couvre la bulle de 2017 et celle de 2021 :** une stratégie de suivi y est favorisée.

## Résultat : aucun candidat, sur les deux actifs
| | BTCUSDT | ETHUSDT |
|---|---|---|
| Essais | 378 | 378 |
| Net > 0 au coût nominal | 135 | 127 |
| Net > 0 au coût stressé | 98 | 84 |
| Net > 0 au coût sévère | 16 | 17 |
| t ≥ 2,5 | 1 | 1 |
| t ≤ −2 | 169 | 184 |
| Candidats (D1 à D8) | **0** | **0** |

## Trois pistes, dont une commune aux trois actifs
| Piste | Or | BTC | ETH |
|---|---|---|---|
| **Bande de bruit** (momentum intrajournalier, d'après Zarattini, Aziz et Barbon 2024) : positives au coût stressé | 11 sur 12 | **12 sur 12** | **12 sur 12** |
| Reality Check de la famille | p = 0,33 | p = 0,07 | **p = 0,022** |
| Walk-forward de la famille | +7,0 %, t = 1,0 | +18,6 %, t = 1,7 | +28,7 %, t = 2,0 |
| Meilleur t d'une configuration | 1,50 | 2,12 | 2,29 |

- **Bande de bruit.** C'est la seule famille positive presque partout, sur trois actifs, avec une règle issue d'une publication. **Aucune configuration n'atteint t ≥ 2,5.** Deux réserves : sur BTC, la meilleure configuration doit 18 de ses 23 points à la seule année 2019 ; sur ETH, les meilleures ne sont positives que 3 années sur 6.
- **Balayage de fin de New York pendant l'Asie** (idée de RL-0002) : positives au coût stressé dans 52 cas sur 64 pour BTC et 42 sur 64 pour ETH. Une configuration ETH atteint t = 2,52 avec 6 années positives sur 6, mais la famille ne se distingue pas du hasard (p = 0,29) et ses voisins ne tiennent pas assez (67 % pour un seuil de 70 %).
- **Retour à la moyenne Bollinger sur BTC :** une configuration à t = 2,67, mais elle ne survit pas au coût sévère (−2,5 %) et ses voisins ne tiennent pas (40 %).

## Lecture d'ensemble, sur 1 134 essais et trois actifs
1. **Aucune stratégie n'est candidate.** Rien ne donne droit à une période scellée.
2. **Ce qui échoue partout :** les fenêtres horaires, le momentum de fin de séance, le balayage du range asiatique par Londres, les extrêmes de la veille. Ces idées peuvent être classées.
3. **Ce qui mérite un second regard, pré-enregistré :** la bande de bruit, parce que l'effet a le même signe sur trois actifs. Le test le plus sobre est **une seule règle et un seul réglage pour les trois actifs à la fois**, ce qui ajoute peu d'essais.
