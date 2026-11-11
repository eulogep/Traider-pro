# C-SESSION-EFFECTS — Comportements liés aux séances (Asie, Londres, New York)

Fiche conceptuelle commune : chaque source garde sa propre fiche ; celle-ci compare les variantes et rassemble ce que le projet sait déjà. **Une expérience n'est pas dupliquée : elle se rattache ici.**

## Définition
Hypothèse que le comportement du prix dépend de la séance : liquidité, participants, publication d'informations.

## Variantes rencontrées
| Ressource ou expérience | Hypothèse | Sens |
|---|---|---|
| EXP-0001 (v0.2 S1) | dérive haussière pendant la séance asiatique | achat |
| EXP-0003 (v0.2 S3) | l'information de Londres casse le range de la nuit | suivre la cassure |
| RL-0002 | l'Asie balaie l'extrême de fin de New York puis se retourne | contre le balayage |

## Ce que le projet a déjà mesuré
- EXP-0001 : **rejetée** (t = 1,25 puis −0,36 sur 2020-2022).
- EXP-0003 : **rejetée** (−59,14 $ puis +187,73 $, t = 0,18).
- Heures du serveur de démo : spread de l'or de 0,14-0,16 $ entre 23:00 et 01:00 contre 0,07-0,08 $ ailleurs ; **aucune exécution de 23:00 à 23:59** ; cotations interrompues jusqu'à 01:00 (`mt5/V03_ROADMAP.md`, `mt5/DEMO_PREFLIGHT.md`).
- Amplitude moyenne d'une minute de 15:00 à 17:00 environ 1,9 fois la moyenne des heures.

## Expériences
EXP-0001, EXP-0003 (rejetées) ; EXP-0008 (proposée).

Les ressources liées sont tenues à jour dans `catalog.json` et `INDEX.md`. Un résultat négatif n'est jamais effacé.
