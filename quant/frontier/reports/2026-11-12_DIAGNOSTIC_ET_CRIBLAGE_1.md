# Opération Frontier — diagnostic de l'existant et criblage n° 1 de l'or (2026-11-12)

**Tout ce qui suit est une simulation sur la période DEV (2020-2024), déjà consultée par le projet.** Aucun chiffre n'est une performance réalisable, et un résultat sur DEV n'est jamais une preuve. Tableau complet : `2026-11-12_XAUUSD_dev_criblage_1.md`. Registre : `../registry/trials.jsonl` (757 entrées, chaîne intacte).

## 1. Diagnostic de l'existant (mission A)
| Élément | État constaté |
|---|---|
| Moteur Python (`quant/`) | bougies, spread constant, une position ; solide et testé (393 tests avant la mission), mais pensé pour un actif et une stratégie à la fois |
| Robots MQL5 | ATO Gold Pilot 0.3.1 : cadre technique complet (13 protections, 12 contrôles de redémarrage), stratégie Donchian **sans avantage** : −805,16 $ (2023), −379,82 $ (2024) |
| Recherche passée | S1, S2, S3, H1, H3, robots commerciaux : sept expériences, **sept rejets** (EXP-0001 à EXP-0007) |
| Données | XAUUSD M1 complet de 2015 à 2026-10 (serveur de démonstration, spread = minimum de la minute). **Rien d'exploitable pour le forex, les indices, les actions ni la crypto** : EURUSD 2017 et USDJPY 2019 seulement |
| Ticks réels | depuis 2025-05 seulement : le coût réel aux ouvertures de séance est inconnu avant cette date |
| Bibliothèque | 11 ressources, aucune P1 ; les idées « smart money » n'ont aucune source vérifiable |

**Pourquoi les stratégies précédentes ont échoué.** Les essais passés et le criblage ci-dessous donnent la même réponse :
1. **Absence d'avantage brut, et non mauvais réglage.** Au coût nominal (optimiste), 186 des 378 configurations sont positives : une sur deux, comme un tirage au sort.
2. **Les coûts font le reste.** Au coût stressé, il en reste 37 ; 136 sont nettement négatives (t ≤ −2). Les stratégies à plus de 1 000 trades en cinq ans paient de 6 à 11 % du capital en coûts à la taille normalisée.
3. **La hausse de l'or n'est pas une stratégie.** Tenir l'or à l'achat pendant l'Asie rapporte 17 R au coût nominal pour 16,5 R de simple dérive : c'est EXP-0001, retrouvée à l'identique.
4. **Pas de défaut de simulation identifié** : le simulateur a 20 tests, dont un test de non-fuite vers le futur par famille. Ce contrôle reste celui du chercheur lui-même : un audit indépendant est à faire.

## 2. Criblage n° 1 : 13 hypothèses pré-enregistrées, 378 configurations, aucun candidat
| Famille | Essais | Net > 0 au nominal | Net > 0 au stressé | Meilleur t | Lecture |
|---|---|---|---|---|---|
| Cassure du range d'ouverture (`orb_sessions`) | 108 | 65 | 13 | 1,35 | rien de significatif ; aucune ne survit au coût sévère |
| Balayage de fin de New York pendant l'Asie (`sweep_ny_asia`, idée de RL-0002) | 64 | 52 | 4 | 0,17 | petit effet brut, effacé par les coûts de cette heure |
| Balayage du range asiatique par Londres (`sweep_asia_london`, RL-0001) | 16 | 2 | 0 | −0,70 | **rejetée** |
| Balayage de Londres par New York (`sweep_london_ny`) | 16 | 0 | 0 | −1,60 | **rejetée** |
| Balayage des extrêmes de la veille (`sweep_prevday`) | 8 | 3 | 0 | −0,26 | **rejetée** |
| Momentum intrajournalier, fin de séance (`imom_settle`, `imom_close`) | 16 | 1 | 0 | −2,19 | **rejetée**, dans les deux sens |
| Londres → New York (`imom_london_ny`) | 8 | 3 | 0 | −0,19 | **rejetée** |
| **Asie → Londres (`imom_asia_london`)** | 16 | 7 | 5 | **2,20** | **piste faible** (voir ci-dessous) |
| Fenêtres horaires (`tod_windows`) | 18 | 6 | 0 | −0,50 | **rejetée** : la dérive seulement |
| **Bande de bruit (`noise_band`)** | 12 | 12 | 11 | 1,50 | **piste faible** |
| Retour à la moyenne RSI(2) (`meanrev_rsi2`) | 48 | 22 | 0 | −0,19 | **rejetée** (confirme EXP-0002) |
| Retour à la moyenne Bollinger (`meanrev_boll`) | 48 | 13 | 4 | 0,71 | rien de significatif |

- **Aucune configuration ne passe les huit critères.** Aucune n'atteint t ≥ 2,5.
- Selon le protocole, le Sharpe annualisé maximal attendu par chance sur ces 378 essais est de 3,08 ; le meilleur essai est à 0,96. (Lecture exploratoire, hors protocole : 1,31 avec la variance théorique.)
- Reality Check de White par famille : la plus petite valeur p est 0,21. Aucune famille ne se distingue du hasard.

### Les deux pistes, sans les surestimer
| | Asie → Londres (a9067ccd) | Bande de bruit, COMEX (2d922575) |
|---|---|---|
| Règle | si l'or a bougé de plus de 0,25 ATR entre la clôture de la veille et 03:00 NY, suivre ce sens de 03:00 à 13:30 NY | à partir de 08:20 NY, suivre la première sortie de la bande d'écart habituel × 1,5, jusqu'à 16:00 NY |
| Trades | 417 | 509 |
| Net stressé, sévère | +13,3 %, +8,2 % | +7,2 %, +0,6 % |
| t | 2,20 | 1,50 |
| Par année | +4,7 ; +3,7 ; +0,7 ; −0,8 ; +5,1 | −0,0 ; +0,6 ; +2,7 ; +3,6 ; +0,3 |
| Contre le sens aléatoire | 99,5ᵉ centile | 98,4ᵉ centile |
| Contre la dérive | 26,7 R pour 1,5 R de dérive | 14,4 R pour 0,4 R |
| Voisins de grille convenables | 25 % | 25 % |
| Critères échoués | D2 (significativité), D5 (plateau) | D2, D5, D6 |

**Ce qu'il faut en retenir.** Ce sont les deux meilleurs résultats parmi 378 : il fallait s'attendre à en trouver d'aussi bons par hasard. Leurs voisins de grille ne tiennent pas. Elles ne sont **pas** des candidats et ne donnent droit à aucune période scellée.

## 3. Conséquence pour EXP-0008
L'idée de RL-0002 (balayage de fin de New York pendant l'Asie, puis retournement) a été mesurée ici sous 64 variantes, avec les séances en heure de New York. Au coût stressé, 4 sont positives et aucune n'est significative (meilleur t = 0,17). **Recommandation : ne pas consommer 2017-2019 pour EXP-0008.** Son protocole v1 reste « proposé », inchangé ; la décision revient au propriétaire.

## 4. Écart de méthode
Après ce criblage, j'avais proposé de modifier le calcul du Sharpe déflaté (écart n° 1). **Le propriétaire l'a refusé le 2026-11-12.** Les verdicts de ce rapport sont ceux du protocole d'origine ; la variante n'est conservée que comme analyse exploratoire étiquetée. Zéro candidat dans les deux lectures.

## 5. Suite
1. **Données multi-actifs** : c'est le verrou. Sans elles, la mission reste sur l'or.
2. **Tendance diversifiée à pas journalier** (la famille la mieux documentée dans la littérature) sur plusieurs actifs, avec ciblage de volatilité.
3. **Audit indépendant du simulateur** par un agent distinct de celui qui l'a écrit.
4. Les deux pistes peuvent recevoir une fiche d'hypothèse ciblée ; chaque essai de plus sera compté.
