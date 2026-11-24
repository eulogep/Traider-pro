# Armand V5.2 — questions à Thybor et données à nous transmettre

Thybor, pour savoir si notre reproduction de ta stratégie est fidèle, nous avons besoin de deux choses : tes réponses à dix questions sur des points que le PDF ne précise pas, et l'historique réel de ton agent. **Ne nous envoie jamais d'identifiant, de mot de passe ni de clé API** : un fichier exporté suffit.

## 1. Dix questions sur le PDF
Pour chaque question, indique la réponse qui correspond à ce que fait réellement ton agent, ou décris-le avec tes mots.

| # | Question | Ce que nous avons supposé |
|---|---|---|
| A1 | **win_hi, win_lo, after_hi, after_lo** : que désignent-ils exactement ? | win_hi / win_lo = plus haut et plus bas des 16 dernières bougies de 15 min ; after_hi = plus haut **après** la bougie du plus bas (bougie comprise) ; after_lo = plus bas après la bougie du plus haut |
| A2 | **Biais H4** « net / range » des 8 dernières bougies de 4 h : net = dernière clôture − première **ouverture** ou − première **clôture** ? Range = plus haut − plus bas, ou écart entre clôtures ? | net = dernière clôture − première ouverture ; range = plus haut − plus bas |
| A3 | **Fenêtre M15** « (haut − bas) / prix » : quel prix au dénominateur ? | le dernier prix au moment du contrôle |
| A4 | Si le biais H4 est neutre **et** le momentum M15 exactement nul : que fait l'agent ? | rien |
| A5 | **Seuil de 0,1 %** pour déplacer un ordre au repos : comparé au nouveau POI brut ou au nouveau prix limite ? (Comparé au POI brut, un ordre long serait déplacé à chaque contrôle, sans fin.) | au nouveau prix limite |
| A6 | Quand dis-tu que **la thèse est cassée** ou que **la structure** est invalidée ? | range M15 < 0,4 %, ou sens inversé, ou POI du mauvais côté du prix, ou prix au-delà du plus bas (long) / plus haut (short) de la fenêtre |
| A7 | À partir de quelle distance le **prix est-il trop loin** de l'ordre ? | 3 % |
| A8 | Comment mesures-tu la **dégradation du ratio rendement/risque**, alors que le stop et les objectifs sont fixes en % de ROI ? | ratio net de coûts estimés sous 1,5 (dans la pratique, il ne bloque jamais) |
| A9 | Capital de calcul : **solde** ou **équité** ? Les transferts depuis le spot ou le forex sont-ils automatiques ? | solde ; aucun transfert |
| A10 | Le **break-even** est-il déplacé par l'agent lors d'un contrôle de 10 min, ou par un ordre posé sur la plateforme qui se déclenche tout seul ? Quand le stop et un objectif sont touchés dans la même minute, lequel passe ? | déclenché dès que le prix l'atteint ; le stop passe en premier |

**Trois questions de plus :**
- **Plateforme.** Le PDF parle du connecteur **MoonX**. Sur quelle bourse ou quel courtier les ordres partent-ils vraiment, et les cours de quelle source l'agent lit-il ?
- **Notifications.** Le PDF ne prévoit des notifications **que pour les gains**. Les résultats que tu as vus jusqu'ici comprenaient-ils aussi les pertes ?
- **Version.** Quels paramètres ont réellement tourné (levier, marge, liste des instruments), depuis quelle date, et ont-ils changé en cours de route ?

## 2. Données dont nous avons besoin
Un **export de l'historique des trades de l'agent**, depuis son démarrage, au format CSV ou Excel, tel que la plateforme le produit (« Trade history », « Closed P&L », « Position history » ou équivalent). Il nous faut, pour chaque trade :
- les dates et heures d'ouverture et de clôture, en précisant le fuseau ;
- l'instrument ;
- le sens (long ou short) ;
- les prix d'entrée et de sortie ;
- la quantité (ou le volume) ;
- les frais, et le funding s'il apparaît à part ;
- le résultat (gain ou perte), en précisant s'il est net ou brut ;
- le levier et la marge, si la plateforme les donne.

Si possible, joins aussi :
- l'historique des clôtures partielles (TP à 50 %) ;
- les ordres annulés ;
- le journal de l'agent, s'il en tient un ;
- le solde au départ et aujourd'hui.

**Comment exporter :** depuis la plateforme, rubrique historique des positions ou des trades, puis « Exporter » ou « Download CSV ». Envoie le fichier tel quel ; nous ne le publions pas, nous ne l'ajoutons pas au dépôt, nous ne le partageons pas.

## 3. Ce que nous ferons de ces données
L'outil `quant/scripts/armand_import_thybor.py` lit le fichier (sans connexion ni identifiant), reconnaît ses colonnes et rapproche chacun de tes trades d'un trade de notre reproduction : même instrument, même sens, ouverture à moins de 15 minutes. Il en sort :
- **le taux de rapprochement**, c'est-à-dire la part de tes trades que notre reproduction retrouve ;
- **les écarts de prix d'entrée et de sortie** ;
- **la part de trades de même signe de résultat** (gagnant chez toi, gagnant chez nous) ;
- **la liste des trades trouvés d'un seul côté.**

Un taux élevé avec des prix proches confirmera notre lecture du PDF. Un taux faible montrera, grâce à tes réponses ci-dessus, quelle règle nous avons mal comprise. Dans les deux cas, nous rejouerons ensuite la stratégie avec tes réponses, comme une **nouvelle version**, sans effacer les résultats actuels.
