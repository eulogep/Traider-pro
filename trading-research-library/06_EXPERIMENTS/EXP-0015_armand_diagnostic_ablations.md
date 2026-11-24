# EXP-0015 — Armand V5.2 : diagnostic des pertes et ablations pré-enregistrées (moteur 5.2.1)

**Statut : terminée le 2026-11-25. Verdict : la stratégie reste rejetée et est archivée** (résultats : `docs/armand/DIAGNOSTIC_ARMAND_V521.md`). Pré-enregistrée le 2026-11-25, avant tout calcul. Ce protocole est commité avant que son script ne soit exécuté ; l'horodatage du commit en fait foi. Diagnostic d'une stratégie **déjà rejetée** (EXP-0014) : le but est de comprendre pourquoi elle perd, pas de la rendre rentable. **Aucune règle ni aucun seuil ne sera choisi d'après ces résultats.**

## 1. Questions
1. La stratégie a-t-elle un avantage **avant** coûts de transaction, ou les coûts détruisent-ils un avantage initial ?
2. Quels composants contribuent positivement ou négativement ?
3. Les bonnes performances de court terme se distinguent-elles du hasard ?
4. Les huit instruments diffèrent-ils significativement ?

## 2. Données et moteur
Les mêmes que dans EXP-0014 : 8 perpétuels USD-M Binance Vision, barres de 5 minutes et funding réel, du 2025-11-01 au 2026-10-31 (échauffement en 2025-10), moteur `armand-v5.2.1`. Aucune nouvelle donnée.

## 3. Unité de mesure
- **Décomposition des pertes (question 1), sur les passages composés d'EXP-0014** (version originale et R1 à R4) : comptabilité trade par trade.
  - Résultat sans coûts de transaction = résultat net + commissions + spread + glissement − funding.
  - Le spread et le glissement sont **inclus dans les prix d'exécution** : ils sont ajoutés une seule fois.
  - **Contrôle indépendant de double comptage :** sur les trades sans TP partiel, le résultat recalculé à partir des prix d'entrée, des prix de sortie et des quantités doit égaler le résultat net plus les commissions, moins le funding.
- **Ablations, instruments et horizons (questions 2 à 4) : unité de recherche à taille fixe.**
  - Marge de 4 % de 10 000 $ constants, levier ×30, jamais composée (`sizing_capital = 10 000`). Le compte de calcul est assez grand pour que la marge libre ne limite jamais.
  - **Pourquoi :** la version originale vide le compte en 5 mois et demi ; ensuite la plupart des trades sont refusés sous le minimum du courtier, et toute comparaison deviendrait fausse.
  - Résultats exprimés en % de 10 000 $, non composés, et en ROI moyen sur marge par trade.

## 4. Deux régimes de coûts pour chaque passage
- **Nominal** : comme EXP-0014.
- **Sans coûts** : commissions, spread, glissement et frais de liquidation à zéro ; funding coupé.

## 5. Liste fermée des passages, une seule modification par passage par rapport à B0
| ID | Composant testé | Modification |
|---|---|---|
| B0 | référence | règles d'origine (taille fixe) |
| B1 | biais H4 | seuil H4 inatteignable : direction toujours donnée par le momentum M15 |
| B2 | momentum M15 | H4 neutre : pas de trade, au lieu du signe du momentum M15 |
| B3 | filtre de range M15 | seuil de 0,4 % supprimé |
| B4 | calcul du POI | pas de POI : entrée au marché au prix du run, dès que direction et filtres passent |
| B5 | ordres limites | POI conservé, ordres limites supprimés : entrée seulement dans la bande de marché |
| B6 | fréquence des entrées | cadence de 60 min au lieu de 10 |
| B7 | stop initial | stop à −70 % de ROI au lieu de −35 % |
| B8 | break-even | supprimé |
| B9 | TP partiel | supprimé : toute la position va au TP final |
| B10 | TP final | ramené à +50,1 % de ROI : tout se ferme au niveau du TP partiel |
| B11 | direction (inverse) | sens inversé, aux mêmes moments |
| B12 | direction (placebo) | sens tiré au hasard (pièce déterministe par symbole et par run), aux mêmes moments |
| B13 | ordre dans la bougie | borne optimiste : objectifs avant stop dans les bougies ambiguës (`intrabar_policy = optimistic`) |

**Sélection des instruments :** pas de passage supplémentaire ; analyse par instrument de B0. **Toute sélection d'instruments faite après coup est exploratoire.**

## 6. Mesures
- **Par passage :** trades ; trades par jour ; taux de réussite ; net en % de l'unité ; ROI moyen sur marge par trade ; profit factor ; drawdown maximal en points ; moyenne journalière et intervalle de confiance à 95 % par bootstrap des jours (2 000 tirages, graine 20261125).
- **Effet d'un composant :** différence de rendement journalier moyen avec B0, appariée par date, et son intervalle bootstrap à 95 %.
- **Horizons (B0, et B12 en placebo) :** blocs non chevauchants de 1, 2, 5, 7, 14 et 30 jours, plus fenêtres glissantes.
  - Mesures : % de blocs positifs, meilleur, pire, médiane, drawdown à l'intérieur des blocs, trades par bloc.
  - Les 5 meilleures fenêtres de 7 jours, avec leurs dates, la contribution de chaque instrument et le mouvement de BTC sur la période.
- **Instruments (B0, nominal et sans coûts) :** gains bruts, pertes brutes, coûts, net, drawdown, trades, % de semaines positives, part des pertes totales, t de la moyenne journalière.

## 7. Règles de lecture, fixées avant les calculs
- **Avantage avant coûts** si, en B0 sans coûts, l'intervalle à 95 % du rendement journalier moyen est entièrement au-dessus de zéro. Sinon : **aucun avantage démontré avant coûts.**
- **Un composant est utile** si le retirer abaisse le rendement journalier moyen et que l'intervalle de la différence exclut zéro. **Il est nuisible** si le retirer l'améliore avec un intervalle qui exclut zéro. **Sinon, son effet est indéterminé.** Les deux régimes de coûts sont rapportés.
- **Valeur de la direction :** comparaison de B0 avec B12 (placebo) et B11 (inverse). Si B0 ne fait pas mieux que B12 avec un intervalle qui exclut zéro, **la direction n'apporte rien de démontré.**
- **Court terme :** les % de blocs positifs et les meilleures fenêtres de B0 sont comparés à ceux de B12. Si B12 produit des fenêtres comparables, **les bonnes périodes de B0 sont compatibles avec le hasard.**
- **Treize comparaisons sont faites** : un intervalle isolé qui exclut zéro peut être dû au hasard (environ 0,65 attendu sur 13 au seuil de 5 %). Les résultats sont **exploratoires** et ne valident aucune règle nouvelle.

## 8. Ce qui est exclu
Aucune recherche de réglages, aucune combinaison de composants, aucune nouvelle variante choisie d'après ces résultats. Toute idée qui en sortirait exigerait un nouveau protocole.

## 9. Amendement daté du 2026-11-25, avant tout calcul
Un stop à −70 % de ROI (B7) se trouve à 2,33 % du prix d'entrée. C'est au-delà du prix de liquidation de PUMP (1,83 %), et cela le rejoint pour ZEC, INJ et HYPE (2,33 %). Le moteur 5.2.1 ne vérifiait, à l'intérieur d'une bougie, que le stop. Il retient désormais le niveau adverse le plus proche de l'entrée : la liquidation, si elle est plus proche que le stop. La version originale n'est pas concernée (stop à 1,17 %). B7 reste défini à −70 % : sur ces instruments, la liquidation borne de fait l'élargissement du stop à ×30, et c'est ce que B7 mesurera.

**Second point du même amendement.** Notre hypothèse A8 (refus si le ratio rendement/risque net est sous 1,5) ne bloque **aucun** trade en B0 : le ratio va de 1,53 à 2,53 selon l'instrument et le type d'entrée. Avec un stop deux fois plus large, ce ratio tomberait entre 0,86 et 1,25, et B7 n'ouvrirait plus aucun trade. **En B7, ce seuil est donc mis à 0**, ce qui reproduit son effet nul en B0. Ainsi, seul l'élargissement du stop change.

**Correction technique du 2026-11-25, pendant le premier lancement (B0 à B7 calculés, aucun résultat lu au-delà de leur total).** Pour B8, le break-even avait été désactivé en repoussant son seuil à +99 % de ROI. Le contrôle de cohérence des niveaux, qui exige un break-even avant le TP partiel, a refusé ces niveaux et le script s'est arrêté. B8 est désormais réalisé par un interrupteur explicite (`break_even_enabled = False`) : même définition, sans autre changement. Le passage complet a été relancé de zéro, et ses résultats sont les seuls publiés.

**Seconde correction technique du même lancement (B0 à B9 calculés).** B10 n'a ouvert aucun trade : avec un TP final ramené à +50 % de ROI, le ratio estimé par notre hypothèse A8 tombe sous 1,5 et bloque tout, alors que ce filtre ne bloque rien en B0. Comme pour B7, **le seuil A8 est mis à 0 en B10**. Le passage complet a été relancé de zéro, et ses résultats sont les seuls publiés.

**Troisième correction technique (B0 à B9 calculés).** Après arrondi au pas de cotation, un TP final à +50,1 % tombe parfois au même prix que le TP partiel, et le contrôle de cohérence refuse alors ces niveaux. B10 est donc réalisé directement, selon sa définition (« tout se ferme au niveau du TP partiel ») : au premier contact du TP partiel, toute la position est fermée (`close_all_at_tp1 = True`). Les niveaux restent ceux de B0, et A8 reste à 0 comme annoncé, sans effet puisqu'il ne bloque rien en B0. Le passage complet a été relancé de zéro, et ses résultats sont les seuls publiés.

