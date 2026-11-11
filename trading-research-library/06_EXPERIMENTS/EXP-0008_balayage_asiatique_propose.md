# EXP-0008 — Balayage asiatique du haut ou du bas de fin de séance New York, puis retournement (XAUUSD)

**Statut : proposé. Non codé, non lancé.** Aucune période n'est consommée. Source : RL-0002 ; concepts C-LIQUIDITY-SWEEP et C-SESSION-EFFECTS.

## Pourquoi cette expérience
L'idée est datée, simple et réfutable sur des données que le projet possède déjà. Elle teste un mécanisme **opposé** à EXP-0003, qui suivait la cassure du range asiatique, et distinct de EXP-0001, une dérive haussière. Ces deux expériences ont été rejetées.

## À figer par écrit AVANT la première mesure
Une seule version, jamais choisie d'après les résultats :
1. **Fenêtre « dernières heures de New York »** : heures serveur exactes, changements d'heure compris.
2. **Séance asiatique** : début et fin, en heure serveur. Dans les données du serveur, les cotations reprennent à 01:00 et aucune exécution n'est possible de 23:00 à 23:59.
3. **Déclencheur** : toucher, dépassement minimal, mèche ou clôture, et unité de temps.
4. **Si les deux niveaux sont pris la même nuit** : premier seulement, ou aucun.
5. **Stop, objectif, sortie temporelle, taille** : absents de la source, donc à fixer a priori, par exemple en ATR, avec justification écrite.
6. **Coûts** : spread de nuit réel et stress de la v0.3 (spread × 2,5, swap × 1,5).
7. **Comparateurs** : placebo aux mêmes heures et durées en sens aléatoire, EXP-0003 sur la même période, or détenu à même exposition.
8. **Critères de rejet** : écrits avant, sur le modèle de `mt5/V03_PROTOCOL.md`.
9. **Périodes** : 2020-2024 sert de répétition, déjà consultée. 2017-2019 et 2015-2016 sont **réservées** ; les consommer exige une **décision du propriétaire** et un protocole scellé. 2025-2026 peut rejeter, jamais valider.

## Ce qui ne sera pas fait
- Aucune optimisation de la fenêtre ou du déclencheur.
- Aucune présentation des 90 % ou des 80 000 $ annoncés dans la source comme une référence à atteindre.
- Aucune exécution sur un compte.

## Prochaine étape
Une décision du propriétaire : formaliser ou non. La lancer exigerait aussi d'autoriser un nouveau backtest, **ce qui n'est pas autorisé à ce jour** (objectif du 2026-11-11 : préparation seulement).
