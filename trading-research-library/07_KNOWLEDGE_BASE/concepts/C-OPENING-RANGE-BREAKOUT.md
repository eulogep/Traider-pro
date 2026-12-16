# C-OPENING-RANGE-BREAKOUT — Cassure d'un range d'ouverture ou de séance

Fiche conceptuelle commune : chaque source garde sa propre fiche ; celle-ci compare les variantes et rassemble ce que le projet sait déjà. **Une expérience n'est pas dupliquée : elle se rattache ici.**

## Définition
On mesure le plus haut et le plus bas d'une fenêtre initiale (premières minutes d'une séance, nuit asiatique), puis on suit la cassure de ce range.

## Variantes rencontrées
| Ressource ou expérience | Marché | Range | Entrée | Sortie |
|---|---|---|---|---|
| EXP-0003 (v0.2 S3) | XAUUSD | barres de 02:00 à 09:00 | barre H1 de 10:00 à 15:00 qui clôture hors du range | stop, objectif, ou 22:00 |
| RL-0006 (`trader-entry`) | actions américaines | 15 premières minutes | première bougie de 5 min qui clôture au-dessus ; achat seulement | stop au milieu du range, objectif 1R, 15:55 |
| EXP-0017 (labo ORB) | XAUUSD, BTCUSDT, ETHUSDT | 5 à 60 premières minutes, quatre séances à l'heure locale et 00:00 UTC | contact, clôture 5 min ou retest | stop obligatoire ; objectif 1R à 3R ou fin de séance |

## Ce que le projet a déjà mesuré
- EXP-0003 : **rejetée** sur l'or.
- EXP-0009 et EXP-0010 : 108 ORB par jeu, **rejetées** sur l'or, BTC et ETH.
- EXP-0017 : 204 essais, **rejetée** ; aucun filtre, y compris les annonces économiques, ne produit de candidat.
- RL-0006 : sur son propre exemple, le dépôt conclut « close to a coin flip » (13 objectifs, 15 stops, 5 sans issue sur 33 déclenchements), non vérifié par nous.

## Expériences
EXP-0003, EXP-0009, EXP-0010 et EXP-0017 (rejetées).

Les ressources liées sont tenues à jour dans `catalog.json` et `INDEX.md`. Un résultat négatif n'est jamais effacé.
