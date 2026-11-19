# ATO Frontier EA 0.2.0 — robot générique de la mission Frontier

**Statut au 2026-11-19 : TESTÉ TECHNIQUEMENT dans le Strategy Tester de l'environnement isolé**, opérations comparées transaction par transaction à la spécification Python (`quant/frontier/verification_2026-11-19/RAPPORT_VERIFICATION.md`, section 3). **Jamais exécuté sur un compte**, démo ou réel. Sa stratégie fournie (cassure Donchian) est une **référence technique sans avantage démontré** (EXP-0007 rejetée). Ce robot ne prouve aucune rentabilité.

## Ce qui existe
| Élément | Fichier | État |
|---|---|---|
| Spécification exécutable du moteur de risque | `quant/src/ai_trader_optimizer/frontier/risk.py` | testée |
| Spécification exécutable du robot (chaîne d'ordres, courtier simulé, journal) | `quant/src/ai_trader_optimizer/frontier/execution.py` | testée : 26 tests d'incidents (`quant/tests/test_frontier_robot.py`) |
| Moteur de risque MQL5, fonctions pures | `mt5/experts/AtoFrontierRisk.mqh` | compilé |
| Robot MQL5 | `mt5/experts/ATO_Frontier_EA.mq5` | compilé : 0 erreur, 1 avertissement de format de version (le même que les autres robots du projet) ; **exécuté dans le Strategy Tester** |
| Verrous lus dans la source | `quant/tests/test_frontier_mq5.py` | 9 tests |
| Outil de l'environnement isolé | `mt5/frontier_env.py` (`check`, `compile`) | utilisé |
| Pilote du testeur, import du symbole personnalisé | `mt5/frontier_tester.py`, `mt5/scripts/ATO_Frontier_ImportTicks.mq5` | utilisé |
| Comparaison avec la spécification, scénarios | `quant/.../frontier/mt5_compare.py`, `mt5/frontier_compare.py`, `mt5/frontier_scenarios.py` | utilisé |
| Installation, paramètres, procédures de test et d'arrêt | `mt5/FRONTIER_PROCEDURES.md` | |

## Chaîne d'un ordre
`signal → doublon ? → cotation fraîche → moteur de risque → état écrit avant l'envoi → ordre → confirmation → stop vérifié chez le courtier → réconciliation → journal`

- **Deux fonctions seulement parlent au courtier** (`OpenPosition`, `ClosePosition`), chacune derrière un verrou « testeur seulement ». Avec celui de `OnInit`, cela fait trois verrous.
- **Compte réel refusé par construction.** Une variante pour compte démo serait un correctif séparé, non appliqué, soumis à une autorisation écrite, sur le modèle de `mt5/demo/`.
- **Réponse perdue :** rien n'est renvoyé ; la réconciliation suivante adopte la position si elle existe.
- **Position inconnue sur le compte :** arrêt, sans toucher à cette position.
- **Position sans stop chez le courtier :** clôture immédiate, reprise à chaque cotation en cas d'échec.
- **Arrêt d'urgence :** créer le fichier `ATO\FRONTIER_HALT` dans le dossier commun du terminal ; toutes les positions du robot sont fermées et l'arrêt survit au redémarrage.

## Moteur de risque
| Règle | Valeur par défaut |
|---|---|
| Risque par trade, taille calculée depuis le stop, jamais arrondie vers le haut | 0,5 % de l'équité (plafond technique : 2 %) |
| Perte journalière, risque ouvert inclus | 2 % : clôture de tout, pause jusqu'au lendemain |
| Drawdown depuis le pic, risque ouvert inclus | 10 % : arrêt jusqu'à une remise à zéro humaine |
| Positions | 3 au plus, 1 par instrument : aucun renfort |
| Exposition globale, marge | 6 fois l'équité, 50 % de l'équité |
| Cotation périmée, spread anormal, horloge incohérente | refus |
| Série de pertes | 4 : pause jusqu'au lendemain |
| Lots ouverts, tous instruments (0.2.0) | 1,0 : la taille est réduite, jamais augmentée |
| Ordres envoyés par jour (0.2.0) | 6, réponse perdue comprise, sans remise à zéro au redémarrage |
| Terminal non connecté, trading non autorisé (0.2.0) | aucun envoi |
| Signal évalué tard (0.2.0) | refusé au-delà de 5 min après l'ouverture de sa barre |
| Début du jour serveur (0.2.0) | à la première cotation du jour, jamais sur le minuteur |

**Ce qu'aucun moteur ne garantit :** un stop est un ordre, pas une garantie. Un gap ou une panne du courtier peut clôturer bien au-delà du stop (cas testé : perte de 212 pour 200 prévus). Terminal éteint ou déconnecté, seules les protections posées chez le courtier subsistent.

## Environnement MT5 isolé
- **Emplacement :** `~/Library/Application Support/ato-frontier-mt5`, préfixe Wine distinct de celui de la session démo, créé le 2026-11-12 avec l'accord du propriétaire. Aucun fichier n'est jamais écrit dans l'environnement de la session démo : c'est contrôlé à chaque lancement.
- **Données :** symbole personnalisé `XAUUSD.F`, fait des barres M1 du laboratoire (période DEV 2023-2024).
- **Connexion :** compte MetaQuotes-Demo fourni par le propriétaire, **mot de passe investisseur (lecture seule)**, dérogation écrite à la règle 2 du 2026-11-19. Le journal du terminal confirme « trading has been disabled - investor mode ». L'identifiant reste hors du dépôt.
- **Règle d'usage :** `frontier_env.py` et `frontier_tester.py` refusent de lancer quoi que ce soit si un terminal MetaTrader tourne déjà.

## Ce qui reste à faire avant tout usage sur un compte, même démo
1. Une stratégie qui ait passé les périodes scellées du protocole. **Il n'y en a aucune à ce jour.**
2. Les conditions réelles du courtier (`mt5/BROKER_CHECKLIST.md`), puis un passage dans le testeur sur l'historique de ce courtier.
3. Une variante pour compte démo, écrite à part, vérifiée et autorisée par écrit, sur le modèle de `mt5/demo/`, puis plusieurs semaines en démo, incidents compris.
4. Une autorisation écrite du propriétaire, pour une version, un compte et une période.
