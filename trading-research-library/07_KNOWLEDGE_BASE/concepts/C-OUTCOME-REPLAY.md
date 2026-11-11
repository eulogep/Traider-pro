# C-OUTCOME-REPLAY — Rejeu des issues possibles d'un trade

Fiche conceptuelle commune : chaque source garde sa propre fiche ; celle-ci compare les variantes et rassemble ce que le projet sait déjà. **Une expérience n'est pas dupliquée : elle se rattache ici.**

## Définition
Avant d'entrer, estimer la fréquence « objectif d'abord », « stop d'abord » ou « ni l'un ni l'autre » d'un plan, par simulation et par rejeu de la même règle sur l'historique.

## Variantes rencontrées
| Ressource ou outil | Méthode |
|---|---|
| RL-0006 (`trader-timemachine`) | 10 000 séances recomposées en tirant chaque bougie de 5 min parmi celles des 59 séances précédentes à la même heure ; règle rejouée sur ces 59 séances ; graine fixe |
| RL-0005 | présentation promotionnelle du précédent |
| Projet, v0.3 | placebo : 1 000 tirages de mêmes tailles, sens et durées, départ au hasard dans la même semaine (`mt5/compare_v03.py`, branche `experiment/ato-gold-v03`) |

## Ce que le projet a déjà mesuré
- Le tirage indépendant de bougies casse l'autocorrélation : c'est une **approximation**, utile comme diagnostic, jamais comme validation.

## Expériences
aucune.

Les ressources liées sont tenues à jour dans `catalog.json` et `INDEX.md`. Un résultat négatif n'est jamais effacé.
