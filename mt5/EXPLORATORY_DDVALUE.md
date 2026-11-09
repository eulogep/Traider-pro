# Test exploratoire de `InpDDValue` non nul

**Autorisé par le propriétaire le 2026-11-08**, sur les périodes de développement uniquement et après les essais prioritaires.
Écrit avant tout run. **Exécuté le 2026-11-08 : résultats en fin de document.**

**Séparé de la campagne préenregistrée.** `OPTIMIZATION_PLAN.md` ne change pas. Aucun essai d'ici n'entre dans
`grid_selection.jsonl`, dans la sélection ni dans la validation : les résultats vont dans
`results/external/explore_ddvalue.jsonl`.

## Ce que l'on cherche
Dans la grille, `InpDDMode` de 0 à 6 a donné des transactions identiques sur les essais vérifiés. **Hypothèse non
confirmée** : `InpDDValue=0.0`, la valeur enregistrée, désactiverait ce réglage. Le sens exact de ces deux paramètres n'est
documenté nulle part. On cherche seulement à savoir :
1. si une valeur non nulle change le comportement du robot ;
2. si oui, si elle réduit le drawdown en équité, et à quel coût.

## Déroulement, fixé d'avance
Conditions de la grille : XAUUSD, M15, chaque tick, 10 000 USD, 1:100, `InpAutoLotsValue=3` (réglage de référence).

| Étape | Essais | Nombre |
|---|---|---|
| 1. Sonde | V3.70 et X V4.1, 2024, `InpDDValue=20`, `InpDDMode` de 1 à 6 | 12 |
| 2. Seulement si la sonde montre un effet | mêmes robots et modes, `InpDDValue` ∈ {10, 20, 30}, 2023 et 2024, moins ce qui est déjà fait | 60 |

Les valeurs 10, 20 et 30 encadrent le plafond de 30 % de drawdown du plan. Leur unité est inconnue : un effet ne dit pas ce
qu'elle est. Si la sonde ne montre aucun effet, on s'arrête là et on le dit.

## Lecture des résultats
- Résultat **exploratoire** : aucun réglage issu de ce test n'est présenté comme sélectionné ou validé.
- Une configuration intéressante reste une hypothèse. Elle demande un plan daté et des périodes indépendantes.
- 2025 et 2026 ne sont pas utilisées ici.

## Résultats, 2026-11-08 : exploratoires, rien de sélectionné ni de validé
72 essais, tous avec rapport (`results/external/explore_ddvalue.jsonl`, code `mt5/explore_ddvalue.py`). Référence : `InpAutoLotsValue=3`, `InpDDValue=0`.

| | V3.70 2023 | V3.70 2024 | X41 2023 | X41 2024 |
|---|---|---|---|---|
| Référence : net, DD | +7 544,50, 10,42 % | +16 376,25, 20,54 % | +10 384,38, 9,19 % | +18 762,20, 20,17 % |
| Mode 1, valeur 10 | +5 598,51, 11,02 % | +1 294,85, 27,27 % | +8 076,21, 10,90 % | +696,95, 34,46 % |
| Mode 2, valeur 10 | +2 028,37, 10,18 % | +374,42, 10,29 % | −420,39, 10,09 % | +459,07, 10,26 % |
| Mode 4, valeur 10 | +127,60, 3,23 % | −1 312,87, 13,50 % | −131,79, 4,75 % | −1 163,85, 12,11 % |
| Mode 4, valeur 20 | +183,10, 4,04 % | −925,28, 11,05 % | −117,08, 5,88 % | −672,53, 10,48 % |
| Mode 4, valeur 30 | +42,26, 4,92 % | −748,27, 10,60 % | −363,64, 8,37 % | −604,75, 10,40 % |
| Mode 5, toutes valeurs | −37,06, 2 trades | −41,14, 2 trades | de −10,88 à +10,88, 1 à 5 trades | −41,14, 2 trades |

Les modes 3 et 6 ne changent rien aux trois valeurs ; les modes 1 et 2 seulement à la valeur 10. Le sens exact de ces paramètres reste inconnu.

**Lecture.** Dans ces essais, quand le paramètre réduit le risque, il supprime presque tout le gain. Le mode 4 plafonne les lots à 0,34-0,51 et le résultat tombe près de zéro ou devient négatif : cela va dans le même sens que `RESEARCH_V02.md`, section 4, où la première
entrée seule ne montre pas de gain stable. **Aucun réglage testé ne garde le gain et réduit nettement le drawdown.** On ignore si l'un d'eux aurait évité le panier du 2026-07-29 : 2026 n'est pas utilisée ici.
