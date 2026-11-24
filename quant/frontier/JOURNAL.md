# Opération Frontier — journal de mission

Mandat du propriétaire : 2026-11-11. Échéance visée : 2026-11-25. Branche `frontier/operation`, worktree `../traider-pro-frontier`.
Ce journal dit où en est la mission, ce qui est décidé et ce qui bloque. Les chiffres sont des simulations.

## État au 2026-11-12 (soir)
| Livrable du mandat | État |
|---|---|
| A. Laboratoire quantitatif | **fait, audité** : `quant/src/ai_trader_optimizer/frontier/` ; audit indépendant sans défaut critique, corrections de garde et d'intégrité faites ; 23 tests |
| B. Recherche expérimentale | **en cours** : 52 fiches d'hypothèses, 1 512 essais (or, BTC, ETH, portefeuille), tous enregistrés |
| C. Optimisation et validation | **non commencé** : aucun candidat, donc aucune période scellée ouverte |
| D. Robots | **robot générique fait** : spécification Python testée (26 tests d'incidents), portage MQL5 `ATO_Frontier_EA` compilé dans un environnement MT5 isolé ; **jamais exécuté dans le Strategy Tester** (pas de compte dans l'environnement isolé) ; stratégie de référence sans avantage démontré |
| E. Sécurité opérationnelle | **moteur de risque indépendant fait et testé** (`frontier/risk.py`, `AtoFrontierRisk.mqh`) ; documents `mt5/FRONTIER_ROBOT.md` et `mt5/BROKER_CHECKLIST.md` |
| F. Bibliothèque | **à jour** : EXP-0009 (or), EXP-0010 (crypto), EXP-0011 (portefeuille) |
| G. Package pour Thybor | **première version** : `python3 mt5/frontier_package.py` assemble sources et documents (aucun binaire, aucune donnée) ; lettre d'accompagnement `mt5/FRONTIER_PACKAGE_LISEZMOI.md` |
| H. Bilan final | classement et décision d'éligibilité au 2026-11-13 : `reports/2026-11-13_CLASSEMENT_ET_ELIGIBILITE.md` (aucune stratégie éligible) ; bilan final à produire le 25 novembre |

## Résultats à ce jour
- **Aucun candidat** sur 1 512 essais pré-enregistrés : or 378, BTC 378, ETH 378, portefeuille à réglage unique 378 (EXP-0011, inconclusif).
- **En portefeuille,** la bande de bruit reste positive dans ses 12 configurations (Reality Check p = 0,063), mais sa meilleure configuration plafonne à t = 1,95 pour un seuil de 2,5.
- **Idées classées négatives sur les trois actifs :** fenêtres horaires, momentum de fin de séance, balayage du range asiatique par Londres, extrêmes de la veille.
- **Piste commune, non significative par configuration :** bande de bruit (momentum intrajournalier), positive dans 35 cas sur 36.
- **2026-11-13, bande de bruit fidèle à la publication (EXP-0012) : rejetée.** 12 configurations, t de −0,71 à +0,28. La piste commune ne tenait qu'à mon adaptation à stop fixe : elle est déclassée.
- **2026-11-13, tendance sur 7 paires de change (EXP-0013) : rejetée.** Règle publiée : t = 0,93 sur 1999-2012 ; reculs courts négatifs.
- **Total au 2026-11-13 : 1 532 essais pré-enregistrés, aucun candidat.**
- **Pistes isolées :** momentum Asie → Londres sur l'or (t = 2,20) ; balayage de fin de New York sur ETH (t = 2,52) ; Bollinger sur BTC (t = 2,67, ne survit pas au coût sévère).

## Décisions prises sous le mandat
| Date | Décision | Raison |
|---|---|---|
| 2026-11-12 | Aucun lancement du terminal MT5 avant le 2026-11-21 | c'est l'environnement de la session démo du 16 au 20 novembre ; les robots de la mission seront compilés et testés ensuite, ou plus tôt sur autorisation d'un terminal isolé |
| 2026-11-12 | Laboratoire dans un nouveau paquet, sans toucher aux modules scellés | les empreintes de code des runs existants restent valides |
| 2026-11-12 | Séances calculées en heure de New York | règle le décalage de changement d'heure relevé pour EXP-0008 (point B2) |
| 2026-11-12 | Écart n° 1 du protocole **refusé par le propriétaire** | verdicts officiels selon le protocole d'origine ; la variante reste une analyse exploratoire étiquetée ; estimateur soumis à un audit indépendant, sans vue sur les résultats |
| 2026-11-12 | Second terminal MT5 autorisé par le propriétaire, **s'il est réellement isolé** | compilation, tests techniques et Strategy Tester seulement ; aucun ordre ; sinon ne pas ouvrir MT5 et documenter |
| 2026-11-12 | Toute donnée dont la licence n'autorise pas explicitement l'usage commercial est réservée à la recherche personnelle | décision du propriétaire |
| 2026-11-12 | Données crypto de l'archive publique Binance, hors git | conditions vérifiées : recherche personnelle hors production permise ; usage commercial exclu |
| 2026-11-19 | **Dérogation écrite du propriétaire à la règle 2 (identifiants)** : le terminal isolé peut se connecter à un compte MetaQuotes-Demo fourni par lui | le testeur exige un compte connecté ; connexion avec le **mot de passe investisseur (lecture seule, aucun ordre possible)** ; identifiant hors du dépôt, dans un fichier supprimé 12 s après le démarrage ; jamais dans un journal ni un commit. Le propriétaire est invité à changer ce mot de passe, qui est passé par la conversation |
| 2026-11-19 | Strategy Tester sur un symbole personnalisé `XAUUSD.F` fait des données DEV du laboratoire | le robot MQL5 et la spécification Python reçoivent exactement les mêmes cotations : tout écart est une erreur d'implémentation |
| 2026-11-19 | Moteur de risque 0.2.0 : plafond de lots ouverts, ordres par jour, connexion, autorisation de trader, âge du signal | exigences du propriétaire (volumes, ordres en double, déconnexions) imposées par le code |

## Contamination des périodes réservées (2026-11-25)
- **EXP-0014 (Armand V5.2, branche `armand/v5.2`)** a mesuré des futures BTCUSDT et ETHUSDT du 2025-10-01 au 2026-10-31. **La période de validation crypto de Frontier (2024-08 → 2026-04) est donc consultée pour 2025-10 → 2026-04 sur BTC et ETH**, par d'autres règles et sur un autre instrument, mais sur le même marché. Toute candidate future de Frontier sur BTC ou ETH devra exclure cette sous-période de sa validation, ou la déclarer. Aucun résultat de Frontier n'est modifié.

## Blocages et questions ouvertes
1. **Données forex, indices, actions :** aucune source locale. Deux voies : exporter l'historique du serveur MT5 après le 20 novembre (ou avant, sur un terminal isolé autorisé), ou une source publique journalière pour les stratégies lentes.
2. **Coûts réels des CFD crypto et de l'or chez un courtier cible :** les chiffres utilisés sont des ordres de grandeur. Il faut la fiche de conditions d'un courtier réel.
3. **Revue de littérature interrompue** par la limite d'usage : les sources des fiches sont citées de mémoire, marquées « à vérifier ».
4. **Écart n° 2 du protocole, proposé par l'audit indépendant, en attente de la décision du propriétaire** (Sharpe déflaté sur variance théorique gardé éliminatoire, plateau, placebo, portefeuille).
5. ~~Strategy Tester dans l'environnement isolé~~ **levé le 2026-11-19** : voir `verification_2026-11-19/RAPPORT_VERIFICATION.md`, section 3.
6. **Simulation « 50 € → 3 000 € en deux jours » :** n'a jamais existé, confirmé par le propriétaire le 2026-11-19.
7. **Branche du robot démo :** modifications non commitées d'un autre agent (session Codex du 2026-11-11, 14 h 44) dans la copie principale ; `mt5/` et le binaire démo sont intacts ; à ranger par le propriétaire.
8. **Statut commercial du projet :** si les robots sont vendus ou loués, les données Binance ne peuvent plus servir.

## Prochaines étapes
1. Bande de bruit : version plus fidèle à l'article (stop suiveur), pré-enregistrée, peu de configurations. La mesure en portefeuille est faite (EXP-0011).
2. Tendance diversifiée à pas journalier, avec ciblage de volatilité (simulateur par positions déjà écrit).
3. Refaire la mesure en portefeuille (constat 5 de l'audit) une fois l'écart n° 2 tranché.
4. Si un candidat passe D1 à D8 : annonce au propriétaire, puis ouverture de SEL au tour suivant.
5. Moteur de risque indépendant et robot de recherche MQL5, compilés après la session démo.
