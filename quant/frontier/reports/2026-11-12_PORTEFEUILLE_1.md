# Opération Frontier — portefeuille à réglage unique sur trois actifs (2026-11-12)

**Simulations sur les périodes DEV des composants.** Aucun chiffre n'est une performance réalisable. Tableau complet : `2026-11-12_PF3_dev_criblage_1.md`.

## Question posée
Les criblages par actif laissaient une piste commune : la bande de bruit. Plutôt que de retenir le meilleur réglage de chaque actif, ce qui aurait multiplié les essais, **une seule règle et un seul réglage ont été appliqués aux trois actifs à la fois** (or, BTC, ETH). Les 13 familles ont été composées, et non la seule qui semblait la meilleure, pour que le compte des essais reste honnête : 378 essais de portefeuille.

## Résultat : aucun candidat
- **Aucune configuration n'atteint t ≥ 2,5.** La chance seule donnerait un Sharpe annualisé maximal d'environ 0,96 sur 378 essais.
- **Bande de bruit :** 12 configurations positives sur 12 au coût stressé ; Reality Check de la famille p = 0,063 ; walk-forward +22,8 %, t = 1,62. La meilleure configuration (ouverture du COMEX, bande × 1,5, stop 0,5 ATR) : 1 945 trades, +22,8 % au coût stressé, +4,1 % au coût sévère, t = 1,95, drawdown 5,4 %, 6 années positives sur 8, tous ses voisins de grille positifs. **Elle n'échoue qu'au seuil de significativité.**
- **Momentum Asie → Londres :** t = 2,30 au mieux, voisins insuffisants, walk-forward insuffisant.
- **Tout le reste est négatif ou indiscernable du hasard,** y compris le balayage de fin de New York (Reality Check p = 0,67 en portefeuille).

## Ce que cela veut dire
1. **Il n'y a toujours aucune stratégie candidate.** Aucune période scellée n'est ouverte.
2. **La bande de bruit est une piste réelle mais insuffisante :** même signe sur trois actifs, plateau de paramètres complet, survie au coût sévère, mais une significativité trop faible pour exclure la chance. L'honnêteté impose de la classer « inconclusive », pas « prometteuse ».
3. **Limite de cette mesure :** les périodes DEV de l'or et de la crypto ne se recouvrent que de 2020-01 à 2022-03 ; le portefeuille diversifie donc peu.

## Suite proposée
- Une version plus fidèle à l'article d'origine (stop suiveur sur la bande, sortie à la clôture), pré-enregistrée, avec très peu de configurations.
- La famille la mieux documentée dans la littérature reste à tester : tendance diversifiée à pas journalier avec ciblage de volatilité.
- L'audit indépendant du simulateur, interrompu deux fois par la limite d'usage, conditionne tous ces résultats.
