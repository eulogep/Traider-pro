# AI Trader Optimizer — bilan consolidé au 2026-11-25 (version technique)

**Nature des chiffres.** Tout est simulé : laboratoire Python ou Strategy Tester de MetaTrader 5. **Aucun ordre n'a été envoyé à un compte, réel ou démo, par l'agent.** Aucune stratégie n'est présentée comme rentable : aucune n'a passé une validation indépendante.

## 1. Expériences et configurations, sans double comptage
| Famille | Expériences | Configurations distinctes | Mesures | Verdict |
|---|---|---|---|---|
| Robots ATO sur MT5 : S1, S2, S3 (v0.2), H1, H3 (v0.3), Donchian ATO Gold v0.1.1 / Pilot | EXP-0001 à 0005, EXP-0007 | 6 | 25 passages du Strategy Tester | tous rejetés |
| Robots commerciaux de Thybor : Gold Grid V3.70, X V4.1, Gold EA | EXP-0006 | 208 réglages | 208, plus les passages de validation et de contrôle | rejetés (liquidation en 2026, exposition non bornée) |
| Laboratoire Frontier : or, BTC, ETH, portefeuille, change | EXP-0009 à 0013 | **390 jeux de règles** | **1 532 essais** (les mêmes règles sur plusieurs marchés) | 0 candidat ; EXP-0011 inconclusif |
| Armand V5.2 : 5 versions et 8 sensibilités | EXP-0014 | 13 | 26 (moteurs 5.2.0 et 5.2.1) | rejetée |
| Armand, diagnostic | EXP-0015 | 27 passages d'ablation de la même stratégie | 27, plus 1 reproduction | stratégie archivée |
| Balayage de New York sur l'or | EXP-0008 | — | 0 (proposée, jamais lancée) | — |
| **Total** | **14 expériences exécutées, 1 proposée** | **617 configurations de stratégies, plus 27 variantes de diagnostic** | **≈ 1 818 mesures** | **aucune stratégie validée** |

**Non comptés comme expériences de stratégie :**
- **la campagne de calibration** (`quant/research_campaign`), qui mesure la fiabilité de la méthode de validation sur 22 scénarios synthétiques, avant et après correction ;
- **les 13 passages techniques** d'ATO Frontier dans le testeur (stratégie de référence, contrôle de la mécanique) ;
- **les comparaisons** entre le moteur Python et le robot de base sur MT5 (`ATO_Baseline`).

## 2. Résultats positifs observés, et leurs limites
| Observation | Limite |
|---|---|
| Balayage de fin de New York sur l'ETH (`b1e3afc7`) : +27 % en 4,6 ans, 6 années positives sur 6, drawdown de 3,8 points | t = 2,52 ; seule de sa famille ; famille indiscernable du hasard (p = 0,29) |
| Bollinger sur le BTC (`c3088596`) : t = 2,67, le meilleur des 1 532 essais | perd au coût sévère ; 60 % des réglages voisins échouent |
| Momentum Asie → Londres sur l'or : +13 % en 5 ans, positif au coût sévère | près de 3 ans sans nouveau sommet ; t = 2,20 |
| Bande de bruit en portefeuille : n'échoue qu'à la significativité | la règle publiée d'origine ne donne rien ; mesure en portefeuille à refaire |
| ATO Gold Pilot, répétitions 2025 et 2026 : +636 $ et +347 $ | périodes non vierges ; −805 $ en 2023 et −380 $ en 2024 |
| S1 : 4 années positives sur 5 | ne fait pas mieux que la dérive haussière de l'or |
| Robots à grille : 196 réglages positifs sur 196 en 2023-24 | liquidés le 2026-07-30 |
| Armand avant coûts : +1,27 % de ROI par trade | intervalle frôlant zéro ; coûts 3,2 fois plus élevés |

## 3. Composants développés
Le détail et l'audit des doublons sont dans `docs/architecture/CONSOLIDATION_2026-11-25.md`.
- **Moteur v0.5 et application** : backtest, Risk Guardian, validation hors échantillon, catalogue intègre, API, interface React, audit d'EA, lecteur de rapports MT5.
- **Laboratoire Frontier** :
  - données à périodes scellées ;
  - simulateur d'intentions à trois niveaux de coûts ;
  - statistiques (t de Newey-West, Sharpe déflaté, placebo) ;
  - registre chaîné ;
  - 13 familles de règles ;
  - robot générique Python et moteur de risque.
- **ATO Frontier EA 0.2.0** (MQL5) et sa chaîne de test isolée : symbole personnalisé, comparaison trade par trade, scénarios.
- **ATO Armand** : simulateur de futures à marge isolée (funding, liquidation, ordres au repos), machine à états, Telegram, FX Mate, étude Vantage, import d'historique.
- **Bibliothèque de recherche** :
  - 12 ressources, 12 concepts, 15 expériences ;
  - 12 enseignements (`07_KNOWLEDGE_BASE/ENSEIGNEMENTS_2026-11-25.md`).
- **Plateforme** (nouveau) :
  - `intake` (ressource → spécification, ambiguïtés, squelette, brouillon de protocole) ;
  - `signals` (signaux indépendants de la stratégie) ;
  - procédure d'import anonymisé.

## 4. Robots
| Robot | Compilé | Exécuté dans le Strategy Tester | Sur un compte |
|---|---|---|---|
| ATO_Gold_EA v0.1.1, v0.2 (S1-S3), v0.3 (H1, H3) | oui | oui | non |
| ATO_Gold_Pilot 0.3.0 / 0.3.1 | oui | oui (tests de protections et de redémarrage) | **variante démo autorisée du 16 au 20/11 ; aucune session observée** |
| ATO_Baseline, ATO_ExportBars ; robots de tests unitaires (GoldCore, PilotCore, SignalsV02) | oui | oui | non |
| **ATO_Frontier_EA 0.2.0** | oui | **oui : 13 passages ; 142 trades identiques au centime à la spécification Python** | non |
| Robots commerciaux de Thybor (tiers) | fournis compilés | oui (autorisé le 2026-11-08, testeur seulement) | non |

## 5. Tests réalisés
- **Python :** la suite de la branche de consolidation est relancée à chaque commit. Le nombre exact figure dans le message de remise. Les suites de la copie principale (Vitest, parcours e2e) n'ont pas été relancées depuis les branches de recherche.
- **MQL5 :** compilation à 0 erreur ; tests de verrous lus dans les sources ; scénarios du testeur (drawdown, limite journalière, plafond de lots, ordres par jour, limites invalides, mauvaise devise, arrêt d'urgence, état corrompu, redémarrage).
- **Contrôle préalable du Pilot :** 22 sur 22, binaire `0b034b77…` inchangé.

## 6. Erreurs découvertes et corrigées
| Date | Erreur | Correction |
|---|---|---|
| 2026-11-04 | La validation déclarait un avantage à tort quand les signaux arrivaient en rafales (17,6 % au lieu de 5 %) | correction v0.4.1. **Reste un défaut connu** sur les résultats corrélés dans le temps (`KNOWN_LIMITATIONS.md`) |
| 2026-11 | Erreur de capitalisation dans une sensibilité de la campagne | passage invalidé, conservé sous un nom `INVALID_…` |
| 2026-11-08 | **Incident de sécurité :** des identifiants démo publiés par un `git add -A` enchaîné à un push | nouveau compte démo, indexation fichier par fichier, `secret_scan.py` avant chaque commit |
| 2026-11-12 | Défauts de garde, d'intégrité et de calendrier dans Frontier (audit indépendant) | corrigés ; séances en heure de New York |
| 2026-11-19 | Audit : « 199 configurations auraient vidé un compte réel » | corrigé : unité de recherche à taille fixe, ruine analysée à part |
| 2026-11-19 | Testeur MT5 : paramètres non transmis par `[TesterInputs]` ; minuteur d'une seconde ; début de journée sur le minuteur ; ATR haut-bas au lieu du true range | fichier `.set`, minuteur de 60 s, journée à la première cotation, true range |
| 2026-11-24/25 | Armand : liquidation testée avant le stop (139 liquidations fictives) ; liquidation plus proche que le stop non vérifiée | moteurs 5.2.1 et 5.2.2, anciens résultats conservés |
| 2026-11-25 | Documents : chiffres Vantage présentés comme officiels ; capacité FX Mate non documentée | corrigés et datés |

## 7. Utilisable aujourd'hui
- **Pour la recherche :** les simulateurs Frontier et Armand, la bibliothèque et l'intégration rapide, le testeur MT5 isolé, l'import d'historique.
- **Pour un robot :** ATO Frontier 0.2.0 et son moteur de risque, **dans le testeur seulement.**
- **Pour les signaux :** le module générique et l'adaptateur FX Mate, **en canal simulé seulement.**
- **Pour l'application :** le moteur v0.5 et son interface.

## 8. Blocages avant toute utilisation financière réelle
1. **Aucune stratégie n'a d'avantage démontré** sur des données jamais consultées. C'est le blocage principal, et il ne se règle pas par du code.
2. **Conditions réelles de Vantage non vérifiées** : symboles crypto, lots, marges, levier, spreads, frais de nuit (`mt5/BROKER_CHECKLIST.md`).
3. **FX Mate :** gabarit, ordres limites, objectifs multiples, break-even, clôtures, annulations et règle de taille non confirmés.
4. **Aucune validation en démo :** la session Pilot n'a pas été observée, et aucune variante démo de Frontier n'est écrite ni autorisée.
5. **Petit capital :** à 50 €, les lots minimaux des CFD ne permettent pas de respecter une règle de risque de 0,5 à 1,4 % par trade. Ce calcul repose sur des hypothèses Vantage non vérifiées.
6. **Décisions du propriétaire en attente :**
   - écart n° 2 du protocole Frontier ;
   - fusion éventuelle des branches ;
   - changement du mot de passe du compte démo utilisé pour le testeur isolé.
7. **Toute exécution sur un compte exige une autorisation écrite**, pour une version, un compte et une période.
