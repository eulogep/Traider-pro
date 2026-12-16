# EXP-0020 — Labo ORB étendu au Forex intrajournalier : EUR/USD et USD/JPY

**Verdict : rejeté.** 108 essais, aucun candidat. Simulations sur la période DEV seulement ; aucun ordre n'a été envoyé.

| Champ | Valeur |
|---|---|
| Version du code | `quant/src/ai_trader_optimizer/orb_lab/`, branche `lab/evaluator-v2-orb`, commit des hypothèses `625aa0d` |
| Hypothèses | `quant/orb_lab/hypotheses/` : OL-05 (EUR/USD), OL-06 (USD/JPY), commitées **avant** toute mesure |
| Données | EUR/USD 2017 (259 séances), USD/JPY 2019 (258 séances), M1, serveur MetaQuotes-Demo, spread observé |
| Critères | D1 à D8 d'origine, plus D9 et D10. Aucun seuil assoupli |
| Rapport | `docs/orb/RAPPORT_ORB_FOREX_2026-12-16.md` |

## Ce qui était écrit avant la mesure
- Une seule année par paire : puissance faible, aucune période hors échantillon définissable, donc **rejet ou non concluant possibles, candidat impossible**.
- Filtre d'actualités **non testable** : le calendrier des annonces programmées couvre 2020-2024, les données portent sur 2017 et 2019. L'écart est déclaré, pas comblé.
- Séance COMEX retirée, propre à l'or. Trois séances : Tokyo, Londres, New York.
- Le code de stratégie n'est pas modifié pour le Forex.

## Résultats
| | EUR/USD 2017 | USD/JPY 2019 |
|---|---|---|
| Essais | 54 | 54 |
| Positifs, coûts nominaux | 14 | 17 |
| Positifs, coûts stressés | **1** | **1** |
| Positifs, coûts sévères | **0** | **0** |
| Meilleur t (il faut 2,5) | **0,20** | **1,30** |
| Meilleur Sharpe annuel | 0,18 | 1,50 |
| Sharpe maximal attendu **par chance** | 2,63 | 4,46 |
| Réussite à 2 pour 1 (≥ 150 trades), médiane ; maximum | 30 % ; 45 % | 28 % ; 43 % |
| Candidats | **0** | **0** |

Sur les deux paires, le meilleur Sharpe observé est **inférieur** à celui qu'un tirage au hasard produirait sur le même nombre d'essais.

## La seule configuration qui atteint l'objectif de Thybor
Une sur 108 : USD/JPY, séance de Tokyo, range 15 min, entrée au contact, volume relatif ≥ 1,5.
**55 % de réussite à 2 pour 1** — mais sur **44 trades**, t = 1,30 pour un seuil de 2,5, et −6,2 % dès les coûts sévères.
Le filtre de volume qui produit ce taux divise le nombre de trades par cinq et n'a eu aucun effet stable dans EXP-0017.

## Réserves
- D10 (auditeur de risques extrêmes) rend **INSUFFISANT** sur les 108 essais : aucune hypothèse de choc n'est définie pour le groupe « forex ». Le critère n'est donc pas satisfait, il est **non évalué** : à lui seul il interdit tout candidat.
- Aucune commission n'est modélisée (inconnue pour ce serveur) : le verdict est d'autant plus indulgent.
- GBP/USD n'a pas été testé : aucun export n'existe sur cette machine.
