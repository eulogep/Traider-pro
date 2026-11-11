# EXP-0004 — v0.3 H1 : momentum lent sur 63 jours

**Verdict : rejeté.** Expérience terminée avant la création de la bibliothèque. Cette fiche la **référence** ; elle ne la refait pas et ne change ni son critère ni son résultat.

| Champ | Valeur |
|---|---|
| Version du code | ATO_Gold_EA_v03, branche experiment/ato-gold-v03 (82ae37d, clôture ef9e9e4) |
| Marchés | XAUUSD |
| Périodes | répétition 2020-2024 seulement ; 2017-2019 et 2015-2016 non consommées |
| Coûts et conditions | XAUUSD M15, modèle 0, 10 000 USD, 1:100 ; décisions sur coûts stressés : spread × 2,5, swap × 1,5 |
| Mesures | t de la différence avec l'or à même exposition, centile du placebo, changements de position, drawdown |
| Résultat | rejetée sur la répétition : t = −0,12 contre l'or à même exposition, 79,3ᵉ centile du placebo, 46 changements en 5 ans |
| Documents d'origine | `mt5/V03_PROTOCOL.md`, `mt5/V03_CLOSURE.md` |

Les chiffres sont des simulations du Strategy Tester, sans valeur de promesse. Une nouvelle idée sur le même concept passe par un nouveau protocole et une nouvelle expérience.
