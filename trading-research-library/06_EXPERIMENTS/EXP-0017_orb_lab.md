# EXP-0017 — Labo ORB : cassure d'ouverture sur l'or, BTC et ETH, avec et sans annonces

**Verdict : rejeté.** 204 essais, aucun candidat. Simulations sur la période DEV seulement.

| Champ | Valeur |
|---|---|
| Version du code | `quant/src/ai_trader_optimizer/orb_lab/`, branche `lab/evaluator-v2-orb`, commits `fef252a` (hypothèses), `9b01993` (résultats), `2a6b3b5` (prototype MT5) |
| Hypothèses | `quant/orb_lab/hypotheses/` : OL-01 (or), OL-02 (BTC), OL-03 (ETH), OL-04 (annonces, or) |
| Périodes | or 2020-2024 ; BTC et ETH 2017-2022 ; aucune période scellée ouverte |
| Critères | D1 à D8 d'origine, plus D9 (stop, aucun renfort perdant) et D10 (auditeur de risques extrêmes) |
| Rapport | `docs/orb/RAPPORT_ORB_2026-12-16.md` |

## Résultats
- Meilleur t : 0,81 sur l'or, 0,65 sur BTC, 0,95 sur ETH, pour un seuil de 2,5.
- Positifs aux coûts stressés : 11 sur 96, 8 sur 54, 10 sur 54.
- Taux de réussite à 2 pour 1 : jamais 50 % parmi les réglages d'au moins 150 trades.
- Annonces économiques : 12 comparaisons au témoin, 12 intervalles qui contiennent zéro.
- MetaTrader 5 : 504 entrées sur 504 identiques à Python sur 2024.

## Réserves
- Le gain publié par Zarattini, Barbon et Aziz (2024) vient d'un choix quotidien de 20 actions parmi environ 7 000. **Ce test ne le réfute pas** : il dit que la cassure seule, sur un instrument unique, ne montre rien ici.
- Le spread de BTC et d'ETH est modélisé. Le Forex a été testé depuis, dans EXP-0020 (EUR/USD, USD/JPY) : rejeté également.
