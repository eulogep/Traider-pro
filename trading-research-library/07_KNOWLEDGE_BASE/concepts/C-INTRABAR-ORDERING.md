# C-INTRABAR-ORDERING — Ordre des événements à l'intérieur d'une bougie

Quand une bougie touche plusieurs niveaux (stop, objectif, break-even, liquidation, exécution d'un ordre limite), le simulateur doit fixer un ordre. Cet ordre est une hypothèse. Il doit être prudent, déclaré, compté, et borné par une lecture optimiste.

## Règles retenues dans le projet
- **Un prix continu atteint d'abord le niveau le plus proche.** Une liquidation ne précède un stop que si la bougie **ouvre** au-delà, ou si son prix est plus proche de l'entrée que le stop.
- **Un stop franchi par un écart d'ouverture est exécuté à l'ouverture**, pas au prix du stop.
- **Sur la bougie où un ordre limite est exécuté, on ne teste que le stop** : ce qui précède l'exécution dans la bougie est inconnu.
- Stop et objectif touchés dans la même bougie : stop d'abord. On compte ces bougies et on mesure la borne optimiste.
- MetaTrader : le testeur ne déclenche pas le minuteur marché fermé. Une règle qui dépend du minuteur (le début du jour serveur) se comporte différemment dans le testeur et sur un terminal réel ; elle est donc fixée à la première cotation.

## Erreurs trouvées
- Armand 5.2.0 : 139 liquidations fictives (corrigé en 5.2.1 et 5.2.2).
- Frontier EA 0.1.0 : début de journée sur le minuteur (corrigé en 0.2.0).

Chaque correction a un test qui échoue sur l'ancienne version. Voir `ENSEIGNEMENTS_2026-11-25.md`, E9 et E10.
