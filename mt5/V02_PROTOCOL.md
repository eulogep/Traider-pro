# Protocole d'ATO Gold EA v0.2, fixé le 2026-11-08 avant tout test de ces stratégies

**But.** Chercher si une règle simple fait mieux que v0.1.1, sur un mécanisme de marché plausible, sans moyenne à la baisse. Ce protocole
ne promet aucune rentabilité et n'autorise aucun ordre sur un compte : tout se passe dans le Strategy Tester.

**Déjà vu avant ce protocole** (`mt5/RESEARCH_V02.md`) : les résultats de v0.1.x sur 2023 et 2024, de la grille des robots commerciaux
sur 2023 et 2024, l'heure de leurs entrées, et le résultat à horizon fixe de ces entrées. La hausse de l'or sur ces deux années est connue.
**Pas regardé :** le rendement de l'or par heure de la journée, ni aucun résultat des trois règles ci-dessous. Les bandes horaires viennent
de la structure publique des séances, pas d'un balayage des données.
Les années 2025 et 2026 ne sont pas vierges pour le chercheur : `ATO_Baseline` y a tourné et l'effondrement de V3.70 en 2026 était
connu. Leurs bougies n'ont pas servi et ne serviront pas à construire ces règles.

## Commun aux trois stratégies (identique à v0.1.1)
XAUUSD, graphique M15, modèle 0, 10 000 USD, 1:100, sans commission, décision à la première cotation d'une nouvelle barre H1 sur barres
closes. Stop 2 ATR14 H1, objectif 3 ATR14 H1, risque 0,5 % de l'équité, une position à la fois. Toutes les protections de v0.1.1 sont
gardées sans changement, y compris le budget de drawdown de 10 % qui peut bloquer les entrées jusqu'à la fin de l'année testée.

Fuseau : heure du serveur (Europe/Athens). Les bandes horaires ne suivent pas les changements d'heure : c'est une approximation assumée.

## Les trois hypothèses
Aucun paramètre n'est réglé. Les valeurs ci-dessous sont les seules testées.

| | S1 : dérive de la séance asiatique | S2 : repli dans la tendance | S3 : cassure du range asiatique |
|---|---|---|---|
| **Mécanisme supposé** | demande physique d'Asie et faible liquidité : prix tiré vers le haut pendant cette séance | les vendeurs pressés poussent le prix trop bas à court terme, le reste du marché le rachète | l'information arrive à l'ouverture de Londres et casse le range de la nuit |
| **Sens** | achat seulement | achat si tendance H4 haussière, vente si baissière (règle `AtoTrend` de v0.1.1) | les deux, sans filtre |
| **Entrée** | ouverture de la barre de 02:00 | RSI(2) H1 de la barre close < 10 à l'achat, > 90 à la vente ; barres ouvrant de 02:00 à 18:00 | barre H1 ouvrant de 10:00 à 15:00 qui clôture hors du plus haut ou du plus bas des barres de 02:00 à 09:00 du même jour (au moins 6 barres) ; entrée à l'ouverture suivante ; un seul signal par jour |
| **Sortie** | stop, objectif, ou à 10:00 | stop, objectif, RSI(2) H1 clos ≥ 50 à l'achat ou ≤ 50 à la vente, ou à 22:00 | stop, objectif, ou à 22:00 |
| **Risque principal** | capte seulement la hausse de l'or | gaps sans stop atteint au prix prévu | fausses cassures |

Aucune position ne traverse donc l'heure sans exécution (23:00–00:59), d'où venait la pire perte observée de V3.70.

**Ordre de mise en œuvre.** S1 d'abord (la plus simple), puis S2, puis S3. Les trois sont testées quel que soit le résultat de S1 : on ne
choisit pas la suivante d'après le résultat de la précédente.

**Nombre d'essais : 3 stratégies × 2 années = 6 essais, pas un de plus.** Si un essai échoue pour une raison technique, il est refait et le
défaut est décrit. Une erreur de code qui change les décisions est corrigée avant les mesures, ou signalée comme écart daté ici.

## Critères, fixés maintenant
Une stratégie présente une **amélioration démontrée sur les périodes de développement** si **tous** ces critères tiennent :

| # | Critère | Seuil | Période |
|---|---|---|---|
| 1 | Tous les contrôles de l'exécution passent (journal contre rapport MT5) ; aucun stop-out | 100 % | chaque année |
| 2 | Trades | ≥ 50 | chaque année |
| 3 | Résultat net | > 0 | chaque année |
| 4 | Profit factor | ≥ 1,10 | chaque année |
| 5 | Drawdown d'équité | < 10 % | chaque année |
| 6 | Net supérieur à la dérive de l'or sur la même exposition | net > dérive | chaque année |
| 7 | Semestres positifs | ≥ 3 sur 4 | 2023-2024 |
| 8 | Pire trade | perte ≤ 1,5 % du solde avant le trade | 2023-2024 |
| 9 | Moyenne des trades en % du solde, statistique t | ≥ 2,4 | 2023 et 2024 réunies |

**Dérive du critère 6.** Pour chaque trade : `lots × 100 × sens × heures tenues × (clôture de l'année − ouverture de l'année) / heures de
l'année`, sans frais, additionné sur l'année. C'est ce qu'aurait rapporté la seule hausse moyenne de l'or pendant le temps et dans le sens
exposés. C'est un repère simple, qui ne tient pas compte des hausses plus fortes à certaines heures : il reste indulgent pour S1.

**Seuil du critère 9.** t ≥ 2,4 correspond à environ 5 % d'erreur bilatérale après correction de Bonferroni pour trois hypothèses.

**Comparaison rapportée** pour chaque essai, à côté de v0.1.1 et des robots commerciaux : net, drawdown, profit factor, exposition, lots-heures,
pire trade, part de la perte due au pire trade, mois et semestres positifs. Les robots commerciaux servent de repère de forme, pas de cible : leur
perte extrême est hors de ces années.

## Décision
- **Si aucune stratégie ne passe :** les trois sont documentées comme abandonnées. La conclusion écrite est : **aucune amélioration démontrée**. Une
  nouvelle idée exige un nouveau protocole, et ni 2025 ni 2026 ne sont consultées.
- **Si plusieurs passent :** on retient le plus grand minimum par année de (rendement % / drawdown d'équité %), règle déjà utilisée par la grille.
- **Si une stratégie est retenue :** elle devient ATO Gold EA v0.2, son code est figé (empreinte notée), ses 13 scénarios de protection sont refaits,
  puis elle est testée **une seule fois** sur 2025, puis **une seule fois** sur 2026-01-01 → 2026-10-31 si 2025 réussit. Réussite : mêmes
  critères 1, 3, 5, 6 et 8 sur la période, sans seuil de trades ni de profit factor.
- **Aucune modification de stratégie après consultation de 2025 ou 2026** sans nouveau protocole de validation indépendant, sur des données que la stratégie
  n'a pas vues. Échec en 2025 : la stratégie est abandonnée et 2026 n'est pas consultée.

## Vocabulaire des résultats
« Techniquement fonctionnel, non rentable sur la période évaluée » pour un robot qui trade et perd. « Aucun trade » n'est jamais un succès.
Une réussite reste une simulation sur le serveur de démo, avec un spread optimiste, dans deux années de forte hausse : **ni une preuve de rentabilité
future, ni une autorisation de trader sur un compte**.

## Écarts
Aucun écart de protocole. Note d'exécution, sans effet sur les résultats : une première boucle de lancement a échoué avant le testeur (arguments invalides), elle n'a produit aucun essai.

## Résultat
Aucune stratégie ne remplit les 9 critères : voir `RESEARCH_V02.md`, section 6. 2025 et 2026 n'ont pas été consultées.
