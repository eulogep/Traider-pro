# C-RISK-GATES — Garde-fous de risque avant et pendant l'exécution

Fiche conceptuelle commune : chaque source garde sa propre fiche ; celle-ci compare les variantes et rassemble ce que le projet sait déjà. **Une expérience n'est pas dupliquée : elle se rattache ici.**

## Définition
Contrôles qui bloquent une entrée (taille, perte maximale, limite du jour, horaires) et arrêtent une session, sans jamais bloquer une sortie.

## Variantes rencontrées
| Ressource ou robot | Garde-fous |
|---|---|
| RL-0003 | budget fixe, arrêt de session à −20 %, liste d'exclusion |
| RL-0006 (`trader-risk`, `trader-broker`) | stop obligatoire, perte maximale par trade et par jour, nombre de trades, fenêtre, liquidités, trois validations ; sorties jamais bloquées |
| Projet : ATO Gold Pilot 0.3.1 | 0,10 lot, 1 position, 2 entrées par jour, risque 0,5 %, perte du jour 1 %, drawdown 10 % avec arrêt définitif, arrêt d'urgence, reprise d'état (`mt5/PILOT_PROCEDURE.md`) ; 14 protections vues dans le testeur |

## Ce que le projet a déjà mesuré
- Les protections du Pilot ont été **vues en action** dans le testeur (EXP-0007). Elles ne rendent pas la stratégie rentable : elles bornent la perte.

## Expériences
EXP-0007.

Les ressources liées sont tenues à jour dans `catalog.json` et `INDEX.md`. Un résultat négatif n'est jamais effacé.
