# AI Trader Optimizer — vérifications, robot Frontier dans MetaTrader et moteur de risque (2026-11-19)

**Nature des chiffres.** Tout est **simulé** : laboratoire Python Frontier, ou Strategy Tester de MetaTrader 5 sur des cotations historiques. Aucun ordre n'a été envoyé à un compte, réel ou démo. Aucun résultat enregistré n'a été modifié : les vérifications relisent le registre et les séries journalières (empreintes contrôlées), et les rejeux reproduisent à l'identique des essais déjà mesurés.

## 0. Réponse courte
1. **Les « −100 % ou pire » sont une unité de mesure, pas une perte possible.** Le laboratoire ne modélise ni compte, ni marge, ni liquidation : chaque trade risque 0,5 % du capital *initial*, même quand ce capital est déjà perdu. Avec une taille proportionnelle au capital restant, aucune configuration n'atteint zéro (la pire perd 98,3 %). Avec l'arrêt à −10 % du robot, toutes s'arrêtent vers −9 %. **Aucune erreur du simulateur, aucune conclusion changée.** La phrase de l'audit « 199 configurations auraient vidé un compte réel » est corrigée en section 1.
2. **La limite de 10 % d'ATO Gold Pilot n'est pas une garantie absolue.** Elle tient si le stop est exécuté à son prix et si le terminal tourne. Sur l'or en 2020-2024, le pire saut de prix mesuré aurait porté la baisse à environ 10,9 % en séance, 11,5 % sur un week-end, ce dernier cas seulement si le robot était déconnecté le vendredi soir. Terminal éteint, seul le stop posé chez le courtier protège.
3. **ATO Frontier tourne désormais dans le Strategy Tester**, dans l'environnement isolé, et ses opérations sont identiques, transaction par transaction, à la spécification Python (section 3).
4. **Le moteur de risque impose ses limites par le code**, en Python et en MQL5. Cinq contrôles y ont été ajoutés aujourd'hui (section 4).
5. **Rien n'est éligible à un compte réel.** Aucune stratégie n'a passé le protocole. Les cinq meilleurs compromis historiques sont des pistes, pas des candidats (section 2).

## 1. Les configurations à −100 % ou pire
### 1.1 Ce que fait le simulateur
Le laboratoire (`frontier/sim.py`, `stats.daily_returns`) est une **mesure de recherche**, comme le prévoit le protocole :
- **chaque trade risque 0,5 % du capital initial**, quoi qu'il soit arrivé avant : aucune capitalisation ;
- **il n'y a pas de compte** : pas de marge, pas d'appel de marge, pas de liquidation, et le trading continue quand le capital est épuisé.

« −406 % » veut donc dire **812 R perdus à taille constante**. Ce n'est pas une perte qu'un compte peut subir : un compte s'arrête à zéro, ou bien avant, sur une limite de drawdown.

**Est-ce une erreur ?** Non, c'est l'unité choisie pour comparer les stratégies entre elles. Mais elle se lit mal comme un capital. Les décisions du protocole n'en dépendent pas, puisqu'elles portent sur la significativité, la stabilité, les coûts et le drawdown en points : **aucune nouvelle version d'expérience n'est nécessaire.**

### 1.2 Trois vues d'un compte, calculées depuis les séries enregistrées
Script `verifier_ruine.py`, fichiers `ruine_par_essai.csv` et `ruine_synthese.json`. Ce sont des approximations au pas journalier.

| Vue | Résultat sur les 1 532 essais |
|---|---|
| A. Taille fixe, comme enregistré, compte vide à −100 % | **204 essais** passent sous −100 % à un moment ; 199 y finissent. Médiane : la ruine arrive avec encore **33 % de la période** à courir |
| B. Taille proportionnelle au capital restant (0,5 % du capital du moment) | **aucun compte à zéro**. Pire résultat final : **−98,3 %**. Pire journée de tous les essais : −4,7 % |
| C. B, plus l'arrêt définitif du robot à −10 % depuis le pic | les 204 essais ruinés en taille fixe sont **tous arrêtés avant**, à −8,8 % en médiane |

**Correction de l'audit du 2026-11-19.** Au lieu de « 199 configurations auraient vidé un compte réel », il faut lire :
- 199 configurations finissent à −100 % ou pire en taille fixe : un compte réel aurait été vidé à taille constante ;
- avec une taille proportionnelle au capital, elles perdent jusqu'à 98 % ;
- avec la limite de 10 % du robot, elles sont arrêtées vers −9 %.

Le texte de l'audit n'est pas réécrit ; cette correction le complète.

**L'arrêt à −10 % coupe aussi des stratégies qui auraient fini positives.** Il arrête 1 190 essais sur 1 532. Parmi les 296 positifs, 130 auraient été arrêtés en route, dont 119 qui auraient fini positifs. C'est le prix d'une protection fixe.

### 1.3 La marge : jamais contraignante pour les configurations étudiées
Script `verifier_marge.py`, fichier `marge_par_configuration.csv`. Les 22 configurations rejouées par l'audit ont été rejouées de nouveau avec le code de leur commit : les 22 séries sont **identiques à leur empreinte**.

Pour chaque trade, le notionnel vaut 0,005 × prix d'entrée / distance du stop, en multiple du capital initial.

| | Valeur |
|---|---|
| Notionnel médian, selon la configuration | 0,09 à 1,49 fois le capital |
| Notionnel maximal, tous trades | **4,37 fois le capital** (or, cassure du range d'ouverture `66d4ad23`) |
| Trades au-delà de la limite du robot (6 fois l'équité) | **0** |
| Trades au-delà d'un levier de 1:20 (or, client particulier dans l'UE) | **0** |
| Trades de crypto au-delà d'un levier de 1:2 (crypto, client particulier dans l'UE) | 0 à 3,1 % selon la configuration (cassures sur l'ETH) |

**Conclusion.** Tant que le capital existe, l'absence de modèle de marge ne change aucun résultat. Elle ne compte qu'après la ruine, que la vue A traite déjà. Un courtier crypto européen refuserait une petite part des trades des cassures sur l'ETH ; ces configurations sont de toute façon rejetées.

## 2. La limite de drawdown de 9,9 % d'ATO Gold
### 2.1 Ce que fait le Pilot (lecture du code, sans modification)
`mt5/experts/ATO_Gold_Pilot.mq5`, `AtoGoldCore.mqh` :
- **À l'entrée**, le robot refuse un trade si l'équité moins la perte prévue au stop passerait sous le plancher, égal à 90 % du pic (`DRAWDOWN_BUDGET`).
- **À chaque cotation**, il ferme tout dès que la baisse de l'équité atteint 10 % (`MAX_DRAWDOWN`, arrêt définitif).
- **Une seule position, 0,10 lot au plus.** Il ferme le vendredi à partir de 22 h et ne garde rien plus de 72 h. Il ferme immédiatement une position sans stop.

Les 9,9 % observés au plus dans les tests découlent de la première règle : dès que le budget restant est inférieur à la perte prévue d'un trade, plus aucune entrée n'est permise.

### 2.2 Ce que la limite ne garantit pas
Script `verifier_gaps_or.py`, fichier `gaps_or_pilot.json` : XAUUSD M1 de 2020 à 2024, sauts entre deux minutes consécutives, mesurés en distances de stop du Pilot (2 × ATR(14) en H1).

| Cas | Sauts mesurés | Au-delà d'un stop entier | Pire saut | Baisse possible au pire |
|---|---|---|---|---|
| En séance, minute après minute | 1 758 939 | 18, tous liés aux réouvertures | — | — |
| Réouverture après la pause quotidienne | 1 033 | 2 | 1,73 stop (25,85 $, le 2023-05-04) | **10,9 %** |
| Réouverture après le week-end | 262 | 11 | 3,08 stops (24,45 $, le 2020-01-06) | **11,5 %**, seulement si la position était restée ouverte |

| Situation | Ce qui se passe |
|---|---|
| Écart de cours (gap) au-delà du stop | le stop est exécuté au premier prix disponible : la perte dépasse le plan d'un demi-point de capital par stop sauté |
| Glissement à l'exécution | même effet, en plus petit ; le testeur sur ticks réels l'applique déjà |
| Terminal éteint ou déconnecté | ni la fermeture à −10 %, ni la limite journalière, ni la sortie du vendredi ne s'appliquent ; **seul le stop posé chez le courtier reste actif** |
| Le courtier refuse ou retarde la clôture | le robot attend 60 s avant de réessayer ; la position garde son stop |
| Spread élargi au moment du stop | non mesuré : nos données ne donnent qu'un spread par minute |

**Limites de la mesure.** Elle repose sur des barres d'une minute, pas sur des ticks : un saut à l'intérieur d'une minute n'est pas vu. Hors de cet échantillon, un krach ou une panne du courtier peut faire bien pire. Aucune limite logicielle n'est une garantie absolue.

## 3. ATO Frontier dans le Strategy Tester
### 3.1 L'environnement
- **Terminal isolé** dans `~/Library/Application Support/ato-frontier-mt5`, préfixe Wine distinct de la session démo. Aucune écriture dans l'environnement de la session démo pendant aucun lancement (contrôle des dates de fichiers à chaque fois). Binaire du Pilot inchangé.
- **Données :** un **symbole personnalisé `XAUUSD.F`**, sans courtier derrière, créé par le script `ATO_Frontier_ImportTicks.mq5` à partir des barres XAUUSD M1 du laboratoire de 2023-2024 (période DEV, déjà consultée). Il contient 707 048 barres et 2 828 192 cotations : 4 par minute (ouverture, plus bas et plus haut dans l'ordre de la barre, clôture), avec ask = bid + spread enregistré de la minute. Le rejeu Python lit **exactement les mêmes cotations** : tout écart est donc un écart d'implémentation.
- **Connexion.** Le testeur exige un compte connecté. Hors ligne, deux blocages subsistaient :
  - un terminal sans aucun symbole n'exécute pas de script ;
  - toutes les 10 secondes environ, la tentative de connexion du compte local arrête le test.

  **Le propriétaire a autorisé par écrit, le 2026-11-19, une dérogation à la règle 2** : utiliser un compte MetaQuotes-Demo qu'il a fourni, **avec son mot de passe investisseur, en lecture seule**. Un compte en lecture seule ne peut envoyer aucun ordre ; les ordres du testeur sont ceux de son compte virtuel. L'identifiant n'est écrit ni dans le dépôt ni dans un journal. Il est passé au terminal par un fichier hors du dépôt, supprimé dans les 12 secondes après le démarrage.

### 3.2 Le pilote
| Fichier | Rôle |
|---|---|
| `mt5/frontier_tester.py` | prépare les cotations, compile, importe le symbole, lance un scénario, collecte rapport, journal et état |
| `mt5/scripts/ATO_Frontier_ImportTicks.mq5` | script d'import : crée `XAUUSD.F` ; aucune fonction d'ordre |
| `quant/src/ai_trader_optimizer/frontier/mt5_compare.py` | rejeu de la même suite de cotations par la spécification Python, avec le même ordre des opérations que le robot |
| `mt5/frontier_compare.py` | comparaison transaction par transaction |
| `mt5/frontier_scenarios.py` | scénarios de protection, de redémarrage et d'échec, et leurs contrôles |

### 3.3 Comparaison transaction par transaction
Stratégie de référence, cassure de Donchian (20 barres H1, stop à 2 ATR), sans avantage démontré ; XAUUSD.F ; dépôt de 10 000 $ ; modèle « chaque tick basé sur les ticks réels ». Le testeur se sert de la première semaine de données comme historique : le robot démarre le 2023-01-10, et le rejeu Python aussi.

| Passage | Trades MT5 / Python | Appariés | Volumes, prix d'entrée, prix de sortie, heure de sortie identiques | Résultat identique au centime | Résultat MT5 / Python |
|---|---|---|---|---|---|
| Référence 2023-2024, **avant correction** | 27 / 27 | 26 | 26, 26, 24, 24 | 24 | −866,01 / −855,34 $ |
| Référence 2023-2024, **après correction** | 27 / 27 | **27** | **27, 27, 27, 27** | **27** | **−866,01 / −866,01 $** |
| Les 7 passages qui négocient, après correction | **142 / 142** | 142 | 142 | **142** | écart total : 0,00 $ |

**Divergences mesurées après correction :**

| Dimension | Écart |
|---|---|
| Horaires | **aucun.** Seule l'heure de la fermeture en fin de test diffère : le testeur la date à 23:59:58, à la fin de sa période |
| Prix | aucun |
| Volumes | aucun |
| Frais | aucun : commission et frais de nuit sont nuls sur ce symbole, des deux côtés |
| Résultats | aucun |

**Les stops au-delà de leur prix** sont exécutés au prix de la cotation qui les franchit, des deux côtés. Exemple : un stop à 1 870,39 est exécuté à 1 869,53.

### 3.4 Erreurs d'implémentation trouvées et corrigées
| # | Constat | Effet | Correction |
|---|---|---|---|
| 1 | **Début du jour serveur.** Le robot démarrait la journée sur son minuteur, donc avec l'équité à la dernière cotation de la veille. Or le testeur ne déclenche aucun minuteur marché fermé, alors qu'un terminal réel le fait | même robot, deux règles : 2 fermetures sur la limite journalière à quelques minutes d'écart, puis un trade décalé ; 16,64 $ d'écart sur 2 ans | **la journée commence à la première cotation du jour serveur**, partout (`Step(fromTick)`) ; la spécification Python suit la même règle ; test de verrou ajouté |
| 2 | Minuteur d'une seconde dans le testeur | 63 millions d'événements sur 2 ans ; le passage de 2 ans a été coupé au bout de 30 minutes, à 38 % | minuteur de 60 s dans le testeur : sans cotation, l'équité ne change pas. **Le passage de 2 ans tient désormais en 3 min 14 s** |
| 3 | ATR de la stratégie de référence Python calculé sur l'écart haut-bas, et non sur le true range comme MetaTrader | stops différents de ceux du robot MQL5 | true range, comme `iATR` |
| 4 | Paramètres non transmis au testeur par la section `[TesterInputs]` | un premier passage a négocié le XAUUSD du serveur au lieu du symbole personnalisé ; il a été arrêté et n'est pas utilisé | fichier `.set` (`ExpertParameters`), comme les autres robots du projet |

La version du robot passe à **0.2.0** (correction 1 et moteur de risque, section 4).

### 3.5 Protections, redémarrage et échecs dans le testeur
Fichier `mt5/scenarios.json`. **Tous les contrôles réussis**, après correction. **0 fichier écrit** dans l'environnement de la session démo, sur l'ensemble des 13 passages.

| Scénario | Réglage | Contrôles | Résultat |
|---|---|---|---|
| `reference` | défaut, 2023-2024 | identique à la spécification | réussi |
| `drawdown` | limite à 3 %, 2023 S1 | la limite n'est jamais franchie (baisse du solde au plus 2,51 %) ; 269 entrées refusées par le budget, risque ouvert inclus, **avant** la limite | réussi. L'arrêt définitif est le dernier recours, pour les gaps |
| `daily` | limite journalière à 0,6 % | fermeture à la limite ; aucune entrée le même jour ; reprise un autre jour ; jamais d'arrêt définitif | réussi |
| `lots_cap` | 0,03 lot au plus | aucun volume au-dessus de 0,03 | réussi |
| `orders_day` | 1 ordre par jour | au plus un ordre par jour, refus motivé au-delà | réussi |
| `bad_limits` | risque de 5 % par trade | démarrage refusé, aucune transaction | réussi |
| `bad_currency` | devise attendue EUR | démarrage refusé, aucune transaction | réussi |
| `halt_file` | fichier d'arrêt présent | aucune transaction, arrêt journalisé | réussi |
| `bad_state` | état corrompu | démarrage refusé, fichier conservé | réussi |
| `restart_a` puis `restart_b` | même période en deux passages | reprise de l'état (130 signaux connus), aucun signal renvoyé, première partie identique au passage continu | réussi, avec une limite du testeur ci-dessous |

**Limite du testeur pour le redémarrage.** Chaque passage repart d'un compte virtuel neuf de 10 000 $ et ferme les positions à la fin. La seconde partie retrouve donc un budget de drawdown que le passage continu avait épuisé. Le redémarrage sur un **même** compte, position ouverte comprise, est vérifié par la spécification Python (`test_restart_resumes_from_the_saved_state_without_a_duplicate`).

**Non simulable dans le testeur :** perte de connexion, réponse perdue, requote, exécution partielle, position sans stop chez le courtier. Ces cas sont couverts par les 29 tests de la spécification Python, et le code MQL5 suit la même chaîne (tests de verrous).

**Ce que montre la stratégie de référence :** −866 $ sur 2023-2024, et une baisse du solde de 8,66 % au plus. À partir de là, le budget de drawdown bloque presque toutes les entrées. C'est attendu pour une stratégie rejetée : **le testeur sert ici à vérifier la mécanique, pas la rentabilité.**

## 4. Le moteur de risque
**Les restrictions sont dans le code, pas dans des consignes.** La spécification est `frontier/risk.py` et `frontier/execution.py` (Python) ; le portage est `AtoFrontierRisk.mqh` et `ATO_Frontier_EA.mq5` (MQL5). Une stratégie ne fait que **proposer** un sens et un stop. Seul le moteur décide si un ordre peut exister et de quelle taille, et il refuse au moindre doute. Ajouts du 2026-11-19, en gras.

| Exigence | Règle imposée | Python | MQL5 | Vérifié dans le testeur |
|---|---|---|---|---|
| Volumes | taille calculée depuis le stop, arrondie vers le bas ; refus sous le lot minimal ; plafond du courtier ; **plafond de lots ouverts, tous instruments : la taille est réduite, jamais augmentée** | oui | oui | référence et `lots_cap` |
| Limites de pertes | perte du jour, risque ouvert inclus : tout fermer et pause jusqu'au lendemain ; drawdown depuis le pic, risque ouvert inclus : arrêt définitif ; 4 pertes consécutives : pause | oui | oui | `daily`, `drawdown` |
| Expositions | une position par instrument, aucun renfort ; 3 positions au plus ; notionnel ≤ 6 × l'équité ; marge ≤ 50 % ; exposition par groupe d'instruments (Python seulement) | oui | oui, sauf les groupes | référence (refus « aucun renfort ») |
| Ordres en double | identifiant de signal unique, écrit **avant** l'envoi ; un signal connu n'est jamais renvoyé ; une réponse perdue n'est jamais suivie d'un second ordre ; **au plus N ordres envoyés par jour, la réponse perdue comprise, sans remise à zéro au redémarrage** | oui | oui | `orders_day`, `restart_b` |
| Déconnexions | **aucun envoi si le terminal n'est pas connecté** ; cotation de plus de 10 s refusée ; **signal évalué plus de 5 min après l'ouverture de sa barre refusé** ; à la reconnexion, la réconciliation adopte ou classe les ordres incertains | oui | oui | spécification Python (26 tests d'incidents) ; non simulable dans le testeur |
| Autorisations | compte réel refusé ; devise inattendue refusée ; **trading non autorisé sur le terminal ou le compte : aucune entrée** | oui | oui | `bad_currency` |
| Arrêts d'urgence | fichier `FRONTIER_HALT` : tout fermer, plus aucune entrée, l'arrêt survit au redémarrage ; position inconnue ou sans stop : arrêt, ou fermeture immédiate ; horloge qui recule : arrêt | oui | oui | `halt_file` |
| Paramètres dangereux | risque par trade > 2 %, limites nulles, plafond de lots nul, aucun ordre par jour : refus de démarrer | n/a | oui | `bad_limits` |
| État | écrit de façon atomique ; un état illisible refuse le démarrage sans être écrasé | oui | oui | `bad_state` |

**Ce que le moteur ne peut pas garantir** (section 2.2) :
- un stop est un ordre, pas une garantie : un écart de cours ou une panne du courtier peut clôturer au-delà ;
- terminal éteint, seules les protections posées chez le courtier subsistent.

Tests : `quant/tests/test_frontier_robot.py` et `test_frontier_mq5.py`, 38 tests, dont 5 ajoutés aujourd’hui.

## 5. Les cinq meilleurs compromis historiques
**Méthode** (`classement_compromis.py`, `classement_compromis.csv`), à partir des seuls résultats enregistrés :
- **Ensemble étudié :** les essais positifs au coût stressé, avec au moins 150 trades, plus le change. Cela fait 295 essais.
- **Six critères,** chacun transformé en rang centile, puis moyennés à poids égaux :
  - rendement net par an au coût stressé ;
  - part de mois positifs ;
  - drawdown maximal ;
  - net au coût sévère ;
  - part des réglages voisins qui tiennent (plateau du criblage) ;
  - la moins bonne des deux moitiés de la période.
- **Au plus une configuration par marché et par famille.**

**Ces règles ont été écrites après avoir vu les résultats.** Ce classement décrit le passé : il ne prouve rien, ne sélectionne rien pour un compte, et **les cinq ont échoué au protocole**.

| # | Configuration | Net stressé (par an) | Nominal / sévère | Mois positifs | DD max | Voisins qui tiennent | 1ʳᵉ / 2ᵉ moitié | t | Critères échoués |
|---|---|---|---|---|---|---|---|---|---|
| 1 | ETH, balayage de fin de New York, confirmation (`b1e3afc7`) | +27,0 % (5,8 %) | +33,6 / +9,8 % | 66 % | 3,8 | 67 % | +8,9 / +18,0 % | 2,52 | D2, D5 |
| 2 | ETH, bande de bruit à stop fixe (`a52549a8`) | +13,7 % (3,0 %) | +15,6 / +7,7 % | 64 % | 6,0 | 67 % | +9,6 / +4,1 % | 1,83 | D2, D3, D5 |
| 3 | Portefeuille or + BTC + ETH, bande de bruit au COMEX (`22bd26c0`) | +22,8 % (3,1 %) | +29,3 / +4,1 % | 56 % | 5,4 | 100 % | +15,2 / +7,6 % | 1,95 | D2 |
| 4 | BTC, retour à la moyenne Bollinger (`c3088596`) | +22,7 % (4,9 %) | +33,3 / **−2,5 %** | 64 % | 5,4 | 40 % | +12,4 / +10,3 % | 2,67 | D2, D5, D6, D7 |
| 5 | Portefeuille, momentum Asie → Londres (`9b955267`) | +12,9 % (1,8 %) | +14,6 / +8,3 % | 67 % | 3,1 | 50 % | +8,0 / +4,9 % | 2,30 | D2, D5, D6 |

Viennent ensuite : BTC, bande de bruit (`67ab8923`) ; ETH, momentum Asie → Londres ; BTC, balayage de fin de New York ; or, bande de bruit ; or, momentum Asie → Londres (`a27fa3c4`).

**Comparaison avec la liste de l'audit.** Quatre pistes sur cinq coïncident : balayage ETH, bande de bruit en portefeuille, Bollinger BTC, momentum Asie → Londres. La tendance sur le change sort de la liste : drawdown de 18 points, seconde moitié négative, voisins à 0 %. La bande de bruit sur l'ETH y entre.

**Ce qui fonctionne, ce qui échoue, et pourquoi :**
1. **Balayage de fin de New York sur l'ETH.** Le prix dépasse pendant l'Asie le plus haut ou le plus bas de fin de séance new-yorkaise, puis revient : on suit ce retour.
   - **Ce qui fonctionne :**
     - 6 années positives sur 6 et des gains répartis : les 5 meilleurs trades ne font que 9 % du gain ;
     - un drawdown de 3,8 points et une pire série de 8 pertes (−2,9 R) ;
     - un coût d'exécution faible par trade : 0,010 R.
   - **Ce qui échoue :**
     - l'espérance n'est que de +0,042 R par trade ;
     - c'est la seule configuration de sa famille au-dessus de t = 2,5, et la famille est indiscernable du hasard (p = 0,29) ;
     - un tiers des réglages voisins échoue ;
     - sur l'or, la même idée perd une fois les frais comptés.
   - **Pourquoi :** un effet réel mais minuscule, que le nombre d'essais rend impossible à distinguer d'une chance.
2. **Bande de bruit sur l'ETH.** On suit le prix quand il sort de son mouvement habituel depuis l'ouverture.
   - **Ce qui fonctionne :** la configuration reste positive au coût sévère (+7,7 %).
   - **Ce qui échoue :**
     - 3 années positives sur 6 ;
     - 511 jours sans nouveau sommet ;
     - la règle publiée d'origine, testée fidèlement (EXP-0012), ne donne rien.
   - **Pourquoi :** le gain vient de notre adaptation (stop fixe), pas de l'effet publié.
3. **Bande de bruit en portefeuille.** Ce sont les mêmes réglages sur trois actifs à la fois.
   - **Ce qui fonctionne :** tous les réglages voisins tiennent ; c'est le seul des cinq qui n'échoue qu'à la significativité.
   - **Ce qui échoue :**
     - t = 1,95 ;
     - 806 jours sous l'ancien sommet, de 2020 à 2023 ;
     - presque tout le gain disparaît au coût sévère (+4,1 %).
   - **Pourquoi :** ce n'est pas une preuve indépendante des essais par actif, et la mesure en portefeuille est à refaire (audit, constat 5).
4. **Bollinger sur le BTC.** On rachète les excès à la baisse dans une tendance haussière, et l'inverse.
   - **Ce qui fonctionne :** 70 % de trades gagnants, 6 années positives sur 6, et le meilleur t des 1 532 essais (2,67).
   - **Ce qui échoue :**
     - un gain moyen de 0,23 R pour une perte moyenne de 0,45 R ;
     - un coût de 0,010 R par trade, la moitié de l'espérance (0,021 R) ;
     - **la configuration perd au coût sévère** ;
     - 60 % des réglages voisins échouent.
   - **Pourquoi :** le bord est plus petit que l'incertitude sur les frais réels.
5. **Momentum Asie → Londres en portefeuille.** Si le marché a bougé de plus de 0,25 ATR pendant l'Asie, on suit ce sens pendant la matinée de Londres.
   - **Ce qui fonctionne :**
     - le plus faible drawdown des cinq (3,1 points) et 67 % de mois positifs ;
     - la configuration reste positive au coût sévère.
   - **Ce qui échoue :**
     - **1 013 jours sans nouveau sommet**, de 2021 à 2024 ;
     - choisir le meilleur réglage année après année ne rapporte rien (D6) ;
     - sur l'or seul (`a9067ccd`), 1 120 jours sans nouveau sommet.
   - **Pourquoi :** le gain est concentré avant 2021, puis la stratégie stagne.

**Risque commun aux cinq :** un rendement de 1,8 à 5,8 % par an pour 3 à 6 points de drawdown, avec des espérances par trade du même ordre que les frais. Une hausse modeste des coûts réels, ou un simple changement de régime, suffit à les annuler. **Aucune ne peut être confiée à un compte sans une validation sur des périodes jamais consultées** : les périodes scellées du protocole sont faites pour cela.

## 6. État d'avancement au 2026-11-19 (soir)
Détail : `technical_readiness.json`.

| Composant | État | Preuve |
|---|---|---|
| ATO Gold Pilot 0.3.1 Demo | **TESTÉ TECHNIQUEMENT**, non modifié | binaire `0b034b77…` inchangé ; aucune session démo observée |
| **ATO Frontier 0.2.0 (MQL5)** | **TESTÉ TECHNIQUEMENT** dans le Strategy Tester | 13 passages ; 142 trades identiques au centime à la spécification ; tous les contrôles de protection réussis |
| Moteur de risque, Python et MQL5 | **TESTÉ TECHNIQUEMENT** | 38 tests ; scénarios du testeur |
| Environnement MT5 isolé | **en service** : compte démo en lecture seule, symbole personnalisé | journal « trading has been disabled - investor mode » ; 0 écriture dans l'environnement de la session démo |
| Validation en démo | **NON COMMENCÉE** | aucune variante démo du robot Frontier n'est écrite ni autorisée |
| Stratégie candidate | **AUCUNE** | 1 532 essais, 0 candidat |
| **Éligibilité au réel** | **AUCUNE** | |

## 7. Fichiers
Dossier `quant/frontier/verification_2026-11-19/` :

| Fichier | Contenu |
|---|---|
| `verifier_ruine.py`, `ruine_par_essai.csv`, `ruine_synthese.json` | section 1.2 |
| `verifier_marge.py`, `marge_par_configuration.csv` | section 1.3 |
| `verifier_gaps_or.py`, `gaps_or_pilot.json` | section 2.2 |
| `classement_compromis.py`, `classement_compromis.csv` | section 5 |
| `mt5/comparaison_*.json`, `mt5/comparaison_trades_*.csv` | section 3.3, un fichier par passage, y compris la référence avant correction |
| `mt5/scenarios.json` | section 3.5 |
| `technical_readiness.json` | section 6 |

Pour tout reproduire : `mt5/frontier_tester.py`, `mt5/frontier_scenarios.py` et `mt5/frontier_compare.py` (mode d'emploi en tête de chaque fichier). Il faut un fichier de connexion hors du dépôt, fourni par le propriétaire.
