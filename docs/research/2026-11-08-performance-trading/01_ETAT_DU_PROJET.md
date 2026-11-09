# Traider Pro — état constaté avant recommandations

Lecture du 8 novembre 2026. Audit documentaire et lecture statique ciblée, **pas un audit exhaustif du code, pas une nouvelle mesure de performance**. Les empreintes initiales sont dans `evidence/project_before.json`.

**Modification concurrente constatée :** `ATO_Gold_EA.mq5` a changé pendant la recherche, sans intervention de cette mission. Le tableau et les références B–E ci-dessous décrivent la première lecture (385 lignes) ; les fonctions citées permettent de retrouver les sections après décalage. Une seconde lecture (408 lignes), archivée dans `evidence/local/mt5__experts__ATO_Gold_EA.mq5.txt`, confirme l'ajout d'un arrêt journalier verrouillé, du risque des positions ouvertes et d'injections de panne. Le point A est donc mis à jour ci-dessous. Aucune stabilité ultérieure de cette copie de travail n'est présumée.

## Verdict

Le principal obstacle n'est pas un manque d'indicateurs : **il faut démontrer un avantage net, dans une simulation assez fidèle pour ne pas le fabriquer**. Le projet dispose déjà de bonnes briques de recherche. Cela ne prouve ni que toutes fonctionnent sans défaut, ni qu'une stratégie gagne réellement.

Trois objets doivent rester séparés :

1. **Moteur Python** de simulation et de validation (`quant/`).
2. **Ancienne stratégie illustrative EMA + trois bougies**, dont les rapports locaux concluent à des pertes.
3. **Nouvel EA maison `ATO_Gold_EA`**, Donchian H1 / tendance EMA H4 / stops ATR : une hypothèse distincte, dont cette recherche n'a exécuté aucun backtest.

Les robots commerciaux tiers sont encore un quatrième objet : leurs résultats et paramètres ne permettent pas de déduire leur code interne.

## Constat → preuve locale → implication

| Constat | Preuve locale | Décision de recherche |
|---|---|---|
| Python interdit live et démo | `quant/src/ai_trader_optimizer/safety.py:12–21` | Conserver ces verrous ; aucune activation dans cette mission. |
| Le nouvel EA refuse le fonctionnement hors testeur et revérifie avant les ouvertures/fermetures | `mt5/experts/ATO_Gold_EA.mq5:76–82,151–154,214–218` | Étudier ses signaux et sa robustesse sans le brancher à un compte. |
| Donchian 20 H1, EMA 50 H4, ATR 14, SL 2 ATR, TP 3 ATR | même fichier, lignes 19–26 et 248–265 | Ne pas confondre cette stratégie avec le baseline EMA/3 bougies. Aucun « meilleur réglage » démontré. |
| Risque nominal 0,25 %, max 2 entrées/jour, limite journalière 1 %, drawdown 10 % | même fichier, lignes 27–43 | Paramètres présents, **pas recommandations universelles**, ni garantie de perte maximale. |
| Les signaux utilisent les bougies closes et un canal antérieur à la bougie du signal | même fichier, lignes 250–261 | Bonne propriété statique ; tester aussi décalages H1/H4, trous et changements d'heure. |
| Le dimensionnement arrondit le lot vers le bas et refuse sous le minimum | `mt5/experts/AtoGoldCore.mqh:56–69` | Conserver ; vérifier coûts et devises réels avant toute décision de déploiement. |
| Le moteur Python utilise un spread, un glissement et une commission constants | `quant/src/ai_trader_optimizer/backtest/engine.py:111–118,133–152` | Priorité : coûts variables et concordance bid/ask. |
| Le moteur traite les gaps et choisit le stop d'abord quand SL et TP sont touchés dans une bougie | même fichier, lignes 165–202 | Approximations explicites, mais elles ne remplacent pas une trajectoire tick réelle. |
| La robustesse d'un run permute des montants fixes et ne rejoue pas le Risk Guardian | `quant/src/ai_trader_optimizer/research/robustness.py:27–35,47–52` | Ne pas interpréter `p_breach_limit` comme une probabilité future de ruine. |
| La validation des signaux n'est pas un portefeuille exécutable | `quant/docs/KNOWN_LIMITATIONS.md:48–55` | Rejouer contraintes, sizing, positions et coûts avant de parler de rendement. |

### Résultats historiques documentés, non recalculés ici

`quant/docs/MT5_TEST_BASELINE_2026.md:26–43,71–104` indique : baseline perdant en 2026, verdict `NO_EDGE`, amélioration du filtre non démontrée, confirmation perdante sur 2025. Ce sont des **résultats consignés par le projet**, pas une nouvelle exécution indépendante de notre part.

Le même rapport constate un spread moyen d'entrée plus élevé dans son test ticks réels que dans son test OHLC. Cela motive le travail sur les coûts, **sans généraliser ce ratio à tous les courtiers ni à toutes les stratégies**.

Le README documente aussi un robot de grille avec beaucoup de trades gagnants et une perte globale majeure (`README.md:67–85`). Ce cas suffit à montrer pourquoi l'objectif « augmenter le win rate » ne doit pas être le critère central ; nous n'avons pas réaudité ses transactions dans cette mission.

## Points du nouvel EA à reproduire par des tests, pas verdicts de bug confirmé

Ces observations sont des **hypothèses de défaut / points d'audit** tirées d'une lecture statique. Ne pas les corriger sans test reproductible et revue des interactions MT5.

### A. Verrouillage de la perte journalière

**Première lecture :** `OnTick`, lignes 331–347, utilisait `g_dayStopLogged` pour ne plus entrer dans la branche après le premier dépassement ; d'où un risque à vérifier sur refus de clôture ou rebond d'équité.

**Seconde lecture : constat statique corrigé.** `OnTick:350–368` utilise maintenant `g_dayStopped` et rappelle `CloseAll("DAILY_LOSS_LIMIT")` puis retourne à chaque tick jusqu'au prochain jour serveur. La version relue traite donc le mécanisme précis qui motivait cette alerte. **Ne pas ouvrir un ticket affirmant que ce verrou manque encore.**

**Test de non-régression à conserver** : refus de clôture au premier dépassement, nouveaux ticks, rebond d'équité, nouveau signal le même jour, puis changement de jour. L'exécution de ce test n'a pas été faite dans cette recherche. Vérifier séparément un éventuel risque résiduel au changement de jour avec une position impossible à clôturer.

### B. Nouvelles cotations entre contrôle et tentative d'ouverture

La vérification du spread et de la marge se fait dans `EvaluateSignal` (269–297). `OpenPosition` relit ensuite le tick à chaque tentative (219–240), sans refaire dans cette fonction l'ensemble des contrôles de spread, marge et budget.

**Test nécessaire** : un premier refus de prix suivi d'un spread soudainement large. Attendu proposé : ne pas accepter une nouvelle tentative qui ne satisfait plus les critères initiaux. Ne pas confondre le paramètre de déviation avec une assurance absolue de prix d'exécution.

### C. Comptabilité d'un trade et fermetures partielles

`OnTradeTransaction:350–370` compte des **deals de sortie**, additionne leur profit, swap et commission, puis met à jour la série de pertes. La commission à l'entrée ou plusieurs sorties d'une même position peuvent nécessiter un rapprochement au niveau du trade complet.

**Test nécessaire** : commission prélevée à l'entrée, clôture fractionnée, retournement en netting, magic identique sur deux symboles. Vérifier que le journal et la pause après pertes correspondent à la définition choisie d'un trade.

### D. Redémarrage et contrat exact

`OnInit:83–86` accepte un préfixe `XAU`, pas une identité complète instrument/devise/contrat. `OnInit:104–113` initialise les états risque depuis l'équité courante.

**Test nécessaire avant toute future démo** : redémarrage avec positions préexistantes, conservation du pic d'équité et d'un arrêt ; refus d'un instrument XAU non USD si le robot ne sait pas le gérer. Dans le testeur, un nouveau test est une nouvelle expérience : ne pas confondre cette remise à zéro normale avec une reprise de production.

### E. Arrêt d'urgence et données figées

Le fichier d'urgence est consulté à l'arrivée des ticks, avec cadence à la minute (`OnTick:324–329`). **Test nécessaire** : absence de ticks, disconnexion et fermeture du marché. Un arrêt local ne garantit pas qu'un courtier peut ou va exécuter une clôture immédiatement.

## Attention à la documentation historique

`KNOWN_LIMITATIONS.md` contient des sections héritées de versions antérieures : certaines décrivent encore une interface presque entièrement démonstrative, alors que le README décrit des modules plus récents. Pour chaque décision technique, privilégier **le code actuel + un test reproductible**, et indiquer la version du constat.

`mt5/OPTIMIZATION_PLAN.md` réserve 2025/2026 pour certains robots tiers ; le baseline a déjà été évalué sur ces années. Cela ne rend pas tous les résultats inutilisables, mais l'équipe connaît déjà une partie de ces régimes. **Ne pas présenter 2026 comme une période globalement vierge pour toute recherche future.** La contamination dépend de ce qui a effectivement servi aux décisions.

## Ce qui n'a pas été fait

Aucun test MT5, aucune compilation d'EA, aucun ordre, aucune lecture de credentials, aucune modification du code, aucune normalisation des fichiers existants, aucun commit. Les badges de tests du README n'ont pas été réexécutés. Le dossier de recherche est un livrable de décision, pas une certification de sécurité ou de rentabilité.
