# ATO Frontier 0.2.0 — installation, paramètres, procédures de test et d'arrêt

**Pour :** Thybor et le propriétaire.
**Ce robot ne fonctionne que dans le Strategy Tester.** Attaché à un graphique, il refuse de démarrer. Il ne contient aucune stratégie dont l'avantage est démontré : la stratégie fournie, une cassure de Donchian, n'est qu'une **référence technique**.

## 1. Installation dans MetaTrader 5
1. Copier `ATO_Frontier_EA.mq5` et `AtoFrontierRisk.mqh` dans le **même** dossier, par exemple `MQL5/Experts/ATO/` du terminal (*Fichier → Ouvrir le dossier des données*).
2. Ouvrir `ATO_Frontier_EA.mq5` dans MetaEditor et compiler (F7). Résultat attendu : **0 erreur, 1 avertissement** sur le format du numéro de version.
3. Le compte doit être en **USD**, sinon le robot refuse de démarrer ; le paramètre `InpExpectedCurrency` permet de changer la devise attendue.

## 2. Paramètres
| Paramètre | Défaut | Rôle | Limite imposée par le code |
|---|---|---|---|
| `InpSymbols` | `XAUUSD` | instruments, séparés par des virgules | instrument introuvable : refus de démarrer |
| `InpTimeframe` | H1 | unité des signaux | |
| `InpDonchian`, `InpAtrPeriod`, `InpStopAtr` | 20, 14, 2,0 | stratégie de référence : cassure de 20 barres, stop à 2 ATR | |
| `InpRiskPerTrade` | 0,005 | part de l'équité perdue si le stop est touché à son prix ; la taille en découle, arrondie vers le bas | **au plus 0,02**, sinon refus de démarrer |
| `InpMaxDailyLoss` | 0,02 | perte du jour, risque ouvert inclus : tout est fermé, reprise le lendemain | doit être > 0 |
| `InpMaxDrawdown` | 0,10 | baisse depuis le pic, risque ouvert inclus : arrêt définitif jusqu'à une remise à zéro humaine | doit être > 0 |
| `InpMaxPositions` | 3 | positions simultanées ; une seule par instrument, aucun renfort | |
| `InpMaxTotalLots` | 1,0 | plafond des lots ouverts, tous instruments ; la taille est réduite, jamais augmentée | doit être > 0 |
| `InpMaxOrdersPerDay` | 6 | ordres envoyés par jour serveur ; un ordre dont la réponse est perdue compte aussi ; un redémarrage ne remet pas le compteur à zéro | au moins 1 |
| `InpMaxGrossExposure`, `InpMaxMarginUse` | 6,0 ; 0,5 | notionnel total au plus 6 fois l'équité ; marge au plus 50 % de l'équité | |
| `InpMaxQuoteAgeSec` | 10 | une cotation plus ancienne est refusée | |
| `InpMaxSignalAgeSec` | 300 | un signal évalué plus de 5 minutes après l'ouverture de sa barre est refusé (reconnexion tardive) | |
| `InpMaxSpreadPoints` | 60 | spread au-delà duquel aucune entrée n'est faite | |
| `InpMaxConsecLosses` | 4 | pertes consécutives avant une pause jusqu'au lendemain | |
| `InpMagic` | 26111201 | identifiant des positions du robot | une position d'un autre identifiant arrête le robot |
| `InpStateFile`, `InpJournal`, `InpHaltFile` | `ATO\frontier_state.txt`, `ATO\frontier_journal.csv`, `ATO\FRONTIER_HALT` | état, journal, arrêt d'urgence, tous dans le dossier **commun** du terminal | |

## 3. Procédure de test dans le Strategy Tester
1. **Testeur** (Ctrl+R) : expert `ATO_Frontier_EA`, symbole `XAUUSD` (ou celui de votre courtier), H1, modèle **« Chaque tick basé sur les ticks réels »**, dépôt 10 000 USD, levier 1:100.
2. **Avant chaque test**, supprimer `ATO\frontier_state.txt` et `ATO\frontier_journal.csv` dans le dossier commun (*Fichier → Ouvrir le dossier des données*, puis remonter à `Common\Files\ATO`). Sinon, le robot reprend l'état du test précédent ; c'est voulu, c'est ainsi qu'il survit à un redémarrage.
3. **Après le test**, lire `ATO\frontier_journal.csv`. Chaque décision y figure :
   - `filled` : ordre exécuté ;
   - `refused` : signal écarté, avec sa raison ;
   - `halt` : arrêt du robot ;
   - `closed`, `position_gone` : fermeture ;
   - `not_executed` : ordre dont la réponse s'est perdue et qui n'a pas été exécuté ;
   - `adopted` : position retrouvée après une réponse perdue.
4. **Scénarios déjà passés dans notre environnement** (`mt5/frontier_scenarios.py`) :
   - drawdown serré et limite journalière serrée ;
   - plafond de lots et plafond d'ordres par jour ;
   - limites invalides et mauvaise devise ;
   - fichier d'arrêt d'urgence et état corrompu ;
   - redémarrage en cours de période.

   Résultats : `VERIFICATION_2026-11-19.md`, section 3.

## 4. Procédures d'arrêt
| Besoin | Geste | Effet |
|---|---|---|
| **Arrêt d'urgence** | créer un fichier `FRONTIER_HALT` (contenu indifférent) dans `Common\Files\ATO` | à la cotation suivante, toutes les positions du robot sont fermées et plus aucune entrée n'est faite. **L'arrêt survit au redémarrage** |
| Reprendre après un arrêt d'urgence ou un drawdown maximal | supprimer `FRONTIER_HALT`, puis, après analyse, supprimer `frontier_state.txt` | **décision humaine seulement** : le robot ne se relance jamais tout seul |
| Arrêter le robot sans fermer les positions | retirer le robot du test, ou arrêter le testeur | les positions gardent leur stop chez le courtier |
| Position inconnue sur le compte | aucun : le robot s'arrête de lui-même et ne touche pas à cette position | à examiner par un humain |

**Terminal éteint ou déconnecté : seules les protections posées chez le courtier (les stops) restent actives.** Les limites journalières et de drawdown ne jouent que lorsque le robot reçoit des cotations.

## 5. Ce que ce paquet n'autorise pas
- **Aucun compte réel** : le robot le refuse par construction.
- **Aucun compte démo hors du testeur**, tant qu'une variante n'a pas été écrite, vérifiée et autorisée par écrit, pour une version, un compte et une période, sur le modèle de `mt5/demo/`.
- **Aucune promesse de gain.** La stratégie fournie a été rejetée par nos tests ; les résultats du testeur ne servent qu'à vérifier la mécanique.
