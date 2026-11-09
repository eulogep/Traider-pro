# Recherche d'un avantage de trading pour ATO Gold EA v0.2

État au 2026-11-08 : **trois hypothèses testées, toutes abandonnées, aucune amélioration démontrée** (sections 6 et 8).
Aucun chiffre de ce document n'est une performance réalisable : ce sont des simulations du Strategy Tester, sur le serveur
MetaQuotes-Demo, sans commission, avec un spread de barre qui est le minimum de la minute.

Sources : `mt5/analyse_commercial.py` (écrit `results/gold/commercial_analysis.json`), lancé sur les rapports de la grille.
Années de développement : 2023 et 2024. 2025 et 2026 restent réservées. Seule exception : le rapport de référence de V3.70
sur 2026, dont l'effondrement était connu avant le plan ; il décrit une perte extrême et ne fixe aucun paramètre.

## 1. Ce qu'on voit dans les historiques des trois robots commerciaux

Tout ce qui suit est **observé dans les transactions**. Rien ne dit comment ces robots décident : leur code n'est ni lu ni
décompilé. Un « panier » est tout ce qui est ouvert d'un côté entre deux retours à plat.

| | V3.70 3/0 2023 | V3.70 3/0 2024 | X41 3/0 2023 | X41 3/0 2024 | Gold EA 0,1/1,0/30 2024 | Gold EA 0,1/1,5/30 2024 | V3.70 réf. 2026 |
|---|---|---|---|---|---|---|---|
| Paniers | 206 | 263 | 177 | 249 | 929 | 942 | 183 |
| Net simulé ($) | +7 544,50 | +16 376,25 | +10 384,38 | +18 762,20 | −4 041,94 | −9 048,63 | −5 238,26 |
| Paniers gagnants | 100 % | 100 % | 100 % | 100 % | 99,5 % | 98,7 % | 99,5 % |
| Mois positifs | 12/12 | 12/12 | 12/12 | 12/12 | 9/12 | 8/12 | 6/7 |
| Achats : net (paniers) | 5 978 (173) | 11 786 (221) | 8 710 (144) | 13 760 (207) | 691 (410) | −3 109 (416) | −21 980 (142) |
| Ventes : net (paniers) | 1 566 (33) | 4 590 (42) | 1 675 (33) | 5 002 (42) | −4 733 (519) | −5 940 (526) | +16 741 (41) |
| Durée médiane (h) | 0,18 | 0,27 | 0,37 | 0,30 | 0,11 | 0,11 | 0,02 |
| Gain médian depuis le prix moyen ($/once) | 0,78 | 0,98 | 0,88 | 1,08 | 0,43 | 0,42 | 1,75 |
| Ajouts contre le prix | 86 % | 93 % | 80 % | 82 % | 38 % | 42 % | 94 % |
| Pas médian entre ajouts ($) | 1,65 | 1,91 | 1,59 | 1,87 | 0 | 0 | 2,73 |
| Taille des ajouts | constante | constante | constante | constante | constante | jusqu'à ×5 | constante |
| Profondeur 7+ : net (paniers) | +457 (4) | +2 935 (8) | +2 819 (9) | +3 992 (9) | −10 248 (68) | −14 652 (64) | −42 886 (8) |
| Profondeur 1 : net (paniers) | 2 855 (131) | 4 949 (156) | 2 592 (101) | 5 086 (145) | 3 587 (705) | 3 645 (717) | 16 244 (135) |

**Entrées.** Fenêtres horaires étroites (heure du serveur). V3.70 2024 : 66 % des premières entrées à 19 h et 22 h. X41 2024 :
65 % à 3 h et 22 h. Gold EA : uniquement de 2 h à 5 h. V3.70 et X41 partagent 346 entrées à la minute près en 2024 (sur 487 et
469) ; V3.70 et Gold EA seulement 3. Les deux premiers se ressemblent donc fortement, sans qu'on puisse dire pourquoi.

**Gestion.** Sur V3.70 et X41, aucun commentaire de stop ni d'objectif sur les sorties ; 92 à 96 % des paniers se ferment en un
seul instant. Les ajouts se font surtout contre le prix, à pas de l'ordre de 2 $. Taille des premières entrées d'environ 0,166
lot pour 10 000 $ de solde : elle suit le solde. Gold EA montre des objectifs dans ses commentaires et 77 % de sorties en un instant.

**Sorties.** Petit gain depuis le prix moyen (de 0,42 à 1,75 $/once selon le robot), durée médiane de quelques minutes à 22 minutes.

## 2. Ce qui explique les gains et les pertes extrêmes

**Gains.** Beaucoup de très petits gains : presque tous les paniers ferment positifs parce qu'on ajoute contre le prix, ce qui
rapproche le prix moyen, et qu'on sort sur un petit rebond. En 2023 et 2024, l'or monte fortement : la moyenne à la baisse à
l'achat a très souvent été sauvée. Chez V3.70 et X41 en 2023-2024, les achats représentent 81 à 84 % des paniers et 72 à 84 % du net.
Ce n'est donc pas une preuve d'avantage : la même forme de gains est attendue d'une martingale sans stop dans un marché haussier.

**Pertes extrêmes.** Sur V3.70 et X41 aux réglages testés (`InpDDValue=0`), aucune limite visible à la perte d'un panier : le
stop-out de 2026 en est l'exemple. Gold EA a un paramètre `MaxFloatingLossPercent`, mais ses pertes restent très supérieures à ses gains
typiques. L'effet d'un `InpDDValue` non nul n'est pas mesuré à ce jour (`mt5/EXPLORATORY_DDVALUE.md`).

- V3.70, 2026 : achat ouvert le 2026-07-29 à 22 h 18, 11 entrées, 10,31 lots, 34,99 $ de recul, fermé le 07-30 à 01 h 00 à travers
  l'heure sans exécution, **stop-out, −51 619,06 $, soit 1,113 fois la somme de tous les gains de la période**. Les paniers ouverts
  à 22 h et fermés après le trou d'une heure : 18 en 2024 pour +657,80 $, 4 en 2026 pour −48 894,96 $.
- Gold EA, août 2024 : vente du 08-08 à 05 h 05, 43 entrées, 4,3 lots, 56,13 $ de recul, −4 744,50 $ ; vente du 08-23, 55 entrées,
  −4 201,30 $. Une seule année, mêmes réglages, et 99,5 % de paniers gagnants ne suffisent pas à finir positif.
- Le gain d'une profondeur 7+ en 2023-2024 chez V3.70 et X41 n'est pas rassurant : c'est le comportement attendu d'une
  série sans accident, et il s'est inversé en 2026 (−42 886 $ sur 8 paniers).

**Conséquence pour la sélection de la grille.** Le réglage provisoirement retenu pour V3.70 et X41 (`InpAutoLotsValue=4`) est le plus
gros qui respecte encore la limite de 30 % de drawdown en capital : le critère est appliqué tel qu'il est écrit, mais ce classement
favorise la taille. À signaler à chaque lecture, sans changer le critère.

## 3. Notre stratégie comparée

| | ATO Gold EA v0.1.x (Donchian 20 H1, EMA50 H4, ATR14) | V3.70 et X41 observés |
|---|---|---|
| Logique | suit une cassure dans le sens de la tendance | ajoute contre le prix, sort sur un rebond |
| Taux de gain | 34 % (2023), 40,64 % (2024) | 100 % des paniers en 2023-2024 |
| Gain moyen / perte moyenne | 54,82 / −40,95 $ (2024) | très petits gains, perte rare et énorme |
| Durée | médiane 6 h | médiane sous 25 minutes |
| Ajouts | aucun | 80 à 93 % contre le prix |
| Perte d'une position | bornée à environ 0,5 % du solde, hors gap | sans limite visible aux réglages testés |
| Trades | 187 (2024), 100 (2023, bloqué après le 18 juillet) | 206 à 263 paniers par an |
| Net simulé | −379,82 $ (2024), −805,16 $ (2023) | +7 544 à +18 762 $ |
| Pire drawdown | 7,52 % (2024), 9,87 % (2023) | selon la taille ; 5,79 à 38,97 % sur V3.70 2024 |

Notre stratégie a le défaut inverse : perte bornée, mais **pas d'avantage mesuré** (profit factor 0,916 et 0,706). Copier leur forme
n'est pas une réponse : ce serait importer une perte sans limite pour obtenir une belle courbe.

## 4. La première entrée, sans les ajouts

Mesuré par `mt5/entry_context.py` sur les bougies M1 de 2023 et 2024 : l'état du marché avant chaque première entrée, puis le
résultat de cette entrée seule, sans ajout, spread de la barre compté une fois (optimiste, section « Données » de `mt5/README.md`).

| Premières entrées | Mouvement des 60 min précédentes dans le sens de l'entrée | RSI M15 à l'achat | Après 5 min ($/once) | Après 60 min | Après 240 min |
|---|---|---|---|---|---|
| V3.70 2023 | +3,37 $ (83,5 % dans le sens) | 70,5 | +0,19 (t 2,37) | +0,24 (t 0,92) | −0,24 (t −0,50) |
| V3.70 2024 | +4,54 $ (89,0 %) | 68,2 | −0,23 (t −2,64) | −0,31 (t −1,02) | +1,18 (t 2,55) |
| X41 2023 | +3,03 $ (89,8 %) | 68,4 | +0,01 (t 0,07) | −0,25 (t −0,91) | −0,82 (t −1,59) |
| X41 2024 | +4,53 $ (89,6 %) | 66,3 | −0,24 (t −2,65) | −0,02 (t −0,06) | +1,08 (t 2,17) |
| Gold EA 0,1/1,5/30 2024 | −2,06 $ (15,4 %) | 46,2 | −0,23 (t −5,88) | −0,04 (t −0,34) | −0,12 (t −0,51) |
| ATO v0.1.0 2023 | +7,95 $ (100 %) | 71,2 | −0,16 (t −0,70) | +0,53 (t 0,98) | +0,38 (t 0,42) |
| ATO v0.1.0 2024 | +8,49 $ (100 %) | 69,9 | −0,57 (t −3,12) | −0,69 (t −1,44) | −0,28 (t −0,31) |

**Correction d'une lecture faite plus tôt.** Avant cette mesure, j'attendais de V3.70 et X41 des entrées contre le mouvement. C'est
faux : leurs premières entrées **suivent une poussée récente** (achat haut dans le canal H1, RSI M15 proche de 70), comme la nôtre. Seuls
les **ajouts** vont contre le prix. Gold EA fait le contraire : il entre contre le mouvement récent (15,4 % dans le sens).

**Ce que cela établit.** Dans ces deux années, aucun des trois robots ne montre d'avantage stable **sur la première entrée seule** : les
signes changent d'une année à l'autre et les seuls t supérieurs à 2 en valeur positive (+1,18 et +1,08 à 240 min, 2024) ont le signe
inverse ou nul en 2023, année où l'or a aussi monté. Une entrée au hasard aux mêmes heures perd environ le spread (−0,08 à −0,18 $ à 5 min).
**Leurs gains viennent donc de la gestion par ajouts dans un marché qui revient, pas d'un signal d'entrée mesurable ici.** Cette mesure
ne dit rien de leurs années futures et ne décrit pas leur algorithme.

Autre mesure utile : l'or passe de 1 823,88 à 2 062,79 $ en 2023 (+13,1 %) et de 2 062,62 à 2 606,39 $ en 2024 (+26,4 %). Toute
stratégie longue profite de cette dérive : il faut la soustraire avant de parler d'avantage (protocole, `mt5/V02_PROTOCOL.md`).

## 5. Hypothèses et résultats

Trois hypothèses, règles exactes et critères : `mt5/V02_PROTOCOL.md`, commité avant toute mesure (commit `3fe552d`, code `5934c53`). Empreinte du code testé :
`824dcfb37244032b`. Six essais, aucun réglage, aucun essai refait après lecture d'un résultat. XAUUSD M15, modèle 0, 10 000 USD, 1:100, sans commission.

| Stratégie, année | Net | Trades | Gagnants | PF | DD équité | Exposition | Dérive de l'or sur cette exposition | Net − dérive | Pire trade | Mois positifs |
|---|---|---|---|---|---|---|---|---|---|---|
| v0.1.1 2023 | −805,16 | 100 | 34,00 % | 0,706 | 9,87 % | 13,6 % | +21,03 | −826,19 | −50,49 | 1/7 |
| v0.1.1 2024 | −379,82 | 187 | 40,64 % | 0,916 | 7,52 % | 23,3 % | +119,15 | −498,97 | −50,40 | 5/12 |
| S1 séance asiatique 2023 | +163,53 | 245 | 50,20 % | 1,059 | 6,29 % | 21,22 % | +262,24 | −98,71 | −50,58 | 9/12 |
| S1 séance asiatique 2024 | +655,68 | 249 | 53,82 % | 1,241 | 2,73 % | 20,51 % | +423,50 | +232,18 | −52,83 | 7/12 |
| S2 repli dans la tendance 2023 | +600,53 | 269 | 63,20 % | 1,205 | 4,13 % | 7,93 % | +3,04 | +597,49 | −52,80 | 7/12 |
| S2 repli dans la tendance 2024 | −913,43 | 258 | 59,69 % | 0,710 | 9,63 % | 7,66 % | +12,96 | −926,39 | −49,08 | 4/12 |
| S3 cassure du range 2023 | −59,14 | 183 | 43,17 % | 0,987 | 9,57 % | 9,26 % | +5,78 | −64,92 | −50,16 | 5/12 |
| S3 cassure du range 2024 | +187,73 | 187 | 46,52 % | 1,044 | 6,41 % | 10,72 % | +53,94 | +133,79 | −51,10 | 6/12 |

Repères de forme, non comparables en risque : V3.70 au réglage sélectionné (4/0) +9 605,19 $ et +21 963,02 $, DD 12,52 et 24,2 % ; X41 (4/0) +13 417,94 $ et
+25 471,83 $, DD 10,72 et 24,1 %, sans borne visible à la perte d'un panier (−51 619,06 $ sur V3.70 en 2026, au réglage 3/0).

| Critère du protocole | S1 | S2 | S3 |
|---|---|---|---|
| 1. Contrôles, aucun stop-out | oui | **non** (1 contrôle, voir plus bas) | oui |
| 2. ≥ 50 trades chaque année | oui | oui | oui |
| 3. Net > 0 chaque année | oui | **non** | **non** |
| 4. PF ≥ 1,10 chaque année | **non** (1,059) | **non** | **non** |
| 5. DD < 10 % chaque année | oui | oui | oui |
| 6. Net > dérive chaque année | **non** (2023) | **non** (2024) | **non** (2023) |
| 7. ≥ 3 semestres positifs sur 4 | oui (−297,66 ; +461,19 ; +144,09 ; +511,59) | **non** (+84,12 ; +516,41 ; −793,51 ; −119,92) | oui (−480,29 ; +421,15 ; +142,75 ; +44,98) |
| 8. Pire trade ≤ 1,5 % du solde | oui (0,501 %) | oui (0,502 %) | oui (0,507 %) |
| 9. t de la moyenne des trades ≥ 2,4 | **non** (1,25 ; 494 trades) | **non** (−0,53 ; 527) | **non** (0,18 ; 370) |

## 6. Conclusion : aucune amélioration démontrée

**Les trois stratégies sont abandonnées selon le protocole. 2025 et 2026 n'ont pas été consultées pour elles.**

- **S1, la plus proche.** Positive les deux années, drawdown plus faible et profit factor plus élevé que v0.1.1. Mais elle n'achète que dans un marché qui monte : sur les deux
  années, elle gagne +819,21 $ pour +685,74 $ de dérive sur la même exposition, soit +133,47 $ d'écart, et cet écart change de signe (−98,71 puis +232,18). Sa moyenne par
  trade n'est pas distinguable de zéro (t = 1,25). **Lecture : surtout l'exposition à la hausse de l'or, pas un avantage établi.** Rien n'a été mesuré dans un marché baissier.
- **S2.** +600,53 $ puis −913,43 $ à règles identiques : instable. Le contrôle en échec de 2023 n'explique pas ce rejet. Le 2023-02-28 à 17:00:00, le stop de la première vente et une
  nouvelle entrée tombent sur la même cotation ; le journal écrit l'entrée avant la clôture, et le rapport MT5 montre 1 position au maximum. Le contrôle n'est pas modifié
  après coup.
- **S3.** Proche de zéro (−59,14 ; +187,73 ; t = 0,18), sans gain distinct des frais.
- **v0.1.1** reste moins bonne que S1 sur le net, le drawdown et le profit factor, sur les deux années, mais S1 n'a pas d'avantage démontré. Le mieux qu'on puisse dire : **perdre moins ou gagner
  un peu en étant long dans une hausse n'est pas une preuve**.
- **Pertes extrêmes.** Sur les trois, le pire trade reste près de 0,5 % du solde, sans moyenne à la baisse ni traversée de l'heure sans exécution. Cette borne vient du stop et d'exécutions
  sans gap important sur ces deux années. C'est la seule amélioration nette par rapport aux robots commerciaux, et elle porte sur le risque, pas sur le gain.

**État du robot.** ATO Gold EA v0.2.0 trade réellement dans le Strategy Tester (1 391 entrées clôturées sur six essais, sans erreur d'exécution). **Techniquement fonctionnel, sans amélioration
démontrée.** Ses scénarios de protection n'ont pas été rejoués : le protocole ne les demande que pour une stratégie retenue.

**Limites.** Deux années de forte hausse, un seul serveur, spread optimiste, sans commission ni glissement. Bandes horaires fixes malgré le changement d'heure. Avec aussi peu d'essais, le protocole peut
aussi rejeter une règle qui aurait un petit avantage réel.

**Suite.** Toute nouvelle idée exige un nouveau protocole. Réutiliser 2023 et 2024 pour la choisir d'après ce tableau serait du réglage déguisé : ces années servent désormais à écarter des idées, pas à en prouver une.

## 7. Campagne des robots commerciaux, pour mémoire
Les réglages sélectionnés de V3.70 et X V4.1 réussissent 2025 puis échouent sur 2026 : un seul panier, le 2026-07-29, les met en stop-out (DD 95,75 et 95,08 %). C'est le risque décrit à la section 2,
mesuré sur une période réservée. **Aucun réglage testé ne convient** (`OPTIMIZATION_PLAN.md`). Trois années et demie de résultats très positifs n'ont donc rien dit de ce panier.

## 8. Test indépendant de S1 (2020-2022)
Protocole écrit avant la mesure : `mt5/V02_INDEPENDENT_PROTOCOL.md`. **S1 échoue sur 5 critères sur 9 (t = −0,36 sur 733 trades, −593,36 $ en 2022) et est définitivement abandonnée.** Sur les cinq années, en repartant de 10 000 $ chaque année,
S1 fait +527,63 $ pour +886,91 $ de dérive de l'or sur la même exposition, soit −359,28 $ d'écart. Sa position de « plus proche » sur 2023-2024 tenait donc à la hausse, comme lu en section 6. Le résultat final de cette recherche reste : **aucune amélioration démontrée**.

## 9. Sonde `InpDDValue`, exploratoire
Détail : `mt5/EXPLORATORY_DDVALUE.md`. Quand ce paramètre réduit le risque de V3.70 et X41 sur 2023-2024, le gain disparaît presque entièrement : avec le mode 4, qui plafonne les lots, le net tombe entre −1 312,87 $ et +183,10 $. Rien n'est sélectionné ni validé. Cela va dans le sens de la section 4, sans prouver le mécanisme.
