# Contrôle préalable : première session d'ATO Gold Pilot 0.3.1 sur compte démo

**Objectif fixé par le propriétaire (2026-11-09), qui remplace l'objectif v0.2 :** valider opérationnellement ATO Gold Pilot 0.3.1 sur un nouveau compte MetaQuotes-Demo. Il s'agit de vérifier que le robot ouvre, gère et clôture automatiquement des positions fictives, conformément au code figé, avec ses protections, sa journalisation et son arrêt d'urgence, et de comparer ses ordres à l'historique réel du compte. Aucun ordre sans autorisation explicite. On valide le fonctionnement technique, pas la rentabilité. Les résultats négatifs des recherches précédentes restent inchangés.

**AUTORISÉ PAR ÉCRIT LE 2026-11-09, ET SEULEMENT POUR :** le robot `ATO_Gold_Pilot_Demo` (Pilot 0.3.1 et correctif `c0425dbdb3000f4d`), le nouveau compte MetaQuotes-Demo, **du lundi 16 au vendredi 20 novembre 2026**, avec un plafond de 0,10 lot. Avant le 16 et après le 20, aucun ordre. Binaire à attacher : `ATO_Gold_Pilot_Demo.ex5`, sha256 `0b034b77d94df8f1ab48050048ec94dcf1d456b02580e1cbb0a27158632fa51c`. Le robot est **techniquement fonctionnel, sa rentabilité n'est pas démontrée** : la session sert à vérifier l'exécution, pas à gagner.

État vérifié à tout moment : `python3 mt5/preflight_demo.py`. Il lit les fichiers et ne lance rien.

## 1. Le robot exact
| Élément | Valeur |
|---|---|
| Version testée | `ATO_Gold_Pilot` 0.3.1, étiquette git `ato-gold-pilot-0.3.1` |
| Commit | `4dfba2b`, branche `pilot/ato-gold-0.3` |
| Empreinte des sources testées | `e2fcb1cf3884824f` |
| Binaire testeur | `ab0e241ba729ceef`, valable pour ce fichier seulement |
| Correctif démo | `mt5/demo/ATO_Gold_Pilot_demo.patch`, appliqué **uniquement** dans `mt5/experts/ATO_Gold_Pilot_Demo.mq5`, la version testeur restant intacte ; empreinte `c0425dbdb3000f4d` ; sources obtenues une fois appliqué : `9b3def4d4e32eebd` |
| Binaire démo | `ATO_Gold_Pilot_Demo.ex5`, sha256 `0b034b77d94df8f1ab48050048ec94dcf1d456b02580e1cbb0a27158632fa51c`, compilé le 2026-11-09 et rejoué dans le testeur : 187 trades, 0 écart avec la version testeur et 0.3.0. **Mesuré : deux compilations de la même source donnent deux binaires différents.** La source se reproduit, pas le binaire : l'empreinte vaut pour ce fichier, et toute recompilation oblige à la relever de nouveau. |
| Dans MT5 | commentaire `ATO-GOLD 0.3.1`, identifiant magique `20261110` |

**Version de test et version de démo.** Le correctif n'ajoute que des verrous et un libellé de panneau. Un test refuse qu'il retire une ligne de décision (signal, tendance, lots, stops). Sa copie temporaire est rejouée dans le testeur et doit prendre les mêmes trades : `run_pilot.py demo-replay`.

**Vérification de ce commit, dans le testeur** (`mt5/results/gold/`, relevé `preflight_0.3.1.json`) :

| Contrôle | Résultat |
|---|---|
| Compilation | 0 erreur ; un avertissement sur le format de version, propre à la place de marché MQL5 |
| Tests unitaires | 36/36 (règles de risque) et 36/36 (règles du Pilot) |
| Mêmes trades que v0.1.1 et 0.3.0 | 2023 : 100, 2024 : 187, 0 écart |
| Protections vues en action | 14/14 |
| Redémarrage | 14/14, dont les deux contrôles neufs sur l'état sauvé |
| Variante démo sur copie temporaire, en 2024 | 187 trades, 0 écart, copie supprimée |
| Résultat simulé, à titre de contrôle | 2023 : −805,16 $, 2024 : −379,82 $. **Techniquement fonctionnel, non rentable sur ces périodes.** |
| Suite Python | 380 tests réussis, ruff sans remarque |

**Les gardes propres au compte démo ne peuvent pas s'exercer dans le testeur.** Elles y laissent tout passer : le rejeu prouve que le correctif ne change aucune décision, pas qu'elles fonctionnent. Elles sont compilées et relues, et l'étape 1 de la section 8 les met à l'épreuve sur le compte.

**Pourquoi 0.3.1 et non 0.3.0.** 0.3.0 reste figée à `8cc7991`, étiquette `ato-gold-pilot-0.3.0`, **à ne pas utiliser sur un compte**. La relecture pour un compte a montré des défauts que les essais n'avaient pas fait apparaître :

| Défaut de 0.3.0 | Correction de 0.3.1 |
|---|---|
| **Après un démarrage refusé, le fichier d'état était remplacé par un état vierge : le lancement suivant oubliait un arrêt.** Mesuré dans le testeur | un démarrage refusé n'écrit plus rien ; deux contrôles de redémarrage neufs |
| Sans cotation, le panneau et le fichier d'état se figeaient, et l'alerte n'était pas affichée | alerte au journal, au panneau et au fichier d'état, en 5 secondes au plus |
| Aucune détection de la perte de connexion | `ALERT DISCONNECTED` et `RECONNECTED` |
| Un démarrage pouvait ouvrir aussitôt sur une bougie déjà commencée | aucune décision avant la bougie H1 suivante |
| Clôture refusée faute de connexion ou d'*Algo Trading* : un essai par seconde | un essai par minute |
| Clôtures du journal sans ticket | `deal` et `position` notés, pour comparer à l'historique |
| Sans cotation, `HALT` et les alertes portaient l'heure du dernier tick | `detected=` donne leur heure réelle |

**Le correctif démo change aussi :** une validation expirée n'abandonne plus une position ouverte (le robot la gère, sans nouvelle entrée), et stratégie, limites et fichiers doivent rester ceux qui ont été testés.

## 2. Le compte prévu
| Élément | Attendu | Qui le vérifie |
|---|---|---|
| Type | démo | le robot, au démarrage et avant chaque ordre ; vous, à l'écran |
| Serveur | `MetaQuotes-Demo` | le robot ; vous, à l'écran |
| Devise | USD, sinon démarrage refusé | le robot ; vous, à l'écran |
| Mode | hedging, sinon démarrage refusé | le robot ; vous, à l'écran |
| Solde | à relever : il fixe les plafonds en dollars de la section 3 | vous |
| Compte | le **nouveau** compte MetaQuotes-Demo, créé selon `DEMO_ACCOUNT_SETUP.md` ; l'ancien est compromis et supprimé du terminal | **vous seul** |

**Limite à connaître :** le robot refuse tout compte réel et tout autre serveur, mais il ne distingue pas deux comptes démo de `MetaQuotes-Demo`. Je n'ai pas ajouté la lecture du numéro de compte, parce que la règle du projet l'interdit et qu'un test le vérifie. La limitation au compte repose donc sur votre contrôle à l'écran, sauf décision contraire de votre part.

**Avant le lancement :** nouveau compte créé et vérifié (`DEMO_ACCOUNT_SETUP.md`, sections B à E), ancien compte supprimé du terminal. Le robot ne lit, ne reçoit et ne stocke aucun identifiant.

## 3. Plafonds
| Plafond | Valeur | Effet |
|---|---|---|
| Taille | 0,10 lot, soit 10 onces | entrée réduite à ce plafond |
| Positions simultanées | 1 | autre signal refusé |
| Entrées par jour | 2 | refus jusqu'au lendemain serveur |
| Risque par trade | 0,5 % de l'équité | taille calculée vers le bas ; sous 0,01 lot, trade refusé |
| Perte du jour | 1 % de l'équité | tout est clôturé, plus d'entrée jusqu'au lendemain serveur |
| Drawdown depuis le pic | 10 % de l'équité | tout est clôturé, **arrêt définitif** |
| Pertes consécutives | 4 | pause de 48 heures |
| Durée d'une position | 72 heures | clôture |
| Vendredi | plus d'entrée dès 20:00, clôture dès 22:00, heure serveur | aucune position gardée le week-end |

**En dollars, selon le solde.** Stops mesurés dans la répétition de 2026 : 37,34 $/oz en médiane et 50,52 $/oz au plus. Le calcul vient de `preflight_demo.py`.

| Solde | Risque maximal par trade | Stop médian : lots, perte au stop | Stop maximal : lots, perte au stop | Limite du jour | Arrêt de drawdown |
|---|---|---|---|---|---|
| 10 000 $ | 50 $ | 0,01, 37,34 $ | **trade refusé**, taille sous 0,01 | 100 $ | 1 000 $ |
| 50 000 $ | 250 $ | 0,06, 224,04 $ | 0,04, 202,08 $ | 500 $ | 5 000 $ |
| 100 000 $ | 500 $ | 0,10, 373,40 $ | 0,09, 454,68 $ | 1 000 $ | 10 000 $ |

**Ce ne sont pas des garanties.** Un gap ou un glissement peut dépasser un stop, et ces limites n'agissent que si le robot tourne : terminal fermé ou Mac en veille, seuls le stop et l'objectif restent actifs, chez le courtier.

## 4. Arrêter le robot
| Besoin | Geste | Effet | Vérifié |
|---|---|---|---|
| Plus de nouvel ordre | bouton *Algo Trading* | positions gardées avec leurs stops. **Le robot ne peut alors plus clôturer** : ses demandes sont refusées, puis retentées chaque minute | code, à observer |
| Tout arrêter | créer le fichier ci-dessous | `HALT` en 5 secondes au plus, clôture de tout, arrêt définitif | testeur, à observer |
| Reprise en main | clôturer à la main dans MT5, puis retirer le robot | immédiat | à observer |

```bash
touch "$HOME/Library/Application Support/net.metaquotes.wine.metatrader5/drive_c/users/$USER/AppData/Roaming/MetaQuotes/Terminal/Common/Files/ATO/EMERGENCY_STOP"
```
**Cet arrêt exige que *Algo Trading* reste actif et que le marché soit ouvert.** Sinon, l'arrêt est bien enregistré, mais la clôture attend le retour du marché ou de l'autorisation. En cas de doute, clôturez à la main.

**Lever un arrêt :** vous seul, après relecture du journal, en supprimant `EMERGENCY_STOP` et `ATO/gold_pilot_state.txt`. Le pic d'équité repart alors de zéro.

## 5. Surveillance
| Où | Ce qu'on y voit |
|---|---|
| Panneau sur le graphique | statut, compte, état, liaison, solde, équité, P&L, drawdown, lots, ordres, dernier refus, dernière erreur, positions |
| MT5, *Boîte à outils* : *Trade* | position, stop, objectif, commentaire |
| MT5 : *Historique* | ordres et transactions exécutés |
| MT5 : *Journal* et *Experts* | activité du terminal, messages du robot, refus au démarrage |
| `ATO/gold_pilot_journal.csv` | chaque décision, intention, résultat, code retour, ticket, erreur. Sa première colonne est l'heure du dernier tick : pendant une coupure, lisez `detected=` |
| `ATO/gold_pilot_status.json`, `gold_pilot_equity.csv` | état toutes les 60 secondes, capital toutes les heures |
| Tableau de suivi | après copie des fichiers : `cd quant && .venv/bin/python -W ignore ../mt5/session_report.py gold_pilot` |

## 6. Comportement prévu
« Testeur » signifie vu en action dans le Strategy Tester. « Code » signifie seulement écrit et relu : **à observer pendant la session**.

| Situation | Comportement prévu | Niveau de preuve |
|---|---|---|
| **Coupure réseau** | stop et objectif restent chez le courtier. Le robot ne décide plus, sans cotation. En 5 secondes : `ALERT DISCONNECTED`, panneau « Liaison : COUPEE ». Équité affichée périmée | alerte : testeur (panne injectée) ; vraie coupure : code |
| **Retour du réseau** | `RECONNECTED`, `TICKS_BACK`, puis sortie sur durée ou du vendredi appliquée au premier tick. Une cotation trop vieille ou une bougie trop ancienne bloque l'entrée | refus : testeur ; vrai retour : code |
| **Coupure et arrêt d'urgence** | `HALT` écrit, clôture refusée puis reprise au retour. **Pour clôturer pendant une coupure :** l'application MT5 sur téléphone, sans passer par le robot | code |
| **Mac en veille** | équivaut à une coupure et à un arrêt du robot. Gardez-le éveillé : `caffeinate -dims` dans un terminal, secteur branché | à observer |
| **Redémarrage, position ouverte** | `RESUME`, pic, journée, entrées, pause et arrêt conservés ; position reprise par son identifiant magique ; aucune décision avant la bougie H1 suivante | état : testeur ; position ouverte : code |
| **Terminal resté fermé** | seuls stop et objectif agissent. Ni sortie à 72 h, ni clôture du vendredi, ni limites de perte, jusqu'au redémarrage | par construction |
| **Redémarrage le lendemain** | validation expirée : démarrage refusé sans position ; avec position, gestion seule (`ALERT MANAGE_ONLY`), sans nouvelle entrée | code |
| **État illisible** | démarrage refusé, fichier conservé tel quel pour relecture | testeur |
| **Arrêt déjà déclenché** | le robot reste à l'arrêt après redémarrage, y compris après un démarrage refusé entre-temps | testeur |
| **Marché fermé, week-end** | aucune entrée dès vendredi 20:00, clôture dès 22:00, aucune alerte hors séance | testeur |
| **Heure 23:00-23:59 serveur** | aucune entrée ; une clôture refusée est retentée chaque minute | testeur |
| **Pause des cotations, 23:59 à 01:00 serveur** | sur tout 2024, elles reprennent à 01:00. Aucune alerte : ce n'est pas un incident | testeur, à confirmer en direct |
| **Jour férié** | peut produire `ALERT NO_TICKS` sans incident | observé sur historique, à confirmer |
| **Validation qui expire à minuit serveur** | plus d'entrée ; position gérée. Saisir la nouvelle validation relance le robot, sans perte d'état | code |
| **Position fermée ou modifiée à la main** | `CLOSED` journalisé ; stop retiré : clôture immédiate (`SL_MISSING`) | stop retiré : testeur |

L'heure serveur diffère de l'heure de Paris : comparez avec l'heure du *Market Watch*, habituellement une heure de plus.

## 7. Autorisation, à donner par écrit
Rien de ce qui précède ne la remplace. Modèle :

> J'autorise ATO Gold Pilot 0.3.1, commit 4dfba2b, correctif démo d'empreinte c0425dbdb3000f4d, sur le **nouveau** compte MetaQuotes-Demo que j'ai créé et vérifié à l'écran le `<date>`, du lundi `<date>` au vendredi `<date>`, cinq jours ouvrés au plus, plafond de 0,10 lot. L'ancien compte est supprimé du terminal.

Ensuite seulement : j'applique le correctif, j'enregistre l'autorisation datée dans `AGENTS.md` et les tests, je compile, je rejoue dans le testeur et je vous donne l'empreinte du binaire. **C'est vous qui attachez le robot** et qui saisissez la validation du jour.

**Durée : 5 jours ouvrés au plus (décision du propriétaire), du lundi au vendredi** : la clôture automatique du vendredi 22:00 laisse le compte à plat en fin de session (`DEMO_ACCOUNT_SETUP.md`, section H). **Pourquoi pas un seul jour :** Mesuré dans les répétitions 2025-2026 : une journée n'a connu aucune entrée dans 40 à 56 % des cas, et 90 à 100 % des attentes se terminent en 5 jours ouvrés. La détention médiane est d'environ 8 heures, avec un maximum de 72 à 81 heures. Ce sont des simulations du passé, non une prévision ; en 2026, l'attente a atteint 16 jours ouvrés. **Aucun ordre de test n'existe, et je n'en ajoute pas :** le robot n'agit que sur son signal.

## 8. Déroulement et observation dans MT5
**Avant :** `python3 mt5/preflight_demo.py` sans échec ; Mac branché et éveillé ; aucun testeur ouvert ; empreinte du binaire vérifiée.

**Étape 1. Les refus, sans aucun ordre possible.** Activez *Algo Trading* : sinon, le robot refuse aussi de démarrer. Attachez **`ATO_Gold_Pilot_Demo`** (Navigateur → Expert Advisors → ATO) à XAUUSD M15 avec *Allow Algo Trading* coché, sans validation. **Jamais `ATO_Gold_Pilot`** : la version testeur refuse tout compte.
- Attendu dans *Experts* : `démarrage refusé : HUMAN_APPROVAL_MISSING_OR_EXPIRED`, et le robot quitte le graphique. **Cet essai prouve le verrou sur un vrai compte. Sans ce refus, on arrête tout.**

**Étape 2. Le démarrage.** Rattachez-le avec `InpHumanApproval` = `VALIDE-DEMO-0.3.1-<AAAA.MM.JJ, date du serveur>`.
- Panneau : `COMPTE DEMO MetaQuotes-Demo`, le statut « Rentabilite NON demontree », état `ACTIF`, liaison `normale`.
- Journal : `START`, avec `tester=0;server=MetaQuotes-Demo`, sans `HALT` ni `MANAGE_ONLY`.

**Étape 3. Le premier ordre, sans un clic.** Il peut arriver à toute heure de séance, à l'ouverture d'une bougie H1. Le robot l'envoie seul ; le journal l'explique dans cet ordre :

| Ordre | Fichier journal | Dans MT5 |
|---|---|---|
| 1 | `ORDER_INTENT` : sens, lots, prix, stop, objectif | rien encore |
| 2 | | *Journal* : ordre et transaction exécutés |
| 3 | `ENTERED` : `order`, `deal`, `retcode=10009` | *Trade* : position, S/L, T/P, `ATO-GOLD 0.3.1` |
| 4 | | panneau : « Positions (1) », même ticket |

**À contrôler pour chaque position :** au plus 0,10 lot ; stop et objectif présents et du bon côté ; commentaire et identifiant du robot ; aucun clic de votre part.

**Pas d'ordre ?** Ce n'est pas une panne. Le journal doit l'expliquer : `REJECTED` et son motif, repris en « Dernier refus ». Sans signal, il n'écrit rien. Il y a un problème si `ALERT`, `EXEC_ERROR` ou `MANAGE_ONLY` apparaissent, ou si le panneau ne se met plus à jour.

**Étape 4. La sortie, sans un clic.** Motif attendu dans le journal, ligne `CLOSED` :

| Sortie | Journal | *Historique* MT5 |
|---|---|---|
| Stop ou objectif | `DEAL_REASON_SL` ou `DEAL_REASON_TP`, `deal=…;position=…;net=…` | même ticket, même prix ou écart à noter |
| 72 heures ou vendredi | `EXIT_REQUEST`, `EXIT_RESULT`, `CLOSED` `DEAL_REASON_EXPERT` | clôture au marché |
| Limite de perte | `PROTECTION` ou `HALT`, puis les mêmes lignes | clôture au marché |

**Étape 5. Le redémarrage, une position ouverte.** Fermez MT5 et rouvrez-le, une fois. Attendu : `RESUME` avec `open_positions=1`, position toujours là, stop inchangé, puis gestion normale. C'est un cas que le testeur ne peut pas reproduire.

**Étape 6. L'arrêt d'urgence, en dernier jour.** Avec ou sans position, marché ouvert : créez le fichier de la section 4. Attendu : `HALT EMERGENCY_STOP` en 5 secondes au plus, clôture, état `ARRET`, plus aucune entrée, même après redémarrage.

**Étape 7. Le rapprochement.** Copiez les fichiers, générez le tableau, puis comparez ligne à ligne le journal et l'*Historique* MT5, par ticket : nombre de positions, heures, lots, prix, stop, objectif, résultat. Notez le glissement réel : aucun chiffre du testeur ne le mesure.
```bash
cp "$HOME/Library/Application Support/net.metaquotes.wine.metatrader5/drive_c/users/$USER/AppData/Roaming/MetaQuotes/Terminal/Common/Files/ATO/gold_pilot_"* mt5/results/gold/
```

**Ne partagez pas tels quels** les fichiers `logs/` du terminal ni un rapport MT5 au nom d'origine : ils portent le numéro de compte. `mt5/results/` n'est pas suivi par git.

## 9. On arrête la session si
- un ordre dépasse 0,10 lot, ou une position n'a pas de stop ;
- le journal et l'historique du compte divergent ;
- un ordre apparaît avec une validation expirée ou absente ;
- un même `EXEC_ERROR` se répète, ou `HALT` survient sans cause comprise ;
- `ALERT NO_TICKS` persiste en séance, alors que le marché est ouvert ;
- le panneau ne dit plus `COMPTE DEMO MetaQuotes-Demo`.

**Sur un arrêt, rien n'est corrigé en cours de session :** on relit, on corrige dans une nouvelle version, et l'autorisation est à redemander.

## 10. Ce que la session ne prouvera pas
- **Aucune rentabilité.** Quelques trades ne mesurent rien ; un gain ne valide pas la stratégie, une perte ne l'invalide pas davantage.
- **Pas le comportement d'un compte réel.** Coûts, glissement et horaires du serveur de démo ne sont pas ceux d'un courtier réel. Aucune variante du robot n'accepte un compte réel.
- **Le panneau n'a jamais été vu en image.** Son contenu passe par le code du fichier d'état, qui est vérifié, mais son rendu reste à voir sur le graphique.
- **Les répétitions en ticks réels ont été faites sur 0.3.0**, une seule fois comme prévu. 0.3.1 n'y revient pas : ses décisions sont comparées trade par trade sur 2023 et 2024.
