# Feuille de route technique v0.3

**H1 et H3 sont closes avec un résultat négatif et H5 n'est pas lancée, par décision du propriétaire du 2026-11-09 : `V03_CLOSURE.md`. Les sections suivantes restent comme trace ; aucune n'autorise un nouvel essai sans stratégie justifiée d'abord.**

But : trouver et tester des stratégies disposant d'un avantage mesurable pour notre propre Expert Advisor, sans obtenir de validation artificielle. Décisions du propriétaire du 2026-11-08 : H3 et H1 en priorité, H5 à part, H2, H4 et H6 reportées. Protocole et résultats : `V03_PROTOCOL.md`. Produit : `PILOT_PROCEDURE.md`. Sources : `docs/knowledge/KB-002_*`.

## 1. Ce que les robots commerciaux enseignent
Observé dans les transactions, sans connaître leur algorithme. Sources : `RESEARCH_V02.md`, `results/gold/regimes_v03.json`.

- **Le gain ne dépend pas du régime.** V3.70 3/0 sur 2023-2024 gagne dans tous : 65,36 $ par panier en forte volatilité, 54,33 en tendance haussière, 37,11 en range, 28,91 en tendance baissière. Aucun filtre de régime n'expliquerait donc ce gain à lui seul.
- **La profondeur et le recul restent faibles jusqu'à l'accident.** Sur ces deux années, recul maximal de 0,81 ATR20 au moment du dernier ajout, sur tous les régimes.
- **La perte est de nature différente.** Au réglage sélectionné, il faut environ 200 paniers gagnants moyens pour rembourser le pire (V3.70 : 200,7 ; X41 : 199,4), et le pire efface le compte : le drawdown atteint 95,75 % et 95,08 %. Additionner les gains annuels n'a donc pas de sens : chaque période repart ici de 10 000 $, et les lots suivent le solde, si bien qu'un seul compte aurait probablement porté une perte à son échelle (déduction, non simulée).
- **La taille grossit avec le succès.** Lots maximaux de V3.70 4/0 : 2,04, 5,04, 6,20, puis 12,80 lors du panier fatal.
- **Sans empilement, le gain disparaît** (`EXPLORATORY_DDVALUE.md`, section 4 de `RESEARCH_V02.md`).

**Conséquence pour notre robot :** viser une courbe régulière est un piège. La question utile est : quel gain reste-t-il une fois la perte bornée ? H5 la pose directement.

## 2. Régimes de marché, exploration 2020-2024
`regimes_v03.py`, 1 213 jours, rang de volatilité disponible à partir du 2020-04-21. Définitions sans futur : tendance si ER20 ≥ 0,30, range si ER20 < 0,15, forte volatilité si ATR20 % au 80ᵉ centile glissant ou plus. Chaque chiffre est un regard de plus sur les mêmes données.

| Part des jours | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|
| Range | 41,8 % | 34,1 % | 25,6 % | 32,7 % | 27,9 % |
| Tendance hausse / baisse | 19,2 / 3,3 % | 15,5 / 18,6 % | 8,1 / 11,2 % | 14,8 / 13,6 % | 20,9 / 0,4 % |
| Forte volatilité | 9,3 % | 0 % (année calme après les pics de 2020) | 33,7 % | 12,5 % | 31,8 % |
| Or détenu : rendement / pire recul | +24,56 / 14,91 % | −4,20 / 14,37 % | −0,34 / 21,96 % | +12,95 / 12,37 % | +26,28 / 9,07 % |

- **Aucun régime ne prédit nettement le lendemain.** Seul résultat au-dessus de 2 : après tendance baissière, +2,91 $, t 2,14 sur 119 jours ; +0,105 ATR, t 1,82 en unités de volatilité. Sur ce nombre de regards et dans une hausse, ce n'est pas une preuve. Il n'est pas retenu.
- **Le « range » ne revient pas à sa moyenne.** Ratio de variance H1 proche de 1 (1,07 sur 4 h ; un retour à la moyenne donnerait nettement moins de 1). Une stratégie de retour à la moyenne dans ce régime n'a donc aucun appui ici : **je l'ai retirée des hypothèses**.
- **Contraction ne précède pas expansion.** L'amplitude à 5 jours suit le niveau présent : 2,01 ATR60 après contraction, 2,29 en régime normal, 3,14 après expansion. L'idée classique « compression puis cassure » n'a pas d'appui ici : **retirée aussi**.
- **La volatilité persiste, mais faiblement.** Corrélation de rang de l'amplitude journalière : 0,24 ; du rendement absolu : 0,02.
- **Pas de suite après un choc de prix.** z ≥ 3 : t −0,10 sur 1 929 événements ; z ≥ 5 : t −0,23 sur 409.
- **Heures.** De 15:00 à 17:00, l'amplitude moyenne d'une minute atteint environ 1,10 $, soit près de 1,9 fois la moyenne des heures (0,59 $), contre 0,30 à 0,44 $ la nuit. Le spread enregistré passe de 0,07-0,08 $ à 0,14-0,16 $ entre 23:00 et 01:00.
- **Momentum lent de l'or seul.** Peu concluant sur cinq ans, et moins bon que le long seul (+8,59 $ contre +16,35 $ par 21 jours sur 63 jours de recul). Le swap est négatif dans les deux sens : d'après trois trades de 2024 seulement, environ 12,5 $ par lot et par nuit à l'achat et 4,5 $ à la vente, triplé un soir de semaine. À mesurer proprement, car il pèsera sur toute détention longue.

**Bilan honnête : ces données n'indiquent aucun avantage évident.** Les six hypothèses sont des paris à réfuter, pas des découvertes.

## 3. Plan d'implémentation MQL5
Branche `experiment/ato-gold-v03`, créée depuis `experiment/ato-gold-v02`. `ATO_Gold_EA.mq5`, `ATO_Gold_EA_v02.mq5`, `AtoGoldCore.mqh`, `AtoSignalsV02.mqh` restent intacts.

| Fichier neuf | Contenu |
|---|---|
| `experts/AtoSignalsV03.mqh` | règles pures : momentum D1, lots par volatilité, sens de H4, seuils du panier, table d'annonces |
| `experts/ATO_SignalsV03_Tests.mq5` | tests de chaque règle dans le testeur, y compris bornes exactes |
| `experts/ATO_Gold_EA_v03.mq5` | expert testeur seulement, `InpHypothesis`, protections de `AtoGoldCore` |
| `experts/ATO_FxMomentum_v03.mq5` | H2, multi-symboles, à part pour ne pas compliquer l'or |
| `run_v03.py` | lancement limité aux années du protocole, refus d'un second passage, empreinte figée |
| `compare_v03.py`, `placebo_v03.py` | critères, R1, R2, coûts stressés, bootstrap par blocs, testés en Python |
| `data/announcements_2015_2026.csv` | H6 : dates officielles, horodatées, provenance par ligne |

| Ordre | Travail | Difficulté | Porte de sortie |
|---|---|---|---|
| 1 | `compare_v03`, `placebo_v03`, stress de coûts, registre des essais, **tests sur données synthétiques nulles** (un signal aléatoire doit échouer) | moyenne | sinon pas de test |
| 2 | H3 et H1 : le plus simple, mêmes briques ; mode « position lente » ; lecture du swap | faible | tests de chaque règle, contrôles journal contre rapport MT5 |
| 3 | H4 | faible | idem |
| 4 | H2 : vérifier la couverture des quatre paires 2015-2019, conversions de profit | moyenne | données absentes : H2 déclarée non testable, pas remplacée |
| 5 | H5 : plusieurs positions, borne de panier, scénarios de protection dédiés | moyenne à forte | la borne doit être vue agir |
| 6 | H6 : table d'annonces, heures serveur avec changements d'heure | moyenne | sources incomplètes : H6 déclarée non testable |
| 7 | Sceller, puis sélection | faible | commit du protocole et du code **avant** le premier essai |

## 4. Vers un robot réellement autonome
Tester ne suffit pas. Avant toute demande d'autorisation de démo, quel que soit le résultat, il faudra pour la stratégie retenue :
- rejouer les 13 scénarios de protection ;
- traiter les points B à E de KB-002 : nouvelle cotation au réessai, trades fractionnés, redémarrage avec conservation du pic d'équité et de l'arrêt, absence de ticks et données figées ;
- ajouter une vérification de contrat exact ;
- définir la borne de perte contre gaps et le suivi d'exécution ;
- **obtenir l'autorisation écrite du propriétaire pour cette version** (`DEMO_PROCEDURE.md`). Aucune étape de ce document ne la donne.

Hors périmètre tant qu'aucun signal ne survit : apprentissage automatique, meta-labeling, macro lente, filtre d'annonces comme surcouche. Chacun compterait comme nouvel essai.

## 5. Décisions du propriétaire
1. Accord, modification ou retrait de chacune des six hypothèses.
2. Limite de drawdown acceptable (15 % proposés).
3. Écarts de protection de H1, H2, H3 et H5.
4. Consommation de 2017-2019 en sélection et de 2015-2016 en validation.
5. Attente d'au moins 6 mois pour le final prospectif.
6. Courtier cible : les coûts de ce serveur de démo ne sont pas ceux d'un compte réel.
