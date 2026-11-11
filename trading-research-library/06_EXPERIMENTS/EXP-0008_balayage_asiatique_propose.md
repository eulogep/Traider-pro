# EXP-0008 — Balayage asiatique du haut ou du bas de fin de séance New York, puis retournement (XAUUSD)

**Statut : proposé. Protocole rédigé le 2026-11-11 (version 1), non figé, non codé, non lancé.** Aucune période n'est consommée et aucun backtest n'est autorisé. Source : RL-0002 ; concepts C-LIQUIDITY-SWEEP et C-SESSION-EFFECTS.

Le propriétaire a demandé de ne formaliser cette expérience qu'après l'avoir comparée à EXP-0001 et EXP-0003 (décision du 2026-11-11). La comparaison vient donc en premier ; le protocole n'existe que parce qu'elle conclut à une différence vérifiable.

## 1. Comparaison avec les deux expériences asiatiques rejetées
Règles d'EXP-0001 et EXP-0003 : `mt5/V02_PROTOCOL.md`, tableau « Les trois hypothèses ». Heures du serveur (Europe/Athens).

| | EXP-0001 (v0.2 S1), rejetée | EXP-0003 (v0.2 S3), rejetée | EXP-0008, proposée |
|---|---|---|---|
| Mécanisme supposé | demande d'Asie : le prix monte pendant la séance | l'ouverture de Londres casse le range de la nuit | l'Asie va chercher l'extrême de fin de New York, puis se retourne |
| Niveau de référence | aucun | plus haut et plus bas des barres de 02:00 à 09:00 **du jour** | plus haut et plus bas de la **fin de séance New York de la veille** |
| Condition d'entrée | aucune : chaque jour | une barre H1 de 10:00 à 15:00 clôture hors du range | ce niveau est dépassé pendant l'Asie |
| Sens | achat seulement | **dans** le sens de la cassure | **contre** le mouvement qui a pris le niveau |
| Entrée | ouverture de la barre de 02:00 | ouverture suivante, donc de 11:00 à 16:00 | de 01:15 à 09:00 (section 2) |
| Sortie | stop, objectif ou 10:00 | stop, objectif ou 22:00 | stop, objectif ou 10:00 |
| Stop, objectif, taille | 2 ATR14 H1, 3 ATR14 H1, 0,5 % | identiques | identiques : **choix du protocole**, absents de la source |

**Ce qui diffère, et comment le vérifier.**
1. **Niveau de référence.** Ni S1 ni S3 n'utilisent la séance new-yorkaise de la veille. La différence est écrite dans la règle : rien à mesurer.
2. **Condition et sens.** S1 achète chaque jour. EXP-0008 n'entre que si un niveau est pris, et vend autant qu'elle achète si les deux niveaux sont pris aussi souvent. **Vérification avant toute mesure de résultat :** la part des ventes parmi les signaux (porte G1, section 3).
3. **Moment.** S3 entre au plus tôt à 11:00, alors qu'EXP-0008 est toujours sortie à 10:00. **Aucune position n'est commune, par construction.** Cela se vérifie sur les journaux, sans calcul de gain.

**Ce qui recoupe.**
- **Avec S1 :** les mêmes heures, de 02:00 à 10:00. Un achat d'EXP-0008 ressemble à un trade de S1 décidé à une autre heure. Si les achats dominent, EXP-0008 ne fait que rejouer S1, déjà rejetée. D'où la porte G1 et l'obligation de battre S1 sur la même période (critère 5).
- **Avec S3 :** la même famille d'idées, les extrêmes de séance. Mais les niveaux, le moment et la logique diffèrent. La fiche précédente disait « mécanisme opposé à EXP-0003 » : c'est inexact. L'opposé de S3 serait de vendre la cassure de Londres, ce qu'EXP-0008 ne fait pas.

**Conclusion.** EXP-0008 apporte une différence vérifiable sur trois points écrits : le niveau, la condition et le sens. Deux d'entre eux se contrôlent sans regarder un seul résultat. La formalisation est donc justifiée. Comme c'est la **troisième hypothèse testée sur la séance asiatique**, le seuil statistique tient compte des deux premières (critère 3).

## 2. Règles, version 1
Chaque valeur est fixée **a priori**, à partir de la structure publique des séances et des conventions de la v0.2, jamais d'après des données. **Aucune variante ne sera testée.**

| # | Élément | Valeur | Justification |
|---|---|---|---|
| R1 | Fin de séance New York | barres H1 ouvrant à 21:00, 22:00 et 23:00, serveur, **de la veille** (14:00 à 16:59 à New York) | « final hours » est au pluriel ; ce sont les trois dernières heures avant la pause quotidienne de 17:00 à New York, qui correspond à la pause des cotations de 23:59 à 01:00 serveur |
| R2 | Niveaux | plus haut et plus bas de ces barres, prix bid, comme les bougies de MT5 | l'heure 23:00 compte : on n'y exécute pas, mais il y a des cotations |
| R3 | Séance asiatique | barres M15 ouvrant de 01:00 à 08:45, serveur | « as soon as Asia opens » : dès la reprise des cotations à 01:00 ; fin avant 09:00, comme le range de S3 |
| R4 | Déclencheur | première barre M15 de R3 dont le plus haut dépasse strictement le niveau haut, ou dont le plus bas passe strictement sous le niveau bas ; décision à sa clôture, ordre au marché à l'ouverture de la barre suivante | la source dit « dès qu'il le prend ». La barre M15 close suit la convention de nos robots (décision sur barre close). **Écart assumé :** au plus 15 minutes de retard, et aucune variante « au toucher » ne sera testée |
| R5 | Sens | vente après la prise du haut, achat après la prise du bas | la source |
| R6 | Les deux niveaux pris | une barre qui prend les deux : aucun trade cette nuit-là ; sinon le premier niveau pris décide, et un seul trade par nuit | la source ne dit rien ; on retient la règle la plus simple, sans ambiguïté |
| R7 | Stop, objectif, taille | stop à 2 ATR14 H1, objectif à 3 ATR14 H1, risque de 0,5 % de l'équité, une position | les conventions de S1 et S3 : même risque, donc comparaison directe. La source ne donne rien |
| R8 | Sortie temporelle | ouverture de la barre de 10:00 | comme S1 ; le trade reste dans la séance asiatique |
| R9 | Protections | celles de v0.1.1, sans changement : limite journalière, budget de drawdown de 10 % | comme v0.2 |
| R10 | Changement d'heure | décalage fixe de 7 h avec New York. Pendant les semaines où les États-Unis et l'Europe ne changent pas d'heure le même jour, il vaut 6 h : approximation assumée, et ces jours sont rapportés à part. *Revue : ce sont environ quatre semaines par an, 19 jours en 2024, et non « deux à trois » ; voir B2* | v0.2 assumait déjà des bandes fixes |

Par construction, **aucune position ne traverse l'heure sans exécution** (23:00 à 23:59) ni la pause des cotations (23:59 à 01:00), et aucune ne paie de swap : l'entrée a lieu à 01:15 au plus tôt, la sortie à 10:00 au plus tard.

## 3. Avant toute mesure de résultat : portes de non-redondance
Elles se calculent sur la répétition 2020-2024, à partir des **signaux seulement**, sans gain ni perte.
- **G1, non-redondance avec S1 :** les ventes doivent représenter au moins 20 % des signaux, et les achats aussi. Sinon EXP-0008 est déclarée **redondante avec EXP-0001** et s'arrête sans mesure.
- **G2, fréquence :** au moins 50 signaux par an en moyenne. Sinon elle est **inconclusive par construction**, et les périodes réservées ne sont pas ouvertes.
- **G3, séparation d'avec S3 :** aucune position commune. Un seul recouvrement est une erreur de code, à corriger avant toute mesure.

## 4. Conditions, coûts et comparateurs
- **Conditions :** celles de `mt5/V03_PROTOCOL.md`, sans changement : XAUUSD M15, modèle 0, 10 000 USD, 1:100, sans commission sur ce serveur.
- **Coûts pris pour les décisions :** stressés, spread × 2,5 mesuré en ticks réels. C'est essentiel ici : l'entrée tombe juste après la fenêtre la plus chère (0,14 à 0,16 $ de 23:00 à 01:00, contre 0,07 à 0,08 $ en journée ; `mt5/V03_ROADMAP.md`), et le spread réellement payé de 01:00 à 02:00 n'est pas connu. *Revue : « mesuré en ticks réels » n'est pas réalisable avant 2025-05 ; voir B1.*
- **Coûts rapportés à part :** sévères, avec 0,30 $ de glissement par côté, valeur hypothétique.
- **Comparateurs, mêmes périodes et mêmes coûts :**
  - **C-S1 :** les règles de S1 rejouées ;
  - **C-SENS :** les mêmes entrées et sorties en sens inverse, c'est-à-dire suivre la prise du niveau ;
  - **C-PLACEBO :** 1 000 tirages, mêmes tailles et durées, sens au hasard, départ au hasard dans la même fenêtre de nuit, graine 20261111 ;
  - **l'or détenu** à même exposition.

## 5. Périodes
| Période | Rôle |
|---|---|
| 2020-2024 | **répétition**, déjà consultée pour d'autres hypothèses : mécanique, portes G1 à G3. Les résultats sont rapportés mais **ne décident rien** |
| 2017-2019 | **sélection**, une seule fois, sur **décision du propriétaire** |
| 2015-2016 | **validation**, une seule fois, si la sélection passe |
| 2025 → 2026-10 | **stress** : peut rejeter, ne peut pas valider |
| après le gel | **final prospectif**, au moins 6 mois, sans lecture intermédiaire |

Le gel se fait comme pour la v0.3 :
- le protocole et le code sont commités avant la répétition ;
- l'empreinte du code est fixée après la répétition, avant la sélection.

Le code sera un expert de recherche **distinct**, jamais dérivé d'`ATO_Gold_Pilot_Demo.mq5` et jamais placé dans les fichiers du robot démo.

**Essais :** un par année et par série (candidat, C-S1, C-SENS), pas un de plus. Un essai qui échoue pour une raison technique est refait, et son défaut est écrit.

## 6. Critères, fixés avant toute mesure
Ils se calculent sur la sélection 2017-2019, à partir des rendements nets journaliers stressés, avec un t sur blocs hebdomadaires. **PASSE** seulement si tous tiennent :
1. contrôles d'exécution sans échec (journal contre rapport MT5), aucun stop-out ;
2. net > 0 sur la période, et sur au moins 2 années sur 3 ;
3. **t ≥ 2,4** : correction de Bonferroni à 5 % pour les trois hypothèses testées sur la séance asiatique (S1, S3, EXP-0008), le même seuil que la v0.2 ;
4. au-dessus du 95ᵉ centile de C-PLACEBO ;
5. net supérieur à C-S1 et à C-SENS sur la période ;
6. drawdown d'équité < 10 % chaque année ;
7. pire trade ≤ 1,5 % du solde avant le trade ;
8. au moins 50 trades par an, sinon **INCONCLUSIVE**.

Verdicts possibles : **REJETÉE**, **INCONCLUSIVE**, **PASSE**. Chaque essai est inscrit, même s'il échoue.

Si la sélection passe :
- la validation sur 2015-2016 applique les mêmes critères, avec t ≥ 2,4 sur la sélection et la validation réunies ;
- viennent ensuite le stress, puis le final prospectif.

Un échec arrête la suite, sans retouche.

**Puissance.** t ≈ Sharpe × √années. Passer t ≥ 2,4 sur 3 ans demande un Sharpe proche de 1,4. Ce protocole écarte donc plus facilement qu'il ne prouve ; un avantage réel mais modeste serait manqué.

**Autres marchés.** La source dit avoir testé « toutes ces paires ». Pour le forex, nos données de 2015 à 2019 sont insuffisantes (`mt5/V03_ROADMAP.md`, H2 déclarée non testable). Une extension serait une **expérience séparée**, après vérification des données. Elle ne sera pas ajoutée à celle-ci après coup.

## 7. Ce qui ne sera pas fait
- Aucune optimisation de la fenêtre, du déclencheur, du stop ou de l'objectif.
- Aucune présentation des 90 % ou des 80 000 $ annoncés par la source comme une référence.
- Aucune exécution sur un compte, et aucun lien avec ATO Gold Pilot 0.3.1 Demo.

## 8. Ce qu'il reste à décider, par le propriétaire
1. **Approuver ce protocole tel quel**, ou le corriger avant tout code. Il passe alors au statut `protocole_figé`.
2. **Autoriser** le code de l'expert de recherche et la répétition 2020-2024 dans le Strategy Tester. **Ce n'est pas autorisé aujourd'hui.**
3. Plus tard, et seulement si les portes G1 à G3 passent : **ouvrir 2017-2019**.

## 9. Revue de cohérence avant le gel, 2026-11-11
Demandée par le propriétaire avant de figer le protocole. **Aucun backtest et aucun calcul de signal.** Seuls des documents ont été relus, plus les **horodatages** des bougies M1 de 2024, une année déjà consultée, sans lire un seul prix. Statut inchangé : proposé.

### Points bloquants, à trancher par le propriétaire avant le gel
- **B1, mesure des coûts irréalisable telle qu'écrite.**
  - Les ticks réels ne sont disponibles localement que depuis 2025-05 (`mt5/ATO_GOLD_EA.md`, section 9). Avant cette date, le spread disponible est celui des bougies M1, c'est-à-dire **le minimum de la minute**.
  - La v0.3 a d'ailleurs calculé son stress sur le spread relevé à l'entrée par le robot, en modèle 0 (`compare_v03.py`), malgré la formule « mesuré en ticks réels » de son protocole.
  - Pour une stratégie qui entre juste après la reprise, ce minimum est plus optimiste qu'en journée.
  - **À choisir :** soit le spread minimum × 2,5, en le déclarant optimiste ; soit un plancher de spread par heure, fixé maintenant d'après les ticks réels de 2025-05 → 2026-10 (des coûts, pas des résultats).
- **B2, le changement d'heure déplace la pause, donc les fenêtres.**
  - En 2024, les cotations reprennent à 01:00 sur 239 jours et à **00:00 sur 19 jours**. Ce sont exactement les semaines de décalage : du 11 au 28 mars et du 28 octobre au 1ᵉʳ novembre. La dernière cotation tombe alors vers 22:58.
  - Ces jours-là, la barre de 23:00 n'existe pas : R1 n'a que deux barres. De plus, l'Asie commence une heure avant R3 : un niveau pris de 00:00 à 00:59 échappe au déclencheur.
  - **À choisir :** soit caler R1 et R3 sur la pause, c'est-à-dire sur l'heure de New York ; soit garder les heures fixes du serveur et exclure ces jours.
- **B3, jours sans fenêtre New York complète.**
  - **Jours fériés et clôtures anticipées :** en 2024, 5 jours ont leur dernière cotation à 21:29.
  - **Lundis :** les niveaux seraient ceux du vendredi, et l'écart du week-end peut les « prendre » dès l'ouverture.
  - **À fixer :** un nombre minimal de barres pour R1 (par exemple trois exigées, sinon aucun trade), et le traitement des lundis (inclus ou exclus).
- **B4, protections ambiguës.**
  - La section 4 renvoie aux « conditions de la v0.3, sans changement », qui comprennent une limite journalière de 2 % et un arrêt à 10 % de drawdown.
  - R9 renvoie aux protections de v0.1.1 : perte et budget journaliers de 1 %, budget de drawdown de 10 %.
  - **À choisir :** l'un des deux. Les protections de v0.1.1 gardent la comparaison directe avec S1, S3 et C-S1.

### Non bloquant
- **Pas d'ajustement opportuniste dans les paramètres repris de la v0.2.**
  - Stop à 2 ATR14 H1, objectif à 3 ATR14 H1 : valeurs courantes, « fixées avant tout test et non optimisées » (`mt5/ATO_GOLD_EA.md`).
  - Risque de 0,5 % : justifié par le lot minimal de 0,01, pas par un résultat.
  - Sortie à 10:00 : fixée par le protocole v0.2 avant tout test de S1.
  - Fenêtres R1 et R3 : choisies d'après les heures publiques des séances.
  - **Aucun signal d'EXP-0008 n'a jamais été calculé.**
  - Le seul regard sur des données a porté sur des horodatages, après la rédaction des règles.
- **La sortie à 10:00 décidera probablement de la plupart des trades.** La nuit est calme : amplitude d'une minute de 0,30 à 0,44 $, contre 0,59 $ en moyenne. Un objectif de 3 ATR H1 en moins de 9 heures sera rarement atteint. C'est une attente, non mesurée ; elle vaut aussi pour S1 et ne change pas la comparaison.
- **Indice défavorable déjà connu.** L'exploration de 2020-2024 n'a trouvé aucun retour à la moyenne en H1 (ratio de variance 1,07 sur 4 h ; `mt5/V03_ROADMAP.md`). EXP-0008 teste un retournement **conditionnel** à la prise d'un niveau, ce qui n'est pas la même question. Mais l'indice n'est pas favorable.
- **Données disponibles.** Bougies M1 XAUUSD de 2015 à 2026-10 dans la copie principale (`mt5/results/gold/`, non suivies par git) ; 2015 démarre tard. Les heures de reprise des années réservées ne sont pas encore vérifiées : à faire avec le contrôle de couverture, avant le gel.
- **Différences avec EXP-0001 et EXP-0003 :** confirmées après relecture du protocole v0.2. La porte G3 tient aussi pendant les semaines de décalage : S3 n'entre jamais avant 11:00.
