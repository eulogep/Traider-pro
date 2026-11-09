# Protocole d'un test indépendant de S1, fixé le 2026-11-08 avant de lancer S1 sur ces années

**Question.** S1 (séance asiatique, `mt5/V02_PROTOCOL.md`) a été rejetée sur 2023-2024, sans perdre d'argent, dans un marché très haussier. Ces années ne permettent pas de séparer
un avantage de la hausse de l'or. Le test ci-dessous pose la question sur trois années jamais utilisées par nos stratégies.

**Ce choix est postérieur aux résultats.** S1 est retenue parce qu'elle était la plus proche. Cela ne vaut que parce que les données sont nouvelles, et ce biais de sélection explique que les seuils
restent aussi stricts que dans le premier protocole. Ce protocole ne change pas la conclusion déjà écrite pour 2023-2024.

**Déjà connu avant ce test.** Le contexte général de l'or sur ces années (forte hausse en 2020, baisse légère en 2021, année plate en 2022), de connaissance courante. Les exports de 2020 à 2022 n'ont servi qu'à vérifier
la couverture en bougies (plus de 349 000 par année). Aucun rendement par heure ni aucun résultat de S1 n'a été regardé. Des sondes de janvier à mars 2022 sur les robots commerciaux n'ont servi qu'à lire leurs
paramètres ; leurs résultats n'ont pas été consultés.

## Déroulement
- **Code figé** : `ATO_Gold_EA_v02`, empreinte `824dcfb37244032b`, `InpStrategy=1`, aucun paramètre changé. Le lanceur refuse une autre empreinte.
- **Conditions identiques** : XAUUSD, M15, modèle 0, 10 000 USD, 1:100, sans commission, chaque année repartant de 10 000 USD.
- **Essais** : 2020, 2021, 2022, **une seule fois chacun, 3 essais**. Le lanceur refuse de rejouer une année. S2 et S3 ne sont pas retestées.

## Critères, identiques au premier protocole sauf le nombre de périodes
1. Contrôles d'exécution, aucun stop-out ; 2. au moins 50 trades ; 3. net > 0 ; 4. profit factor ≥ 1,10 ; 5. drawdown d'équité < 10 % ; 6. net > dérive de l'or sur la même exposition : **chaque année**.
7. Au moins **5 semestres positifs sur 6** (même proportion minimale de 75 %) ; 8. pire trade ≤ 1,5 % du solde ; 9. t de la moyenne des trades ≥ 2,4, sur les trois années réunies.

La dérive se calcule comme dans le premier protocole, à partir de la première ouverture et de la dernière clôture de l'export de l'année. Dans une année baissière, elle est négative : le critère 3 reste donc exigé en plus.

## Décision
- **Tous les critères tenus :** S1 présente une amélioration démontrée sur des périodes indépendantes du choix de ses règles. Elle devient alors ATO Gold EA v0.2 retenue. Ses scénarios de protection sont rejoués, puis
  2025 et 2026 sont ouvertes une fois chacune, selon `mt5/V02_PROTOCOL.md`.
- **Un seul critère manqué :** S1 est définitivement abandonnée, **sans autre essai, sans baisse de seuil et sans consulter 2025 ni 2026**. Le résultat écrit reste : aucune amélioration démontrée.

Aucune promesse de rentabilité, et aucune autorisation de trader sur un compte, dans aucun des deux cas.

## Écarts
Aucun.

## Résultat : S1 définitivement abandonnée
| Année | Or, ouverture → clôture | Net | Trades | PF | DD équité | Exposition | Dérive | Pire trade | Mois positifs |
|---|---|---|---|---|---|---|---|---|---|
| 2020 | 1 520,29 → 1 893,70 | +123,90 | 235 | 1,047 | 3,50 % | 19,26 % | +289,61 | −50,00 | 5/12 |
| 2021 | 1 893,47 → 1 815,13 | +177,88 | 251 | 1,059 | 3,21 % | 21,40 % | −84,15 | −49,84 | 8/12 |
| 2022 | 1 828,45 → 1 823,73 | **−593,36** | 247 | **0,788** | 9,19 % | 21,07 % | −4,29 | −48,62 | 2/12 |

Critères manqués : 3 (net en 2022), 4 (PF les trois années), 6 (dérive en 2020 et 2022), 7 (2 semestres positifs sur 6), 9 (t = −0,36 sur 733 trades). Critères tenus : 1, 2, 5, 8.
L'année 2021 mérite une lecture honnête : +177,88 $ quand l'or recule, mais PF 1,059. Le sens ne se confirme pas en 2022, et la moyenne sur les trois années est négative. **Aucune amélioration démontrée.** 2025 et 2026 n'ont pas été consultées pour S1.
