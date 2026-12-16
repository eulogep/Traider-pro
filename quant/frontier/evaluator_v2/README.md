# Évaluateur V2 — état, date d'effet et périmètre

**Date d'effet : 2026-12-16. Prospectif seulement :** il s'applique aux essais enregistrés à partir de cette date. Les verdicts, rapports et fichiers scellés antérieurs ne changent pas, et l'ancien évaluateur (`ai_trader_optimizer/frontier/`) n'est pas modifié.

## Ce qui compose V2
| Critère | Contenu | Origine |
|---|---|---|
| D1 à D8 | inchangés, D2 compris (t de Newey-West ≥ 2,5 **et** Sharpe déflaté ≥ 0,90, variance observée) | protocole Frontier |
| **D9** | un stop sur chaque trade, jamais d'ajout à une position perdante | décision du propriétaire, 2026-12-16 |
| **D10** | verdict `SANS VETO` de l'auditeur de risques extrêmes ; `INSUFFISANT` ne suffit pas | EXP-0018 |

**La correction 2a n'en fait pas partie.** Le contre-audit a échoué sur la règle écrite avant ses résultats (`DECISION_2A.md`). Sa version robuste a échoué aussi (`PROTOCOLE_2A_ROBUSTE.md`). 2a reste affichée à titre exploratoire, sans effet sur un verdict.

## Ce que chaque pièce vaut
| Pièce | Statut | Preuve |
|---|---|---|
| D1 à D10 appliqués au labo ORB | fonctionnel, testé | 204 essais jugés (`quant/orb_lab/reports/`) |
| Auditeur de risques extrêmes | fonctionnel ; **critère de faux positifs non atteint** | ≤ 1,3 % de dangereuses acceptées ; jusqu'à 24,3 % de saines refusées |
| 2a, 2a robuste | refusées | contre-audit et EXP-0019 |
| Branchement de D9 et D10 dans l'ancien paquet Frontier | **non fait, volontairement** | Frontier est préservé ; un futur lot d'hypothèses doit passer par le juge du labo |

## Moteur de risque : ce qui existe, ce qui manque
Le moteur indépendant et déterministe existait déjà (`frontier/risk.py`, `frontier/execution.py`). Il n'a pas été réécrit.

| Demande | État |
|---|---|
| Taille calculée depuis le stop, jamais arrondie vers le haut | couvert |
| Perte du jour (2 %), baisse maximale (10 %), série de pertes, nombre d'ordres | couvert |
| Une position par instrument, aucun renfort | couvert |
| Exposition totale et par groupe, marge | couvert |
| Cotation périmée, spread anormal, horloge, erreur interne : refus | couvert |
| Corrélations | **partiel** : groupes fixés à la main, aucune mesure en continu |
| Exposition limitée par un choc de prix | **absent** du moteur ; vérifié seulement avant, par l'auditeur |
| Fermeture pendant une panne du courtier ou un saut de prix | **impossible à garantir** |

**Un stop et une limite de perte sont des ordres, pas des garanties.** Un saut de prix ou une coupure peut coûter plus que la limite affichée.

## Commandes
```bash
cd quant && PYTHONPATH=src .venv/bin/python frontier/evaluator_v2/recheck_2a.py     # anciens essais rejugés avec 2a
.venv/bin/python -m pytest -q tests/test_evaluator_v2_extreme_risk.py tests/test_orb_lab.py
```
