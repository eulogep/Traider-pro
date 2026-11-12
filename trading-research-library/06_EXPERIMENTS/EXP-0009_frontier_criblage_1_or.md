# EXP-0009 — Frontier, criblage n° 1 de l'or : 13 hypothèses intrajournalières pré-enregistrées

**Verdict : rejeté. 378 configurations, aucun candidat.** Simulations sur la période DEV (2020-2024), déjà consultée par le projet : un résultat sur DEV n'est jamais une preuve, dans un sens comme dans l'autre.

| Champ | Valeur |
|---|---|
| Version du code | laboratoire Frontier (`quant/src/ai_trader_optimizer/frontier/`), branche `frontier/operation`, commits `c3ed4a3` (code), `df6ba4e` (hypothèses), `6136187` (résultats) |
| Protocole | `quant/frontier/PROTOCOL.md`, fixé avant toute mesure ; écart n° 1 daté, sans effet sur ce verdict |
| Hypothèses | `quant/frontier/hypotheses/FH-01` à `FH-13`, commitées avant leur premier essai |
| Marchés | XAUUSD |
| Périodes | DEV 2020-01-01 → 2024-12-31 ; aucune période scellée ouverte |
| Coûts et conditions | barres M1 du serveur de démonstration ; décisions au coût stressé (spread × 2,5, glissement 0,05 $) ; 0,5 % du capital risqué par trade |
| Mesures | critères D1 à D8 : taille, t de Newey-West, stabilité, placebo et dérive, plateau, walk-forward, coût sévère, drawdown |
| Résultat | aucun candidat ; meilleur t = 2,20 pour un seuil de 2,5 ; Reality Check par famille p ≥ 0,21 |
| Documents d'origine | `quant/frontier/reports/2026-11-12_DIAGNOSTIC_ET_CRIBLAGE_1.md`, `quant/frontier/registry/trials.jsonl` |

## Ce que cela dit des ressources de la bibliothèque
- **RL-0002** (balayage de fin de New York pendant l'Asie) : 64 variantes, 4 positives au coût stressé, meilleur t = 0,17. Un petit effet brut existe au coût nominal (52 sur 64), mais ce coût est le spread minimal de la minute, optimiste à cette heure. Ce n'est **pas** l'exécution du protocole d'EXP-0008, qui reste « proposé » et inchangé ; c'est un indice défavorable de plus.
- **RL-0001** (balayage puis retournement, lecture simplifiée sans CHoCH ni FVG) : balayage du range asiatique par Londres, 16 variantes, aucune positive au coût stressé. Les règles complètes de la vidéo n'ont pas été testées : six définitions y manquent toujours.
- **RL-0006** (cassure du range d'ouverture) : 108 variantes sur l'or, aucune ne survit au coût sévère. Le dépôt concluait lui-même « close to a coin flip » sur actions.

## Pistes notées, sans valeur de preuve
Momentum Asie → Londres (t = 2,20) et bande de bruit à l'ouverture du COMEX (t = 1,50). Ce sont les deux meilleurs résultats parmi 378 : la chance seule en produit d'aussi bons. Leurs voisins de grille ne tiennent pas.

Une nouvelle idée sur ces concepts passe par une nouvelle fiche d'hypothèse et de nouveaux essais, comptés.
