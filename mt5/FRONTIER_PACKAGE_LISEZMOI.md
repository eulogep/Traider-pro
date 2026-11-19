# ATO Frontier 0.2.0 — à lire avant tout

Thybor, voici ce que contient ce dossier, ce qu'il prouve et ce qu'il ne prouve pas.

## En une phrase
C'est un **robot de trading générique pour MetaTrader 5, avec son moteur de protection du capital**, qui ne fonctionne pour l'instant **que dans le Strategy Tester**. Il ne contient **aucune stratégie gagnante** : nous en avons testé 1 532 variantes sur l'or, le bitcoin, l'ether et le change, et aucune n'a passé nos critères.

## Ce que vous pouvez faire avec
- Installer le robot et le lancer dans le Strategy Tester : `PROCEDURES_TEST_ET_ARRET.md`, sections 1 à 3.
- Lire son journal, `ATO\frontier_journal.csv` dans le dossier commun du terminal. Chaque décision y est écrite, refus compris, avec sa raison.
- L'arrêter en urgence : créer le fichier `ATO\FRONTIER_HALT` (section 4 du même document).

Attaché à un graphique en dehors du testeur, le robot **refuse de démarrer**. C'est voulu.

## Ce qu'il protège, par le code
| Protection | Réglage par défaut |
|---|---|
| Perte maximale par trade, d'où la taille est calculée | 0,5 % du capital (plafond : 2 %) |
| Perte maximale par jour, risque ouvert inclus | 2 % : tout est fermé, reprise le lendemain |
| Perte maximale depuis le plus haut du compte | 10 % : arrêt jusqu'à une remise à zéro à la main |
| Renfort d'une position perdante | **jamais** : ni grille, ni martingale ; une position par instrument |
| Lots ouverts au total | 1,0 au plus : la taille est réduite, jamais augmentée |
| Ordres envoyés par jour | 6 au plus, même après un redémarrage |
| Ordre en double, réponse perdue | jamais renvoyé ; la position est retrouvée à la réconciliation |
| Terminal déconnecté, cotation périmée, signal en retard | aucune entrée |
| Position sans stop chez le courtier | fermée immédiatement |
| Compte réel | refusé |

**Un stop n'est pas une garantie.** Sur un écart de cours (gap), la perte peut dépasser ce qui était prévu. Terminal éteint, seules les protections posées chez le courtier restent actives.

## Ce qui est prouvé, et ce qui ne l'est pas
| | État |
|---|---|
| Le robot compile | oui, 0 erreur |
| Sa logique résiste aux incidents (refus, coupure, redémarrage, ordre en double) | oui, en simulation : 29 tests |
| Il a tourné dans le Strategy Tester | **oui, depuis le 19 novembre 2026**, sur l'or : ses opérations sont comparées, transaction par transaction, à notre simulation (`resultats_testeur/`) |
| Ses protections fonctionnent dans le testeur | voir `resultats_testeur/scenarios.json` : drawdown, limite journalière, plafonds, arrêt d'urgence, redémarrage, refus de démarrer |
| Il a tourné sur un compte démo | **non** |
| Sa stratégie de démonstration gagne de l'argent | **non** : c'est une référence technique, déjà rejetée dans nos tests |
| Une de nos stratégies est prête pour un compte | **non, aucune** |

**Techniquement compatible avec un compte ne veut pas dire financièrement validé.**

## Avant de risquer un seul euro
1. **Une stratégie qui passe nos tests sur des données jamais consultées.** Nous n'en avons pas. Les cinq meilleures pistes historiques et leurs risques sont dans `VERIFICATION_2026-11-19.md`, section 5.
2. **Les conditions réelles de votre courtier** : spreads aux heures de trading, commissions, frais de nuit, tailles minimales, niveaux de stop. La liste des informations à relever est dans `BROKER_CHECKLIST.md`.
3. **Le robot rejoué dans le testeur avec l'historique de ce courtier,** puis sur un compte démo pendant plusieurs semaines, incidents compris.
4. **Un accord écrit,** pour une version, un compte et une période.

## Fichiers
| Fichier | Contenu |
|---|---|
| `ATO_Frontier_EA.mq5`, `AtoFrontierRisk.mqh` | le robot et son moteur de risque |
| `PROCEDURES_TEST_ET_ARRET.md` | installation, paramètres, test, arrêt |
| `FRONTIER_ROBOT.md` | fonctionnement détaillé |
| `VERIFICATION_2026-11-19.md` | vérifications du simulateur, de la limite de drawdown, du testeur et du moteur de risque ; cinq meilleures pistes |
| `AUDIT_PERFORMANCES_2026-11-19.md` | ce qu'ont donné les 1 532 essais et tes robots commerciaux |
| `CLASSEMENT_ET_ELIGIBILITE.md` | les stratégies testées et la décision |
| `BROKER_CHECKLIST.md` | ce qu'il faut relever chez le courtier |
| `resultats_testeur/` | comparaison avec la simulation et résultats des scénarios |
| `SHA256SUMS` | empreintes des fichiers |

Les résultats cités sont des simulations. Données : serveur MetaQuotes-Demo ; archive publique Binance (CC BY-NC-SA 4.0, usage non commercial) ; BCE.
