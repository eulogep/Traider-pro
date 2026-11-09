# Communautés trading algorithmique / Forex : pistes utiles, preuves limitées

**Recherche du 8 novembre 2026 — aucune opération de trading, connexion, installation ou API payante.**

## Conclusion opérationnelle

Les discussions les plus utiles ne donnent pas une recette de rendement : elles fournissent des cas de panne à transformer en tests. Sur Reddit, un problème d'abord attribué au marché se termine par une déclaration de correction du code ; sur MQL5, le passage des ticks générés aux ticks réels inverse le signe du résultat déclaré ; sur ForexFactory, une grille présentée comme diversifiée est ensuite associée à des comptes en difficulté par son auteur.[3][4][10]

**Décision proposée : priorité à l'audit du simulateur, des données et du risque, pas à l'achat d'un nouvel indicateur.** Aucune rentabilité de stratégie ou de vendeur n'a été établie par cette enquête. Les témoignages ne sont pas des historiques de transactions audités.

## Périmètre et qualité de lecture

Le corpus exploité comprend **9 pages textuelles lues**, réparties entre **4 discussions communautaires et 5 documentations primaires**. Le décompte provient de `manifest.json` : les extractions partielles ne sont pas comptées comme articles entièrement lus. « Lu » signifie tout le texte récupéré de cette page, et non certification de tous les commentaires chargés dynamiquement, des images, des fichiers joints ou des liens externes.

| Plateforme | Tenté | Lu et retenu | Bloqué, partiel ou limite |
|---|---|---|---|
| Reddit r/algotrading | Deux fils publics après recherche | « Live vs demo », texte du fil et réponses extraits.[3] | Premier fil sur le slippage réduit à une coquille ; navigateur de secours indisponible. Pas de généralisation au subreddit. |
| MQL5 forums | Fil 462504 | Message initial et deux réponses récupérés via HTML public.[4] | L'extracteur ne donnait d'abord que le message initial ; lecture complète récupérée sans authentification. Images de performances non auditées. |
| QuantConnect forum | Discussion 14753 | Plainte, hypothèses intermédiaires, réponse de Louis Szeto et retour de l'auteur.[7] | Les commentaires ne constituent pas à eux seuls un test du moteur actuel. |
| GitHub QuantConnect/Lean | Issue 6966 liée depuis le forum | Aucune | Échec d'extraction puis boucle de redirection de l'API publique ; contenu et état actuel inconnus. |
| ForexFactory | Fil « Follow a real trading strategy… » | Texte de discussion extrait en entier.[10] | Attribution fine et dates moins bien préservées ; compte Myfxbook lié non audité. |
| TradingView public | Aide sur le repainting | Documentation de l'éditeur.[13] | Pas de script communautaire audité, pas d'avis de vendeurs collectés. X non tenté : choix de l'alternative TradingView. |
| MetaTrader 5 | Aide sur ticks réels/générés | Documentation technique.[16] | Comportement documenté, pas validation d'un courtier ou d'un EA particulier. |
| QuantConnect documentation | Réconciliation et paramètres | Deux pages intégrales retenues.[17][21] | Variante sans `www` des paramètres tronquée, remplacée par la page complète avec `www`. |
| OANDA | Aide sur spreads ; article FTMO/OANDA en complément | Une page d'aide complète.[19] | Article FTMO/OANDA tronqué, exclu des citations de fond ; pas de tarifs swap/rollover vérifiés. |

Les recherches et leurs snippets sont conservés dans `discovery*.json` uniquement pour la traçabilité. Les citations de fond reposent sur les pages archivées, jamais sur les seuls snippets.

## Constats recoupés

### 1. Backtest contre live : ne pas choisir une cause avant d'avoir les journaux

Dans « Live vs demo », des intervenants évoquent slippage, look-ahead, surapprentissage et problèmes d'infrastructure ; l'auteur précise finalement que le calcul de son algo plaçait les ordres aux mauvais endroits et annonce une correction, tout en gardant le slippage à traiter.[3] C'est une **anecdote de diagnostic**, sans code ni reproduction indépendante, pas une mesure de la fréquence des causes.

QuantConnect documente séparément les erreurs de modèles de frais/fills, les ordres limites qui peuvent ne pas être exécutés en réel, les problèmes de redémarrage sans état et l'absence de modélisation de l'impact de marché dans le fonctionnement décrit.[17] Cela recoupe les **mécanismes possibles**, pas la cause de chaque cas Reddit.

**Proposition de test :** créer une trace événementielle unique : données effectivement disponibles, signal, intention d'ordre, identifiant, accusé, exécution, position et état après redémarrage. Rejouer les mêmes entrées et rechercher la première divergence, plutôt que comparer seulement les courbes de capital. Tester en simulation déconnexion, ordre rejeté et redémarrage ; aucun passage au réel n'est demandé ici.

### 2. « Every tick » n'est pas « tous les vrais ticks »

Le message MQL5 rapporte un backtest positif en « Every Tick » et négatif en « Every Tick Based on Real Ticks » ; la réponse sur le spread est explicitement une hypothèse (« Could be »), pas une démonstration du cas.[4]

La documentation MetaTrader confirme une différence concrète : le spread peut changer à l'intérieur d'une minute avec les ticks réels, alors que les ticks générés utilisent le spread fixé pour la barre minute.[16] Elle précise aussi que des ticks sont générés lorsqu'une barre minute existe sans ticks correspondants : choisir le mode « real ticks » ne dispense donc pas d'auditer la couverture des données.[16]

**Proposition de test :** comparer les deux modes avec code, paramètres, symbole, dates et source courtier identiques ; exporter chaque entrée/sortie avec Bid/Ask et marquer les trous de ticks. Une inversion du résultat doit suspendre la validation de la stratégie jusqu'à explication. Ne pas conserver le mode qui produit simplement le meilleur graphique.

### 3. Spread, rollover et coûts : scénario à mesurer, pas constante universelle

OANDA décrit des spreads dynamiques susceptibles de s'élargir après annonces, aux ouvertures/fermetures et en période d'incertitude ; l'écartement Bid/Ask peut lui-même déclencher des stops et prises de profit.[19] QuantConnect indique que ses modèles ne reproduisent pas forcément les frais et fills réels.[17]

**Proposition de test :** produire une frontière de performance nette par hypothèse de spread, commission, glissement et délai ; ventiler par instrument et session. Définir à l'avance un scénario défavorable et comparer à un scénario central, sans régler les coûts pour sauver le résultat. Autour du rollover du courtier visé, collecter des cotations horodatées et distinguer élargissement du spread et financement overnight.

**Limite :** ce dossier ne chiffre aucun spread de rollover ni swap, ne vérifie pas l'horaire contractuel d'un courtier cible et n'établit pas que le rollover explique le cas MQL5. L'article spécifiquement consacré au rollover ayant été récupéré partiellement, il est exclu des preuves retenues.

### 4. Survivorship : lire la résolution du fil, pas seulement son titre

Le titre QuantConnect affirme que les titres radiés sont absents ; dans le même fil, Louis Szeto répond que LEAN inclut les titres anciennement radiés, puis l'auteur rapporte avoir obtenu leur inclusion en retirant le filtre « has fundamental data ».[7] Un problème distinct de splits est ensuite évoqué et une réponse indique une reproduction avec renvoi vers une issue GitHub.[7]

**Interprétation limitée :** ce fil ne prouve ni que « QuantConnect a toujours un biais de survivance », ni que tous les filtres fondamentaux sont sûrs aujourd'hui. La documentation primaire spécifique de couverture point-in-time n'a pas été auditée ici et l'issue liée n'a pas pu être lue.

**Proposition de test :** figer un petit univers historique contenant des sociétés radiées, comparer les membres par date avec et sans filtre fondamental, et conserver les raisons d'exclusion. Pour Forex, ne pas transposer mécaniquement les radiations d'actions : auditer plutôt la sélection a posteriori des paires, courtiers et périodes retenues. Ce dernier point est une proposition méthodologique, pas un résultat mesuré sur les forums.

### 5. Look-ahead et overfit : le moteur ne protège pas de toute fuite

QuantConnect avertit que des données personnalisées peuvent être datées à minuit alors qu'elles n'étaient réellement disponibles que plusieurs jours après, et que sa frontière temporelle ne supprime pas tout risque de look-ahead.[17] Sa documentation des paramètres relie le surapprentissage au nombre de paramètres et à la sensibilité aux petites variations ; elle recommande une séparation temporelle optimisation/test ou une optimisation walk-forward.[21]

**Propositions de tests :** vérifier `available_at <= decision_time` pour chaque entrée ; calculer les signaux sans accès aux observations futures ; geler un segment final hors échantillon ; conserver toutes les variantes essayées et comparer un voisinage de paramètres. Tout réglage après consultation du segment final doit être déclaré comme une nouvelle itération de recherche, pas comme une confirmation indépendante.

Le walk-forward est ici une discipline de validation, **pas une garantie de rendement**. Aucun taux de réussite de cette méthode n'a été mesuré dans l'enquête.

### 6. Repainting : une belle flèche historique peut ne pas avoir été disponible

TradingView explique que les barres historiques OHLC ne conservent pas tout le trajet intrabar et que certains scripts changent après rechargement ; l'aide distingue aussi le tracé décalé vers le passé et l'utilisation involontaire de données futures via `request.security`.[13]

**Proposition de test :** enregistrer les valeurs et alertes au moment où elles apparaissent, puis comparer au résultat recalculé après clôture et rechargement. Vérifier séparément le multi-timeframe, les décalages graphiques et les conditions de confirmation. L'acceptation doit porter sur le signal réellement disponible à l'instant de décision, pas sur son apparence finale. Il ne faut pas qualifier tout repainting de fraude : la documentation décrit notamment des différences inhérentes entre historique et temps réel.[13]

### 7. Grids/martingales : les gains clôturés ne suffisent pas

Sur ForexFactory, l'idée consiste à prendre les profits tout en conservant les positions perdantes ; le même fil contient une affirmation de rendements historiques élevés et, plus loin, le témoignage de l'auteur sur un compte appelé en marge et d'autres en très fort drawdown.[10] Ces déclarations contradictoires dans leur tonalité sont un **signal pour auditer le risque**, pas des résultats vérifiés ; elles ne prouvent pas que toute grille suit exactement la même trajectoire.

**Proposition de test :** évaluer l'equity incluant les pertes flottantes, la marge disponible, l'exposition cumulée par devise et les positions encore ouvertes en fin de fenêtre. Simuler des tendances prolongées, des gaps, des coûts de portage et des mouvements défavorables simultanés. Refuser une présentation limitée au taux de gains ou au solde des trades clôturés. Aucun seuil sûr de multiplicateur ou de nombre de paires n'est établi ici.

### 8. Sélection des vendeurs et des succès publiés

Le fil ForexFactory illustre que des affirmations de profit et un lien vers un compte peuvent côtoyer des pertes rapportées sans fournir ici une validation reproductible.[10] La sensibilité des paramètres et l'optimisation sur l'historique sont documentées par QuantConnect, mais cela ne démontre aucune tromperie d'un vendeur particulier.[21]

**Grille d'audit proposée pour un vendeur :** demander l'historique complet incluant comptes fermés, variantes abandonnées, pertes flottantes, dépôts/retraits, changements de paramètres et coûts ; vérifier la période véritablement hors échantillon. Sans dénominateur — combien de robots, comptes ou réglages ont été essayés — classer le résultat comme sélection non auditable. Aucun vendeur n'a été audité et aucune prévalence du biais de sélection n'est estimée.

## Fausses astuces à rejeter comme preuves

| Raccourci | Pourquoi le rejeter | Remplacement testable |
|---|---|---|
| « Le même flux de prix garantit le même résultat démo/live » | Les fills et l'état de l'algorithme peuvent diverger.[3][17] | Réconciliation événement par événement. |
| « Un backtest real ticks prouve le live » | Couverture imparfaite possible et différences d'exécution documentées.[16][17] | Audit de couverture, modèle de fills et scénarios de coûts. |
| « Plus de paires sauve une martingale » | L'espoir de diversification du fil n'est pas une démonstration de solvabilité.[10] | Stress d'exposition et de marge simultanées. |
| « Optimiser jusqu'à obtenir un beau résultat valide le modèle » | Paramètres fragiles et réutilisation de l'échantillon sont précisément des risques documentés.[21] | Journal de toutes les variantes et validation temporelle gelée. |
| « Les flèches historiques prouvent les alertes live » | Historique et temps réel peuvent différer et les tracés peuvent être décalés.[13] | Archive des alertes avec horodatage et comparaison après rechargement. |
| « Votes, témoignages ou capture de gains suffisent » | Dans ce corpus, les déclarations restent non auditées et les diagnostics évoluent au fil des réponses.[3][10] | Données de transactions, protocole et reproduction indépendante. |

## Limites et traçabilité

Échantillon raisonné anglophone, non représentatif : ni sondage des communautés, ni mesure de la fréquence des bugs, ni classement des plateformes. Les fils historiques servent à formuler des tests ; ils ne décrivent pas nécessairement les versions actuelles. Les documentations sont primaires pour le comportement annoncé par leur éditeur, mais ne constituent pas une validation indépendante de performance.

Aucun EA, script Pine, compte, broker, rendement, capture graphique ou historique Myfxbook n'a été testé. Les propositions ci-dessus restent **à implémenter et à exécuter** ; ce livrable est une recherche documentaire, pas un backtest. La partie survie/grille et la sélection des vendeurs ne disposent pas ici d'une corroboration statistique primaire ; elles sont présentées comme observations rapportées et exigences d'audit.

Archives : `page-*.json` conserve les résultats bruts, `page-*.md` les textes, `mql5-full.txt` le forum récupéré en HTML public, `fallback-*.json` les tentatives directes. `manifest.json` distingue intégral/partiel/échec. `evidence-selections.json` conserve les extraits sélectionnés ; `ledger.json` possède ses propres identifiants, à ne pas fusionner naïvement avec ceux d'un autre sous-dossier.

Les citations et leurs extraits ci-dessous sont générés avec `sources.py`. La vérification `verify REPORT.md --evidence` contrôle la présence des preuves textuelles ; elle ne certifie pas la vérité des témoignages.

## Sources

[3] https://reddit.com/r/algotrading/comments/1h9xiyy/live_vs_demo — Live vs demo
    > "Fixed! The algo had a weird calculation method that made it bug out and place trades in all the wrong places. Now we just need to address slippage."
    > "power loss, internet connection loss for brief few seconds, software related issues, strategy enters or exit position but your live position remains unchanged, aka position mismatch, needing your manual input to resync."
[4] https://www.mql5.com/en/forum/462504 — Different Results between "Every Tick" and "Every Tick Based on Real Ticks"
    > "Could be because of the difference in spread between those tests . Real ticks mode might have larger spread ."
    > ""Every Tick" modelling was in profit and "Every Tick Based on Real Ticks" was in loss !"
[7] https://www.quantconnect.com/forum/discussion/14753/backtests-don-039-t-include-delisted-stocks — Backtests don\'t include delisted stocks
    > "LEAN will include past-delisted securities in universe selection, while removing the securities and liquidating your positions of them when they got delisted, so there is no survivorship bias, nor bug in this issue."
    > "We were able to get it to trade delisted securities by exluding “has fundamental data” from our course screener."
    > "Thank you for reporting this issue, we are able to reproduce this issue."
[10] https://forexfactory.com/thread/1128459-follow-a-real-trading-strategy-or-is-it — Follow a real trading strategy or is it just time wasting?
    > "You keep take profit of the trades that go in your direction and keep the loossing positions open so when the market pull back and you get positive in your equity, you close all and start the cycle again."
    > "Let me just update this idea with telling you I have got one of my high risk account margincalled last week. And now at this moment two of my medium risk accounts is in 88% drawdown."
    > "10 years backtests show yearly 30-60% profits. this year was 35%."
[13] https://tradingview.com/support/solutions/43000478429-script-or-strategy-gives-different-results-after-refreshing-the-page-repainting — Script or strategy gives different results after refreshing the page (repainting)
    > "Historical data does not include records of intra-bar movements of price; only open, high, low and close (OHLC)."
    > "Other types of behavior, correctly or incorrectly referred to as repainting, include plotting with a negative offset on past bars and using otherwise unavailable future information received through misunderstood calls to the request.security function."
[16] https://www.metatrader5.com/en/terminal/help/algotrading/tick_generation — Real and Generated Ticks - Algorithmic Trading, Trading Robots - MetaTrader 5 Help
    > "When testing on real ticks, a spread may change within a minute bar, whereas when generating ticks within a minute, a spread fixed in the appropriate bar is used."
    > "If a symbol history has a minute bar with no tick data for it, the tester generates ticks in the "Every tick" mode."
[17] https://quantconnect.com/docs/v2/writing-algorithms/live-trading/reconciliation — Reconciliation - Documentation QuantConnect.com
    > "We don't currently model market impact."
    > "Custom data is often timestamped to midnight, but the data point may not be available in reality until several days after that point."
    > "In live trading, your brokerage may fill the same limit order at a different price or fail to fill the order, depending on the position of your order in their order book."
    > "If you stop and redeploy your live trading algorithm, it needs to restart in a stateful way or else deviations can occur between backtesting and live trading."
[19] https://help.oanda.com/us/en/faqs/market-conditions-spreads-impact.htm — Impact of market conditions on spreads 
    > "Rate volatility and changes in global market liquidity can result in large spread increases in the market following news announcements, around market openings and closings, and during times of uncertainty."
    > "Since take profit and stop loss orders are triggered on the bid and ask prices, a higher spread that pushes the bid and ask prices further apart from each other, could trigger and execute your take profit and stop loss orders."
[21] https://www.quantconnect.com/docs/v2/writing-algorithms/optimization/parameters — Parameters - Documentation QuantConnect.com
    > "Overfitting can occur in your trading algorithms if you have many parameters or select parameters values that worked very well in the past but are sensitive to small changes in their values."
    > "To avoid issues with look-ahead bias, optimize on older historical data and test the optimal parameter values on recent historical data. Alternatively, apply walk forward optimization to optimize the parameters on smaller batches of history."
