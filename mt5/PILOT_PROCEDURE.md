# ATO Gold Pilot 0.3.1 : lancement, suivi, arrêt, redémarrage

**Statut du robot : techniquement fonctionnel, rentabilité NON démontrée.** Sa stratégie (Donchian H1, EMA H4, ATR) perd en simulation sur 2023 et 2024. Les gains simulés sur 2025-2026 n'y changent rien : ces périodes ne sont pas vierges, et ce n'est ni une validation ni une promesse. Le panneau, le fichier d'état et le tableau de suivi l'affichent en permanence.

**Le robot du dépôt refuse de démarrer hors du testeur. Aucun ordre sur un compte démo sans votre autorisation écrite pour cette version** (`DEMO_PROCEDURE.md`).

## Ce qui existe
| Besoin | Où |
|---|---|
| Achat et vente autonomes, stop et objectif sur chaque ordre, lots calculés au risque | `experts/ATO_Gold_Pilot.mq5` |
| Plafonds : 0,10 lot, 1 position, 2 entrées par jour, risque 0,5 %, perte du jour 1 %, drawdown 10 % | mêmes règles que v0.1.1, sauf le plafond de lots |
| Arrêt d'urgence, y compris sans cotation | fichier `ATO/EMERGENCY_STOP`, lu toutes les 5 secondes |
| Journal de chaque décision, intention d'ordre, résultat, retcode, ticket, erreur | `ATO/gold_pilot_journal.csv` |
| État courant, courbe de capital | `ATO/gold_pilot_status.json`, `ATO/gold_pilot_equity.csv` |
| Panneau sur le graphique | statut, état, liaison, solde, équité, P&L, drawdown, marge, lots, ordres, dernier refus, dernière erreur, positions |
| Tableau de suivi autonome | `cd quant && .venv/bin/python -W ignore ../mt5/session_report.py <nom>` |
| Reprise après redémarrage | `ATO/gold_pilot_state.txt` |

## Avant une session
1. Lancer `python3 mt5/preflight_demo.py` et lire `DEMO_PREFLIGHT.md`, qui détaille le contrôle et le déroulement dans MT5.
2. Aucun testeur en cours (`terminal64` fermé). Le terminal utilise le compte qu'il connaît : le robot ne lit, ne passe et ne stocke aucun identifiant.
3. Retirer tout `ATO/EMERGENCY_STOP` resté d'un essai.

## Lancement sur démo, après autorisation écrite uniquement
1. Appliquer le correctif, mettre à jour `AGENTS.md` et les tests pour enregistrer l'autorisation datée, compiler.
2. **Vous** ouvrez MT5, vérifiez le compte (démo, `MetaQuotes-Demo`, USD, hedging), activez *Algo Trading* **d'abord** : sinon le démarrage est refusé.
3. Vous attachez le robot à XAUUSD en M15 et saisissez `InpHumanApproval` = `VALIDE-DEMO-0.3.1-<AAAA.MM.JJ du jour, heure serveur>`. Elle expire chaque jour : expirée, plus aucune nouvelle entrée, mais une position ouverte reste gérée.
4. Le journal doit montrer `START`, sans `HALT` ni `MANAGE_ONLY`.
5. Première session conseillée : 5 jours ouvrés, réglages par défaut, Mac éveillé, puis lecture du journal contre l'historique du compte. Une seule journée a de bonnes chances de ne montrer aucun ordre.

## Suivi
Panneau pendant la session. Ensuite, copier les fichiers `ATO/gold_pilot_*` depuis les fichiers communs vers `mt5/results/gold/` et générer le tableau de suivi.
**On arrête** si un ordre sort des limites, si une position n'a pas de stop, si le journal et l'historique du compte divergent, ou si `ALERT NO_TICKS` persiste en séance.

## Arrêt
| Situation | Geste | Effet |
|---|---|---|
| Suspendre les nouveaux ordres | bouton *Algo Trading* | positions gardées avec leurs stops ; le robot ne peut plus clôturer tant qu'il est coupé |
| Tout arrêter | créer `ATO/EMERGENCY_STOP` | arrêt en 5 secondes au plus, clôture de tout, écrit dans l'état. Marché fermé, sans connexion ou *Algo Trading* coupé : la clôture attend, le stop reste |
| Fin de session normale | retirer le robot du graphique | état sauvé, positions **gardées** avec leurs stops ; les fermer d'abord si l'on veut finir à plat |

## Redémarrage
Rattacher le robot au graphique. Il relit l'état et écrit `RESUME` : pic d'équité, début de journée, entrées du jour, série de pertes, pause et arrêt sont conservés, et le journal continue. Aucune décision avant la bougie H1 suivante.
- **Après un arrêt** (`HALT`) : il reste à l'arrêt. Seul un humain le lève, après relecture du journal, en supprimant `ATO/EMERGENCY_STOP` s'il existe et `ATO/gold_pilot_state.txt`. Le pic d'équité repart alors de zéro : c'est un nouveau départ, à noter.
- **État illisible** : démarrage refusé, à inspecter. Le robot ne repart jamais en oubliant ce qu'il savait.
- **Position déjà ouverte au redémarrage** : gérée par son identifiant magique. Ce cas ne peut pas se reproduire dans le testeur et sera à observer en démo.

## Limites connues
- **Non observés hors testeur :** coupure réseau réelle, redémarrage avec position ouverte, clôture partielle par le courtier, glissement réel. La première session démo sert aussi à cela.
- **Panneau non capturé en image :** son contenu passe par le même code que le fichier d'état, qui est vérifié. Son rendu reste à voir sur le graphique.
- **L'alerte `NO_TICKS` se déclenche sur un historique incomplet** : 343 alertes sur 2026 en 0.3.0, utilisables comme signal de qualité des données, pas comme incident.
- **Terminal fermé ou Mac en veille :** seuls le stop et l'objectif agissent chez le courtier. Sortie à 72 h, clôture du vendredi et limites de perte attendent le retour du robot.
- **Le robot ne distingue pas deux comptes démo de `MetaQuotes-Demo`** : il ne lit pas le numéro de compte. Vous le vérifiez à l'écran.
- **Serveur de démo :** coûts, glissement et horaires ne sont pas ceux d'un compte réel.
