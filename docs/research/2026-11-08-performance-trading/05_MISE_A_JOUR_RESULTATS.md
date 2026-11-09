# 05 — Mise à jour des résultats et décision

**Lecture complémentaire du 8 novembre 2026.** Ce document corrige la chronologie du [premier état local](01_ETAT_DU_PROJET.md), qui s'arrêtait à une lecture statique et écrivait qu'aucun backtest du nouvel EA n'avait été exécuté **dans cette mission**. Des essais de l'EA figurent désormais dans le projet. Ils ne sont **pas une exécution ni une vérification indépendante de cette synthèse**. Ne pas modifier rétroactivement un protocole ou un run scellé.

## Ce que rapportent les artefacts locaux

| Objet distinct | État rapporté | Pièces à consulter avant décision |
|---|---|---|
| Ancien baseline EMA / 3 bougies | Résultats perdants, verdict `NO_EDGE` selon le rapport de référence ; ne pas le confondre avec le nouvel EA. | [`quant/docs/MT5_TEST_BASELINE_2026.md`](../../../quant/docs/MT5_TEST_BASELINE_2026.md) ; [01](01_ETAT_DU_PROJET.md) |
| EA maison ATO Gold v0.1.0/v0.1.1, Donchian H1 + EMA H4 | 2023 : −805,16 USD, 100 trades ; 2024 : −379,82 USD, 187 trades ; tests sur MetaQuotes-Demo seulement. | [`mt5/ITERATIONS.md`](../../../mt5/ITERATIONS.md), [`mt5/RESEARCH_V02.md`](../../../mt5/RESEARCH_V02.md) ; rapports et journaux sous `../../../mt5/results/gold/` |
| ATO Gold v0.2, hypothèses S1/S2/S3 | Les trois échouent aux critères préannoncés sur 2023–2024 ; S1, qui paraissait la plus proche, échoue aussi en 2020–2022 (dont −593,36 USD en 2022). **Aucune amélioration démontrée.** | [`mt5/V02_PROTOCOL.md`](../../../mt5/V02_PROTOCOL.md), [`mt5/V02_INDEPENDENT_PROTOCOL.md`](../../../mt5/V02_INDEPENDENT_PROTOCOL.md), [`mt5/RESEARCH_V02.md`](../../../mt5/RESEARCH_V02.md) |
| Robots tiers V3.70 et X V4.1, configurations retenues | Résultats favorables sur 2025, puis échec avec stop-out et drawdown d'équité supérieur à 95 % sur le final 2026 selon les rapports ; Gold EA tiers n'a aucun réglage éligible. Aucun algorithme interne tiers n'est inféré. | [`mt5/OPTIMIZATION_PLAN.md`](../../../mt5/OPTIMIZATION_PLAN.md), `../../../mt5/results/external/validation.jsonl` |

Les chiffres sont des **résultats simulés rapportés**, sous hypothèses de serveur, contrat, historique et coûts propres aux essais ; ils ne sont ni des performances d'un compte réel ni un conseil d'investissement. `mt5/RESEARCH_V02.md` signale notamment l'absence de commission et un spread favorable dans les essais S1–S3. Un rapport positif dans ces conditions ne constituerait pas à lui seul une preuve de profit futur.

## Correction de contexte essentielle

- Le [premier état local](01_ETAT_DU_PROJET.md) écrit que le nouvel EA n'a pas été backtesté **par cette recherche**. C'est toujours vrai pour l'auteur de ce constat, mais faux si on le lit comme « aucun test MT5 n'existe dans le dépôt ». Les rapports `mt5/ITERATIONS.md` et `mt5/RESEARCH_V02.md` ont été consultés pour cette mise à jour.
- Dans le [protocole proposé](03_PROTOCOLE_VALIDATION.md), l'expérience E0 (« nouvel EA brut ») est désormais **partiellement instruite par les essais v0.1.x**, mais sous les limites de ces essais. Ne pas relancer le même réglage sur 2023–2024 et le présenter comme une confirmation neuve. Pour v0.2, les hypothèses S1–S3 ont déjà été réfutées par leurs propres critères ; le ticket P1-03 du [backlog](04_BACKLOG_ET_PASSATION.md) doit être requalifié avant attribution.
- Les périodes 2020–2024 sont déjà vues pour les stratégies indiquées ; 2025–2026 ne sont pas un « final universel vierge » : d'autres objets du projet y ont été testés et l'effondrement V3.70 en 2026 était connu avant son plan. L'inventaire de toutes les consultations et variantes est un prérequis pour une **nouvelle** hypothèse.
- Le jeu de paramètres de 2023–2024, les hypothèses S1–S3 et l'essai indépendant S1 ne sont pas interchangeables avec les conclusions scientifiques générales du dossier. Un papier sur les futures diversifiés ou le machine learning des actions n'inverse pas un résultat négatif local.

## Décision proposée, sous contrôle de MJ

1. **Ne pas activer de trading démo/réel.** Conserver les verrous actuels (`../../../AGENTS.md`). Le mandat de recherche n'est pas un mandat pour modifier l'architecture d'exécution.
2. **Ne pas « sauver » S1–S3 en retouchant leurs seuils ou périodes.** Publier leurs échecs tels quels ; toute nouvelle idée porte un nouvel identifiant, un nouveau budget d'essais et un protocole enregistré avant résultat.
3. **Commencer par la fidélité économique** : produit exact, lots, Bid/Ask, spread variable, commission, swap, marge, gaps et fills/rejets. Les sources techniques et tests proposés sont dans [réglementation/exécution](regulatory_execution/REPORT.md) ; le [protocole](03_PROTOCOLE_VALIDATION.md) décrit les conditions de rejet.
4. **Puis seulement** évaluer une hypothèse simple, avec exposition et risque comparables, coûts prudents, fenêtre future encore intacte pour cette décision et règle d'abandon écrite avant consultation. Une meilleure accuracy ou un win rate élevé n'est pas une preuve suffisante.

**Test difficile pour la décision :** si une nouvelle piste échoue après coûts réalistes et validation indépendante, accepteras-tu de la rejeter plutôt que de relâcher les critères ?

## Traçabilité de cette mise à jour

Lecture documentaire, sans nouvel appel au Strategy Tester ni aux API de courtage. Les rapports locaux cités ci-dessus sont la source des chiffres ; leurs propres pièces et protocoles définissent la portée de leurs résultats. Les fichiers audités peuvent évoluer en parallèle : contrôler l'état et les empreintes à la reprise. Ce document n'atteste pas que les résultats historiques ont été recalculés à partir de chaque transaction.
