# ATO Frontier EA 0.1.0 — robot générique de la mission Frontier

**Statut au 2026-11-12 : compilé dans un environnement isolé, logique testée en simulation Python, jamais exécuté dans le Strategy Tester ni sur un compte.** Sa stratégie fournie (cassure Donchian) est une **référence technique sans avantage démontré** (EXP-0007 rejetée). Ce robot ne prouve aucune rentabilité.

## Ce qui existe
| Élément | Fichier | État |
|---|---|---|
| Spécification exécutable du moteur de risque | `quant/src/ai_trader_optimizer/frontier/risk.py` | testée |
| Spécification exécutable du robot (chaîne d'ordres, courtier simulé, journal) | `quant/src/ai_trader_optimizer/frontier/execution.py` | testée : 26 tests d'incidents (`quant/tests/test_frontier_robot.py`) |
| Moteur de risque MQL5, fonctions pures | `mt5/experts/AtoFrontierRisk.mqh` | compilé |
| Robot MQL5 | `mt5/experts/ATO_Frontier_EA.mq5` | compilé : 0 erreur, 1 avertissement de format de version (le même que les autres robots du projet) |
| Verrous lus dans la source | `quant/tests/test_frontier_mq5.py` | 6 tests |
| Outil de l'environnement isolé | `mt5/frontier_env.py` (`check`, `compile`) | utilisé |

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

**Ce qu'aucun moteur ne garantit :** un stop est un ordre, pas une garantie. Un gap ou une panne du courtier peut clôturer bien au-delà du stop (cas testé : perte de 212 pour 200 prévus). Terminal éteint ou déconnecté, seules les protections posées chez le courtier subsistent.

## Environnement MT5 isolé
- **Emplacement :** `~/Library/Application Support/ato-frontier-mt5`, préfixe Wine distinct de celui de la session démo, créé le 2026-11-12 avec l'accord du propriétaire.
- **Contenu :** une copie des trois exécutables MetaTrader et des en-têtes MQL5 standard. **Rien de la session démo :** ni compte, ni configuration, ni historique, ni robot Pilot.
- **Vérifié :** aucune écriture dans l'environnement démo pendant sa création ni pendant les compilations (comparaison des dates de fichiers) ; binaire démo inchangé (`preflight_demo.py`, 22 sur 22).
- **Limite : il n'a aucun compte, donc aucun historique.** Le Strategy Tester ne peut pas y tourner tant que le propriétaire n'y a pas connecté lui-même un compte démo distinct. L'agent ne saisit jamais d'identifiant.
- **Règle d'usage :** `frontier_env.py` refuse de compiler si un terminal MetaTrader tourne.

## Ce qui reste à faire avant tout usage sur un compte, même démo
1. Connecter un compte démo distinct au terminal isolé (propriétaire), puis rejouer dans le Strategy Tester les incidents déjà testés en Python.
2. Comparer, trade par trade, le robot MQL5 à la simulation Python sur la même période.
3. Tests des protections et des redémarrages dans le testeur, comme pour le Pilot (`mt5/run_pilot.py`).
4. Une stratégie qui ait passé les périodes scellées du protocole. **Il n'y en a aucune à ce jour.**
5. Les conditions réelles du courtier (`mt5/BROKER_CHECKLIST.md`).
6. Une autorisation écrite du propriétaire, pour une version, un compte et une période.
