# Nouveau compte MetaQuotes-Demo et préparation du lancement, pas à pas (MetaTrader 5 sur macOS)

**Pour :** le propriétaire, seul à agir dans MT5. **AUTORISÉ PAR ÉCRIT LE 2026-11-09, ET SEULEMENT POUR :** le robot `ATO_Gold_Pilot_Demo` (Pilot 0.3.1 et correctif `c0425dbdb3000f4d`), le nouveau compte MetaQuotes-Demo, **du lundi 16 au vendredi 20 novembre 2026**, avec un plafond de 0,10 lot. Avant le 16 et après le 20, aucun ordre. Binaire à attacher : `ATO_Gold_Pilot_Demo.ex5`, sha256 `0b034b77d94df8f1ab48050048ec94dcf1d456b02580e1cbb0a27158632fa51c`. Décisions du 2026-11-09 : nouveau compte démo, ancien compte et anciens mots de passe compromis, robot identique au code figé de Pilot 0.3.1, session de 5 jours ouvrés au plus.

**Règles pendant toute la procédure :**
- Les identifiants du nouveau compte (numéro, mot de passe, mot de passe investisseur) vont **uniquement** dans votre gestionnaire de mots de passe et dans MT5. Jamais dans le dépôt, `.env`, un message à l'assistant, une capture partagée ou un fichier de résultats.
- *Algo Trading* reste **désactivé** jusqu'à l'étape 1 de la session (`DEMO_PREFLIGHT.md`, section 8).
- Aucun robot n'est attaché à un graphique avant l'autorisation écrite.

Les libellés des menus peuvent varier un peu selon la version et la langue de MT5 : fiez-vous au sens.

## A. Avant d'ouvrir MT5
1. Aucun testeur ne doit tourner. Dans le Terminal macOS :
   ```bash
   pgrep -fl 'terminal64|metatester64' || echo "aucun terminal MT5 ouvert"
   ```
2. Gardez ce document ouvert à côté de MT5.

## B. Créer le nouveau compte démo
1. Ouvrez l'application **MetaTrader 5**.
2. Menu **Fichier → Ouvrir un compte** (*File → Open an Account*).
3. Dans la recherche, tapez `MetaQuotes`, choisissez **MetaQuotes Ltd.**, puis le serveur **`MetaQuotes-Demo`**. **Aucun autre serveur.**
4. Choisissez **« Ouvrir un compte démo… »** (*Open a demo account*), jamais *Connect with an existing trade account* ni une option de compte réel.
5. Remplissez le formulaire :

   | Champ | Valeur | Pourquoi |
   |---|---|---|
   | Nom, e-mail, téléphone | les vôtres ; MT5 peut demander un code de vérification | exigé par le serveur |
   | Type de compte | un type **USD** | le robot refuse une autre devise |
   | **Couverture** (*Use hedge in trading*) | **cochée** | le robot refuse un compte netting |
   | Dépôt | **10 000** | mêmes conditions que tous les essais du testeur |
   | Levier | **1:100** | idem |

   **Sur le dépôt.** À 10 000 $, les trades aux stops les plus larges sont refusés, taille sous 0,01 lot (`DEMO_PREFLIGHT.md`, section 3). C'est un refus prévu et déjà vu dans le testeur, pas une panne. Un dépôt plus élevé ferait moins de refus, mais s'éloignerait des conditions testées : je recommande 10 000.
6. Acceptez les conditions, puis **Suivant**. La dernière page affiche **numéro de compte, mot de passe, mot de passe investisseur** : enregistrez-les tout de suite dans votre gestionnaire de mots de passe. Laissez **« Enregistrer le mot de passe »** coché : le terminal se reconnectera seul, et le testeur en ligne de commande en a besoin.
7. **Terminer.** MT5 se connecte au nouveau compte avec le mot de passe principal. Avec le mot de passe investisseur, le compte serait en lecture seule et tout ordre serait refusé.

## C. Vérifier la configuration, à l'écran
Chaque ligne doit être conforme. **Une seule non conforme : on s'arrête, on n'avance pas.**

| # | Où regarder | Attendu |
|---|---|---|
| C1 | Barre de titre de la fenêtre | `MetaQuotes-Demo`, **Demo Account**, **Hedge** |
| C2 | **Navigateur → Comptes** | le nouveau numéro sous `MetaQuotes-Demo`, actif (en gras) |
| C3 | **Boîte à outils → Trade** | Solde **10 000.00 USD**, aucune position, aucun ordre en attente |
| C4 | **Boîte à outils → Historique** | vide, hormis le dépôt initial |
| C5 | Survol du compte dans le Navigateur, ou rapport du compte | levier **1:100** |
| C6 | **Market Watch** : clic droit sur `XAUUSD` → **Spécification** | nom exactement `XAUUSD`, taille du contrat **100**, devise du profit **USD**, trading **complet** (*Full access*), volume minimal **0.01**, pas **0.01** |
| C7 | **Market Watch**, heure affichée | heure du serveur ; notez son écart avec Paris (habituellement +1 h), utile pour la validation du jour |
| C8 | Graphiques ouverts | aucun robot attaché, aucun smiley en haut à droite |
| C9 | Bouton **Algo Trading** | **désactivé** (rouge) |

**Réglages de sécurité.** Menu **Outils → Options → Expert Advisors** (*Tools → Options → Expert Advisors*) :
- cochez **« Désactiver le trading algorithmique lors du changement de compte »** (*Disable algorithmic trading when the account has been changed*) ;
- cochez **« Désactiver le trading algorithmique lors du changement de profil »** ;
- laissez **« Autoriser l'import de DLL »** décoché.

Si vous changez un jour de compte par erreur, *Algo Trading* se coupera tout seul.

## D. Retirer l'ancien compte du terminal
L'ancien compte est **compromis** : il ne doit plus jamais être utilisé.
1. **Navigateur → Comptes**, clic droit sur l'**ancien** numéro → **Supprimer**. Le terminal oublie ses identifiants.
2. Vérifiez qu'il ne reste que le nouveau compte, et **aucun compte réel**. S'il y en a un, il n'a pas sa place sur ce terminal pendant l'essai : retirez-le de la même façon.
3. Changer le mot de passe de l'ancien compte n'est pas nécessaire : il est abandonné et ne sera plus jamais connecté.

## E. Nettoyer `.env`
1. Ouvrez `.env` dans un éditeur et **supprimez toutes les lignes de compte** (numéro, mots de passe, serveur). Conservez seulement `VITE_PUBLIC_BUILDER_KEY` et `PING_MESSAGE`.
2. **N'y écrivez rien du nouveau compte.** Rien dans le projet n'en a besoin.
3. Contrôle, sans rien afficher :
   ```bash
   python3 mt5/preflight_demo.py | grep -A1 'Sécurité'
   ```
   Attendu : `"lignes_sensibles_dans_env": []`.

## F. Fermer MT5 et me prévenir
1. **Fermez MT5** : le testeur en ligne de commande refuse de démarrer s'il est ouvert.
2. Écrivez-moi seulement : « nouveau compte créé et vérifié, C1 à C9 conformes ». **Sans aucun identifiant.**
3. Je fais alors, dans le **testeur uniquement** et sur le code figé, sans rien modifier :
   - recompilation de l'étiquette `ato-gold-pilot-0.3.1` et rejeu de 2024 : mêmes 187 trades attendus, preuve que le nouveau compte ne change ni l'historique ni les spécifications du testeur ;
   - `python3 mt5/preflight_demo.py` : 19/19 attendu, plus les points de sécurité.

   **Cette étape n'envoie aucun ordre.** Le testeur n'utilise votre compte que pour charger l'historique.

## G. Votre autorisation écrite
Tant qu'elle n'existe pas, le correctif démo reste non appliqué et aucun binaire démo n'existe. Modèle, avec le nouveau compte :

> J'autorise ATO Gold Pilot 0.3.1, commit 4dfba2b, correctif démo d'empreinte c0425dbdb3000f4d, sur le **nouveau** compte MetaQuotes-Demo que j'ai créé et vérifié à l'écran le `<date>`, du lundi `<date>` au vendredi `<date>`, cinq jours ouvrés au plus, plafond de 0,10 lot. L'ancien compte est supprimé du terminal.

Aucun numéro de compte dans ce message : vous seul le vérifiez à l'écran.

**Après l'autorisation seulement**, je :
1. applique le correctif à `ATO_Gold_Pilot.mq5`, **sans autre modification** ; le contrôle préalable vérifie que les sources restent celles de l'étiquette et du correctif d'empreinte `c0425dbdb3000f4d` ;
2. enregistre l'autorisation datée dans `AGENTS.md` et les tests ;
3. compile, rejoue dans le testeur (mêmes trades exigés), et vous donne l'empreinte du binaire `.ex5`.

Vous pouvez la vérifier vous-même :
```bash
shasum -a 256 "$HOME/Library/Application Support/net.metaquotes.wine.metatrader5/drive_c/Program Files/MetaTrader 5/MQL5/Experts/ATO/ATO_Gold_Pilot_Demo.ex5"
```
Attendu : `0b034b77d94df8f1ab48050048ec94dcf1d456b02580e1cbb0a27158632fa51c`. Le contrôle préalable `python3 mt5/preflight_demo.py` le compare aussi. **Entre-temps, ne recompilez rien** (`run_tester.py compile` ou `run_gold.py compile` recompileraient le robot démo). Si l'empreinte ne correspond pas, ne lancez rien : un fichier recompilé, même à l'identique, a une autre empreinte, et il faut alors me demander la nouvelle.

## H. Calendrier de la session : du lundi au vendredi
**Commencez un lundi**, après 01:00 heure serveur, quand les cotations ont repris. Le robot n'ouvre plus rien le vendredi à partir de 20:00 et clôture tout dès 22:00, heure serveur : **le vendredi soir, le compte est à plat sans aucune intervention**. La session ne peut donc pas déborder sur une sixième journée.

| Jour | Vous | Attendu |
|---|---|---|
| Lundi | `DEMO_PREFLIGHT.md`, section 8, étapes 1 et 2 : refus sans validation, puis démarrage | `START`, puis le panneau `COMPTE DEMO MetaQuotes-Demo` |
| Chaque matin, mardi à vendredi | nouvelle validation du jour, `VALIDE-DEMO-0.3.1-<AAAA.MM.JJ serveur>`, dans les paramètres du robot | panneau `ACTIF` ; sans validation, plus d'entrée, mais la position ouverte reste gérée |
| Pendant la semaine | surveillance (section 5), redémarrage avec position ouverte une fois (étape 5) | `RESUME`, position conservée |
| Vendredi | arrêt d'urgence, étape 6, puis clôture automatique à 22:00 | `HALT`, compte à plat |
| Vendredi soir | retirer le robot, couper *Algo Trading*, copier les fichiers, rapprochement (étape 7) | aucune position, aucun ordre en attente |

Le Mac reste branché et éveillé toute la semaine : `caffeinate -dims` dans un Terminal laissé ouvert.

## I. Arrêter à tout moment
Le plus rapide d'abord ; détails dans `DEMO_PREFLIGHT.md`, section 4.
1. Bouton **Algo Trading** : plus aucun nouvel ordre ; les positions gardent leur stop et leur objectif.
2. Clôture manuelle : **Boîte à outils → Trade**, clic droit sur la position → **Clôturer**.
3. Fichier d'arrêt, qui clôture tout et arrête définitivement le robot :
   ```bash
   touch "$HOME/Library/Application Support/net.metaquotes.wine.metatrader5/drive_c/users/$USER/AppData/Roaming/MetaQuotes/Terminal/Common/Files/ATO/EMERGENCY_STOP"
   ```
4. Sans le Mac : l'application **MetaTrader 5 sur téléphone**, connectée au même compte, permet de clôturer une position.

Une session arrêtée ne reprend pas en cours : on relit le journal, et toute reprise demande une nouvelle autorisation.

## J. Ce qui protège d'un compte réel
| Protection | Où |
|---|---|
| Le robot refuse tout compte qui n'est pas **démo et** sur `MetaQuotes-Demo`, au démarrage et avant chaque ordre, quels que soient les réglages | correctif démo, testé dans `quant/tests/test_mt5_experts.py` |
| Le robot du dépôt refuse de démarrer hors du testeur | code figé, contrôle préalable |
| *Algo Trading* se coupe au changement de compte | réglage de la section C |
| Aucun compte réel n'est enregistré dans le terminal | section D |
| Le testeur démarre avec `AllowLiveTrading=0` | `mt5/run_tester.py` |
