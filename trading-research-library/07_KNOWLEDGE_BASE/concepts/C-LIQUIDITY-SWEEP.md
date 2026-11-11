# C-LIQUIDITY-SWEEP — Balayage de liquidité puis retournement

Fiche conceptuelle commune : chaque source garde sa propre fiche ; celle-ci compare les variantes et rassemble ce que le projet sait déjà. **Une expérience n'est pas dupliquée : elle se rattache ici.**

## Définition
Le prix dépasse un extrême évident (plus haut ou plus bas récent, extrême d'une séance) où des ordres stop seraient groupés, puis repart dans l'autre sens. Mécanisme supposé : les stops déclenchés fournissent la contrepartie d'un mouvement inverse.

## Variantes rencontrées
| Ressource | Niveau balayé | Confirmation | Entrée | Stop / objectif |
|---|---|---|---|---|
| RL-0001 | plus hauts récents, non définis | clôture revenue sous le niveau, CHoCH, BOS, retour dans le FVG | après rejet du FVG | au-dessus du sweep / creux inférieurs |
| RL-0002 | plus haut ou plus bas des dernières heures de New York | **aucune** | immédiate, dès la prise | **inconnus** |

## Ce que le projet a déjà mesuré
- `mt5/V03_ROADMAP.md`, section 2, sur l'or 2020-2024 : pas de suite après un choc de prix (z ≥ 3 : t −0,10 sur 1 929 événements) ; ratio de variance proche de 1 en range, donc pas de retour à la moyenne mesurable. Ce n'est pas le même signal, mais un retournement après un balayage n'a pas d'appui dans nos mesures.

## Expériences
EXP-0008 (proposée, non lancée).

Les ressources liées sont tenues à jour dans `catalog.json` et `INDEX.md`. Un résultat négatif n'est jamais effacé.
