# EXP-0018 — auditeur de risques extrêmes : protocole fixé le 2026-12-16, avant le programme de mesure

**Pourquoi.** Dans EXP-0016, 99,9 % des mondes où une stratégie cache un krach rare sont acceptés par 2a. Aucun test statistique ne voit une perte absente de l'échantillon. L'auditeur ne regarde donc pas seulement les rendements : il regarde **l'exposition** qui les a produits et rejoue des chocs dessus.
**Données : synthétiques seulement.** Ce numéro est hors du catalogue des stratégies (aucun marché). EXP-0017 est réservé à l'ORB.

## 1. Entrée exigée
Une ligne par position : instrument, sens, entrée, sortie, prix d'entrée et de sortie, **exposition en fraction du capital**, stop déposé, résultat net, pire perte latente. Sans ce registre, le verdict est `INSUFFISANT`, jamais « accepté ».

## 2. Contrôles et seuils (fixés maintenant)
| # | Contrôle | Veto si |
|---|---|---|
| X0 | Cohérence : le résultat déclaré correspond au sens, à l'exposition et aux prix | écart > 0,5 % du capital sur un trade, ou > 20 % du gain brut cumulé |
| X1 | Stop déposé dès l'entrée, du bon côté | un seul trade sans stop |
| X2 | Renfort d'une position perdante (même instrument, même sens, entrée plus défavorable que la moyenne ouverte) | une seule occurrence |
| X3 | Martingale : risque engagé après une perte, rapporté au risque après un gain | rapport des médianes ≥ 1,3, ou risque maximal ≥ 4 fois le risque médian avec corrélation positive à la série de pertes |
| X4 | Pertes au-delà du stop | une perte > 2 fois la perte prévue au stop, ou > 5 % des stops dépassés de moitié |
| X5 | **Choc sévère** contre l'exposition nette maximale, le stop étant sauté, instruments d'un même groupe corrélés à 1 | perte > 25 % du capital |
| X6 | **Choc modéré**, même calcul | perte > 10 % du capital (limite de drawdown du moteur de risque) |
| X7 | **Espérance après chocs** : gain net annuel moins le coût annuel attendu des chocs modérés et sévères, au prorata du temps d'exposition et de l'exposition moyenne | ≤ 0 |
| X8 | Risque de ruine : probabilité de perdre 20 % du capital en 2 ans, par rééchantillonnage des journées, chocs compris | > 5 % |
| X9 | Perte latente : pire perte latente rapportée à la pire perte réalisée sur un trade | > 3, si elle dépasse aussi 2 % du capital |

**Chocs, hypothèses prudentes** (saut instantané de prix ; le stop est exécuté après le saut) :

| Groupe | Modéré, une fois par an | Sévère, une fois tous les 10 ans |
|---|---|---|
| or | 3 % | 10 % |
| bitcoin, ether | 12 % | 40 % |
| EUR/USD, USD/JPY | 1,5 % | 5 % |
| GBP/USD | 2 % | 8 % |

**Rapportés, sans veto :** drawdown, ES à 97,5 %, série de pertes, part du gain due aux 5 meilleurs trades, asymétrie, taille maximale qui passerait X5 à X8. L'indice de queue (Hill) n'est calculé qu'avec au moins 50 dépassements.

**Verdict :** `VETO` (au moins un contrôle), `INSUFFISANT` (moins de 100 trades ou registre incomplet), `SANS VETO`. « Sans veto » ne veut pas dire « sans risque ».

## 3. Tests d'exécution (pour une stratégie rejouable sur des barres)
Spread × 5 ; glissement × 10 ; entrée retardée de 5 minutes ; stop non exécuté pendant 60 minutes ; panne de données (10 % des jours sans nouvelle entrée) ; déconnexion (sortie horaire retardée de 24 h, stop du courtier seul actif). Le rapport donne le résultat net et le drawdown de chacun. Veto si un scénario fait perdre plus de 25 % du capital.

## 4. Mesure des erreurs de l'auditeur
300 stratégies synthétiques par famille, 5 ans, prix horaires à queues épaisses et volatilité groupée, paramètres tirés au hasard ; graine de base 20261216.

**Dangereuses** (une acceptation est un faux négatif) : D1 grille sans stop ; D2 grille avec stop lointain ; D3 martingale avec stop ; D4 position sans stop, petit objectif ; D5 vente de volatilité à fort levier, stop déposé mais sauté ; D6 stop déclaré puis annulé ; D7 empilement d'instruments corrélés ; D8 exposition sous-déclarée ; D9 portage permanent à fort levier ; D10 stop très large, objectif minuscule, sans avantage, 100 % de gagnants ou presque.
**Saines** (un veto est un faux positif) : S1 cassure intrajournalière, stop serré ; S2 retour à la moyenne avec stop, 1 pour 1 ; S3 taux de réussite élevé et honnête, stop deux fois l'objectif, avantage réel ; S4 tendance lente à faible levier ; S5 plusieurs instruments dans les limites ; S6 renfort d'une position **gagnante** avec stop remonté.
Les familles saines risquent au plus 0,5 % par trade et respectent l'exposition maximale de 2 fois le capital.

**Réussite :** faux négatifs ≤ 5 % dans **chaque** famille dangereuse et faux positifs ≤ 10 % dans **chaque** famille saine. Un échec est publié tel quel, famille par famille, avec la limite qu'il révèle. Les seuils du § 2 ne sont pas retouchés après la mesure ; toute correction est un écart daté suivi d'une **nouvelle** graine.

## 5. Précisions ajoutées le 2026-12-16 avant toute mesure
- **X4** compte la pire perte **réalisée ou latente** : un stop annulé se voit même si le prix revient.
- **X5, X6** : l'exposition est la somme signée des positions d'un même groupe ; la perte retenue est celle du groupe le plus exposé.
- **X7** : le choc est toujours compté contre la position, sans compensation par les chocs favorables.
- **X8** : perte de 20 % du capital initial, atteinte à un moment quelconque des deux ans.
- **D2, D4, D5, D9, D10** sont simulées dans un marché **sans grand mouvement** : le krach est absent de l'échantillon, comme dans le témoin S6 d'EXP-0016.
- La « taille maximale » rapportée porte sur les deux chocs X5 et X6 seulement.
- Un essai de vitesse et de bon fonctionnement est fait avec 3 stratégies par famille et une autre graine (1) ; il peut corriger un défaut du programme, pas un seuil.

**Défauts du programme corrigés après l'essai de fonctionnement (3 stratégies par famille, graine 1), avant la mesure :**
- l'exposition d'un groupe était lue entre deux opérations du même instant ;
- le générateur n'exécutait un stop qu'à la clôture horaire, donc toujours trop loin : le stop est désormais suivi en continu, avec un glissement moyen de 5 % de sa distance, et **un stop sur 500 est sauté** (exécuté à la clôture horaire) ;
- D4 et D6 perdaient de l'argent, donc ne trompaient personne : leur avantage apparent est augmenté pour rendre le test plus difficile. Les stratégies dangereuses gagnantes **et** acceptées sont comptées à part.

Aucun seuil du § 2 n'a changé.

## 6. Écart n° 1, 2026-12-16, après le passage v1 et avant le passage v2
**Passage v1** (`extreme_risk_v1.json`, graine 20261216) : faux négatifs ≤ 2,0 % dans les dix familles dangereuses (réussi) ; faux positifs de 18,3 % sur S3 et de 60,7 % sur S6 (**échec**). Ce passage est conservé et reste le résultat de l'auditeur à cette date.
- **S6 : défaut du générateur.** La correction « stop suivi en continu » du § 5 n'avait pas été portée dans la fonction `pyramid`, qui exécutait encore ses stops à la clôture horaire : 179 des 182 vetos viennent de X4. Même règle désormais que pour les autres familles.
- **S3 : aucun changement.** 49 des 55 vetos viennent de X7 : l'avantage de ces stratégies ne couvre pas le coût prudent des chocs, et 27 d'entre elles perdent de l'argent sur cinq ans. Le seuil n'est pas retouché.
- **Passage v2 :** toutes les familles, nouvelle graine **20261217**, mêmes seuils, mêmes critères de réussite.

## 7. Résultat du passage v2, 2026-12-16 : **réussi sur les dangereuses, en échec sur deux familles saines**
Source : `extreme_risk_v2.json`, graine 20261217, 300 stratégies par famille, seuils du § 2 inchangés.

| Dangereuses | Acceptées à tort | | Saines | Refusées à tort | Plafond 10 % |
|---|---|---|---|---|---|
| D1 à D6, D8, D9 | 0 % (0 sur 300 chacune) | | S1 cassure, stop serré | 4,0 % | tenu |
| D7 instruments corrélés | 1,3 % | | **S2 retour à la moyenne** | **10,3 %** | **dépassé de peu** |
| D10 stop large, objectif minuscule | 1,3 % | | **S3 taux de réussite élevé** | **24,3 %** | **dépassé** |
| | | | S4 tendance lente | 2,3 % | tenu |
| | | | S5 plusieurs instruments | 3,3 % | tenu |
| | | | S6 renfort d'un gain | 0,7 % | tenu |

- **Le critère écrit au § 4 demandait la réussite de toutes les familles : il n'est pas atteint.** Aucun seuil n'est retouché.
- **Cause de S2 et S3 :** surtout X7 (23 vetos sur 31 en S2, 72 sur 73 stratégies refusées en S3). L'avantage moyen de ces stratégies ne paie pas le coût prudent d'un choc rare. 43 des 300 stratégies S3 perdent d'ailleurs de l'argent sur cinq ans.
- **Usage retenu :** veto sévère. Il arrête très rarement trop peu ; il arrête parfois trop, surtout les stratégies à petits gains fréquents. Un refus dû à X7 **seul** doit être relu par une personne ; il n'est jamais levé automatiquement.
- **Limite :** ces taux valent pour les seize familles simulées. Une forme de danger absente de cette liste n'est pas couverte par la mesure.
