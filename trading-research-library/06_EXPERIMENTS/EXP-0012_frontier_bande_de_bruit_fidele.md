# EXP-0012 — Frontier, bande de bruit fidèle à la publication, sur l'or, BTC et ETH

**Verdict : rejeté.** Simulations sur les périodes DEV. Un résultat sur DEV n'est jamais une preuve, dans un sens comme dans l'autre.

| Champ | Valeur |
|---|---|
| Version du code | laboratoire Frontier audité, branche `frontier/operation`, commit `d61efb1` |
| Protocole | `quant/frontier/PROTOCOL.md` d'origine ; hypothèses `FH-81` à `FH-83`, commitées avant le premier essai |
| Marchés | XAUUSD, BTCUSDT, ETHUSDT |
| Périodes | DEV seulement ; aucune période scellée ouverte |
| Coûts et conditions | coûts stressés ; coûts crypto modélisés, à vérifier ; 0,5 % du capital risqué par trade au stop de sécurité |
| Mesures | critères D1 à D8 |
| Résultat | 12 configurations, t de −0,71 à +0,28 ; aucune ne survit au coût sévère |
| Documents d'origine | `quant/frontier/reports/2026-11-13_*_dev_criblage_2.md`, `quant/frontier/registry/trials.jsonl` |

## Ce qui a été testé
La règle de Zarattini, Aziz et Barbon (2024) telle que je la connais : toutes les 30 minutes, long au-dessus de la bande haute **et** du prix moyen pondéré de la séance, short sous la bande basse et sous ce prix moyen, à plat sinon ; sortie quand le signal change ou à 16:00 New York.

| Actif | Net au coût stressé | Net au coût nominal | t |
|---|---|---|---|
| Or | −0,8 à −2,6 % | +1,3 à +4,0 % | −0,31 à −0,71 |
| BTC | −0,6 à −3,9 % | −1,0 à +1,8 % | −0,17 à −0,64 |
| ETH | +0,4 à +1,0 % | +2,0 à +4,4 % | +0,13 à +0,28 |

## Ce que cela change
La piste « bande de bruit » relevée dans EXP-0009, EXP-0010 et EXP-0011 venait d'une **adaptation** (une entrée par jour, stop fixe, tenue jusqu'à 16:00). La règle publiée, appliquée aux mêmes actifs, ne donne rien. Un effet qui dépend à ce point de la façon de sortir est fragile : **la piste est déclassée**.

## Réserves
- La règle est citée de mémoire ; la vérification du texte de l'article est en cours. Si elle diffère, ce sera une nouvelle fiche, et ce résultat restera.
- L'article porte sur un ETF d'actions américaines avec une enchère d'ouverture. L'or et la crypto n'en ont pas : ce test ne dit rien de la stratégie sur son marché d'origine.
