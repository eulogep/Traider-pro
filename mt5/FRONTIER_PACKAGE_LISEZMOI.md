# ATO Frontier 0.1.0 — à lire avant tout

Thybor, voici ce que contient ce dossier, ce qu'il prouve et ce qu'il ne prouve pas.

## En une phrase
C'est un **robot de trading générique pour MetaTrader 5, avec son moteur de protection du capital**, qui ne fonctionne pour l'instant **que dans le Strategy Tester**. Il ne contient **aucune stratégie gagnante** : nous en avons testé 1 532 variantes sur l'or, le bitcoin, l'ether et le change, et aucune n'a passé nos critères.

## Ce que vous pouvez faire avec
1. Copier `ATO_Frontier_EA.mq5` et `AtoFrontierRisk.mqh` dans `MQL5/Experts/ATO/` de votre terminal.
2. Compiler `ATO_Frontier_EA.mq5` dans MetaEditor (un avertissement sur le format du numéro de version est normal).
3. Le lancer dans le **Strategy Tester** : XAUUSD, H1, modèle « chaque tick », dépôt 10 000 USD.
4. Lire son journal : `ATO\frontier_journal.csv`, dans le dossier commun du terminal. Chaque décision y est écrite, refus compris, avec sa raison.

Attaché à un graphique en dehors du testeur, le robot **refuse de démarrer**. C'est voulu.

## Ce qu'il protège
| Protection | Réglage par défaut |
|---|---|
| Perte maximale par trade, d'où la taille est calculée | 0,5 % du capital |
| Perte maximale par jour | 2 % : tout est fermé, reprise le lendemain |
| Perte maximale depuis le plus haut du compte | 10 % : arrêt jusqu'à une remise à zéro à la main |
| Renfort d'une position perdante | **jamais** : ni grille, ni martingale |
| Position sans stop chez le courtier | fermée immédiatement |
| Compte réel | refusé |
| Arrêt d'urgence | créer le fichier `ATO\FRONTIER_HALT` dans le dossier commun |

Un stop n'est pas une garantie : sur un gap, la perte peut dépasser ce qui était prévu. Terminal éteint, seules les protections posées chez le courtier restent actives.

## Ce qui est prouvé, et ce qui ne l'est pas
| | État |
|---|---|
| Le robot compile | oui, 0 erreur |
| Sa logique résiste aux incidents (refus, coupure, redémarrage, ordre en double) | oui, en simulation : 26 tests |
| Il a tourné dans le Strategy Tester | **pas encore** |
| Il a tourné sur un compte démo | **non** |
| Sa stratégie de démonstration gagne de l'argent | **non** : c'est une référence technique, déjà rejetée dans nos tests |
| Une de nos stratégies est prête pour un compte | **non, aucune** |

## Avant de risquer un seul euro
1. Une stratégie qui passe nos tests sur des données jamais consultées. **Nous n'en avons pas.**
2. Le robot rejoué dans le Strategy Tester, puis sur un compte démo, incidents compris.
3. Les conditions réelles de votre courtier : la liste des informations à relever est dans `BROKER_CHECKLIST.md`.
4. Un accord écrit, pour une version, un compte et une période.

## Fichiers
| Fichier | Contenu |
|---|---|
| `ATO_Frontier_EA.mq5`, `AtoFrontierRisk.mqh` | le robot et son moteur de risque |
| `FRONTIER_ROBOT.md` | fonctionnement détaillé |
| `BROKER_CHECKLIST.md` | ce qu'il faut relever chez le courtier |
| `CLASSEMENT_ET_ELIGIBILITE.md` | les stratégies testées et la décision |
| `SHA256SUMS` | empreintes des fichiers |

Les résultats cités sont des simulations. Données : serveur MetaQuotes-Demo ; archive publique Binance (CC BY-NC-SA 4.0, usage non commercial) ; source : BCE.
