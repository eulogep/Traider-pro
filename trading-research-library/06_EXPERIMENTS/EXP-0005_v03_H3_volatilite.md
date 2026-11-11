# EXP-0005 — v0.3 H3 : exposition à l'or gérée par la volatilité

**Verdict : rejeté.** Expérience terminée avant la création de la bibliothèque. Cette fiche la **référence** ; elle ne la refait pas et ne change ni son critère ni son résultat.

| Champ | Valeur |
|---|---|
| Version du code | ATO_Gold_EA_v03, branche experiment/ato-gold-v03 (82ae37d, clôture ef9e9e4) |
| Marchés | XAUUSD |
| Périodes | répétition 2020-2024 seulement |
| Coûts et conditions | XAUUSD M15, modèle 0, 10 000 USD, 1:100 ; coûts stressés : spread × 2,5, swap × 1,5 |
| Mesures | drawdown moyen contre lot fixe, net stressé |
| Résultat | rejetée : drawdown moyen 4,23 % contre 4,40 % à lot fixe (15 % de baisse exigés) ; net stressé +882,88 $ contre +732,86 $ |
| Documents d'origine | `mt5/V03_PROTOCOL.md`, `mt5/V03_CLOSURE.md` |

Les chiffres sont des simulations du Strategy Tester, sans valeur de promesse. Une nouvelle idée sur le même concept passe par un nouveau protocole et une nouvelle expérience.
