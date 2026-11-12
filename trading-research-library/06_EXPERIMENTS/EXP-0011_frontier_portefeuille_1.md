# EXP-0011 — Frontier, portefeuille à réglage unique sur trois actifs

**Verdict : inconclusif. 378 essais, aucun candidat.** Simulations sur les périodes DEV : un résultat sur DEV n'est jamais une preuve.

| Champ | Valeur |
|---|---|
| Version du code | laboratoire Frontier, branche `frontier/operation`, commit `11757ee` |
| Protocole | `quant/frontier/PROTOCOL.md` ; hypothèses `FH-61` à `FH-73`, commitées avant le premier essai |
| Marchés | XAUUSD, BTCUSDT, ETHUSDT, une seule règle et un seul réglage pour les trois |
| Périodes | DEV des composants ; aucune période scellée ouverte |
| Coûts et conditions | ceux d'EXP-0009 et d'EXP-0010 ; coûts crypto modélisés, à vérifier |
| Mesures | critères D1 à D8 sur le rendement journalier moyen des actifs qui cotent |
| Résultat | aucun candidat ; aucun t ≥ 2,5 |
| Documents d'origine | `quant/frontier/reports/2026-11-12_PORTEFEUILLE_1.md`, `quant/frontier/registry/trials.jsonl` |

## Pourquoi « inconclusif » et non « rejeté »
La bande de bruit (momentum intrajournalier d'après Zarattini, Aziz et Barbon 2024) est positive dans ses 12 configurations, sa famille se distingue du hasard au seuil de 10 % (Reality Check p = 0,063), et sa meilleure configuration passe sept critères sur huit. Elle échoue au seuil de significativité (t = 1,95 pour 2,5). Ce n'est ni une preuve ni une réfutation.

Toutes les autres familles sont négatives ou indiscernables du hasard en portefeuille, y compris le balayage de fin de New York issu de RL-0002.

## Réserve de l'audit indépendant (2026-11-12)
La mesure en portefeuille n'est pas celle d'un seul livre : un actif y pèse 100 % quand il cote seul et un tiers quand trois cotent, le placebo n'a pas les mêmes poids, et le nombre d'essais devrait se cumuler sur les quatre jeux. **Cette mesure est à refaire.** Son verdict, aucun candidat, n'en dépend pas.
