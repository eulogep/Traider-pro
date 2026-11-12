# EXP-0010 — Frontier, criblage n° 1 de BTCUSDT et ETHUSDT

**Verdict : rejeté. 378 configurations par actif, aucun candidat.** Simulations sur DEV (2017-08 → 2022-03), avec des coûts **modélisés** : un résultat sur DEV n'est jamais une preuve.

| Champ | Valeur |
|---|---|
| Version du code | laboratoire Frontier, branche `frontier/operation`, commit `479f989` |
| Protocole | `quant/frontier/PROTOCOL.md` ; hypothèses `FH-21` à `FH-33` (BTC) et `FH-41` à `FH-53` (ETH), commitées avant le premier essai |
| Marchés | BTCUSDT, ETHUSDT (archive publique Binance, barres de 5 min) |
| Périodes | DEV 2017-08-17 → 2022-03-31 ; SEL et VAL scellées, non ouvertes |
| Coûts et conditions | spread modélisé de 4 et 6 points de base × 1,5 ; financement de 0,05 % par nuit à l'achat ; **à vérifier auprès d'un courtier MT5** ; 0,5 % du capital risqué par trade |
| Mesures | critères D1 à D8 |
| Résultat | aucun candidat ; une configuration par actif à t ≥ 2,5, aucune ne passe les huit critères |
| Documents d'origine | `quant/frontier/reports/2026-11-12_CRIBLAGE_1_CRYPTO.md`, `quant/frontier/registry/trials.jsonl` |

## Ce que cela dit des ressources de la bibliothèque
- **RL-0002** (balayage de fin de New York pendant l'Asie) : positif au coût stressé dans 52 cas sur 64 pour BTC et 42 sur 64 pour ETH ; la famille ne se distingue pas du hasard (Reality Check p = 0,28 et 0,29). Avec l'or (EXP-0009), c'est un petit effet de même signe sur trois actifs, **non significatif** et très sensible aux coûts.
- **RL-0003 et RL-0004** (ressources crypto) : elles ne donnaient aucune règle ; rien à en dire de plus.

## Piste notée, sans valeur de preuve
**Bande de bruit** (momentum intrajournalier d'après Zarattini, Aziz et Barbon 2024) : 12 configurations sur 12 positives sur BTC et sur ETH, 11 sur 12 sur l'or. Aucune configuration n'atteint t ≥ 2,5 ; sur BTC le gain vient surtout de 2019. Une fiche d'hypothèse à réglage unique pour les trois actifs est la suite proposée ; chaque essai sera compté.
