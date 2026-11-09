# KB-002 — Dossier de recherche « performance trading » du 2026-11-08

**Source.** `docs/research/2026-11-08-performance-trading/` (160 fichiers, non suivi par git). Le propriétaire l'attribue à Hermes. Le dossier le confirme indirectement : deux rapports citent le script `~/.hermes/skills/research/grounded-citations/scripts/sources.py`. Aucun fichier ne le déclare explicitement.

**Portée déclarée par le dossier lui-même.** Recherche documentaire : aucun test, aucun backtest, aucune preuve de rentabilité. Les communautés (Reddit, MQL5, ForexFactory) sont des témoignages non audités.

**Empreintes (SHA-256, 16 premiers caractères).** `01_ETAT` ce320ce78966c4de ; `02_DONNEES` 27122f0e7fae49a3 ; `03_PROTOCOLE` 49be8d3f1b996bcf ; `04_BACKLOG` 199cd4877e1c8c4b ; `science/REPORT` 4d1b09cfdf768345 ; `regulatory_execution/REPORT` 7f52aace24e04fc1 ; `communities/REPORT` 0f9918f55f47c453.

## Affirmation → état du projet → exact ? → décision

| Affirmation | État du projet | Exact ? | Décision pour la v0.3 |
|---|---|---|---|
| Momentum temporel sur 58 instruments, persistance de 1 à 12 mois (Moskowitz et al. 2012) | jamais testé à cette échelle | **vérifié** dans `science/fulltext_06.txt`, lignes 27-28 ; portefeuille diversifié de futures, pas l'or seul | H1 et H2, comme hypothèses ; aucune validation transférée |
| Surprises d'annonces → sauts de moyenne conditionnelle (Andersen et al. 2002) | jamais testé | **vérifié** dans `science/fulltext_08.txt`, lignes 41-42 ; 1992-1998, sans preuve de gain après coûts | H6, avec faible attente |
| Ciblage de volatilité : résultats moins favorables en conditions réalisables (Cederburg et al. 2020, contre Moreira & Muir) | jamais testé | repris du rapport, **non relu ligne à ligne** | H3 jugée comme contrôle du risque, contre une simple réduction fixe |
| Le spread minimal de la minute n'est pas un coût d'entrée | déjà mesuré : 2,5 fois plus en ticks réels (`quant/docs/MT5_TEST_BASELINE_2026.md`) | exact | stress de coûts obligatoire |
| Une période déjà vue n'est plus vierge, 2026 comprise | déjà admis pour 2026 ; étendu à 2020-2025 | exact | découpage du protocole v0.3 |
| Pas de seuil universel de trades ; dépendance à prendre en compte | la v0.2 utilisait 50 trades et un t par trade | exact | statistique sur rendements journaliers, bootstrap par blocs |
| Martingale et moyenne à la baisse à écarter comme raccourcis | confirmé par nos propres mesures | exact | H5 ne les adopte pas : elle mesure si le gain survit à une borne dure |
| Risque nominal de 0,25 % de `ATO_Gold_EA` | le code à jour utilise **0,5 %** | **périmé** | ignoré |
| Points B-E du nouvel EA (nouvelle cotation au réessai, trade fractionné, redémarrage, données figées) | A traité ; B à E non testés à ce jour | à reproduire | prérequis de toute démo, repris dans la feuille de route |
| Fonctions calendrier MQL5 dans le testeur | **non vérifié** par le dossier | inconnu | table statique de dates pour H6, à sources officielles |

## Retenu / écarté
**Retenu :** contrat de données point-in-time, stress de coûts, registre de tous les essais, verdict rejeté / inconclusif / candidat, final jamais consulté avant gel, futur observé sans retouche.
**Écarté pour l'instant :** DSR et PBO comme tampons de validation (les six hypothèses ne forment pas une matrice de variantes) ; meta-labeling et apprentissage automatique, faute de signal primaire ; macro lente (D2), faute de données point-in-time ; consensus d'annonces, sans archive.
