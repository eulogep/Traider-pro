# EXP-0013 — Frontier, momentum en série temporelle sur 7 paires de change

**Verdict : rejeté.** Simulations sur la période DEV (1999-2012). Un résultat sur DEV n'est jamais une preuve.

| Champ | Valeur |
|---|---|
| Version du code | laboratoire Frontier audité, branche `frontier/operation`, commit `f7eb769` |
| Protocole | `quant/frontier/PROTOCOL.md` d'origine ; hypothèse `FH-91`, commitée avant le premier essai |
| Marchés | EURUSD, USDJPY, GBPUSD, AUDUSD, USDCAD, USDCHF, NZDUSD |
| Données | cours de référence de l'euro de la BCE (source : BCE), un cours indicatif par jour |
| Périodes | DEV 1999-01-04 → 2012-12-31 ; SEL et VAL scellées, non ouvertes |
| Coûts et conditions | modélisés : 1,5 point de base par unité échangée, 1,5 % par an de financement ; un seul livre, un septième du capital par paire, 10 % de volatilité visée |
| Résultat | 8 configurations, aucune significative |
| Documents d'origine | `quant/frontier/reports/2026-11-13_FX7_dev_tendance_1.md`, `quant/frontier/registry/trials.jsonl` |

## Résultats
| Recul (fixings) | Révision | Net stressé sur 14 ans | t | Net sévère |
|---|---|---|---|---|
| 21 | 5 / 21 | −22,8 % / −25,8 % | −0,99 / −1,18 | −50 % |
| 63 | 5 / 21 | −11,1 % / −10,1 % | −0,47 / −0,43 | −36 % / −34 % |
| 126 | 5 / 21 | +2,4 % / −4,2 % | +0,10 / −0,18 | −22 % / −27 % |
| **252 (règle publiée)** | 5 / **21** | +12,0 % / **+22,4 %** | +0,50 / **+0,93** | −10 % / **+0,9 %** |

- La règle publiée par Moskowitz, Ooi et Pedersen (12 mois, révision mensuelle) est la meilleure, ce qui est cohérent avec la littérature, mais elle ne rapporte que 1,6 % par an pour un drawdown de 18 % : **rien de significatif.**
- Les reculs courts perdent de l'argent.
- DEV couvre 1999-2012, une période connue pour être favorable au suivi de tendance sur le change. Un résultat aussi faible là n'encourage pas à ouvrir la suite.

## Réserves
- **Cours indicatifs, sans portage :** une position de change réelle touche ou paie le différentiel de taux, absent d'une série au comptant. Les articles portent sur des contrats à terme, qui l'incluent, et sur 58 marchés. Ce test ne réfute donc pas la littérature : il dit que la version accessible avec nos données ne montre rien.
- **Coûts modélisés**, à remplacer par ceux du courtier.
