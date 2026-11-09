# XAUUSD / Forex : réglementation, données et exécution MT5

Dossier de recherche du projet du 8 novembre 2026 — **simulation seulement**.

## 1. Conclusion et périmètre

**Aucune preuve d’alpha, de rendement futur ou de sécurité financière n’est apportée par ce dossier.** Il documente les contraintes à reproduire dans un simulateur, pas une autorisation de négocier. Aucun compte, terminal MT5 ou accès courtier n’a été utilisé ; aucune fonction d’envoi d’ordre n’a été exécutée.

Le domicile, la juridiction du compte, l’entité contractante, la classification du client et le produit effectivement proposé ne sont pas confirmés. **France/UE est une hypothèse de cadrage, non une donnée personnelle connue.** Les références FCA et CFTC éclairent des risques et pratiques au Royaume-Uni et aux États-Unis ; elles ne sont pas présentées comme du droit applicable au projet.

Les passages marqués **Proposition de conception** expriment des exigences recommandées pour le projet, non des obligations réglementaires ni des résultats déjà testés. Les sources primaires documentent le comportement annoncé des API et les constats des organismes, pas la conformité d’un courtier particulier.

## 2. Robots, fraude et protections : distinguer les niveaux

### Promesses commerciales

L’AMF a alerté le 2 mars 2023 sur des offres de robots Forex portées par des sociétés non autorisées, avec des promesses telles que « 5 % à 15 % par mois » ou « jusqu’à 400 % par an » ; ces chiffres sont des exemples de discours dénoncés, jamais des objectifs du projet.[1]

La CFTC a publié le 25 janvier 2024 une alerte sur les escroqueries utilisant l’IA, les robots et les signaux ; elle qualifie les rendements élevés ou garantis de signaux d’alerte et rappelle que l’IA ne peut prédire l’avenir.[4]

**Proposition de conception — filtre fournisseur :** refuser toute sélection fondée sur des captures de gains, un taux de réussite seul, une rémunération de parrainage ou une promesse de revenu passif ; exiger l’identité juridique exacte, la vérification indépendante des autorisations et les conditions de retrait. Ne pas considérer l’absence d’un nom sur une liste noire comme une preuve d’agrément. Ne jamais transmettre de fonds ou de secrets pour « débloquer » un robot.

### Levier et marge : repère historique, pas avis juridique actuel

Le communiqué ESMA du 1er juin 2018 décrit notamment une limite de levier de 20:1 pour l’or et les paires de devises non majeures, et de 30:1 pour les paires majeures, dans son dispositif CFD destiné aux clients de détail.[2]

Il prévoit une clôture de marge au niveau du compte à 50 % de la marge minimale requise, une protection du solde négatif au niveau du compte, des restrictions sur les incitations et un avertissement de risque standardisé.[2]

**Limite de validité importante :** ce même communiqué précise une durée initiale de trois mois ; il ne suffit donc pas à établir seul le statut exhaustif des règles nationales et européennes applicables en 2026.[2]

**Proposition de conception :** conserver séparément levier réglementaire applicable, levier réellement offert, marge initiale, marge de maintien, seuil de liquidation et budget de perte du projet. Ne pas confondre marge immobilisée et perte maximale. Ne pas déduire d’une protection du solde négatif une garantie de prix de stop ou une limite de perte par position ; faire confirmer les protections contractuelles au niveau du compte avant tout projet ultérieur hors simulation.

**À vérifier ultérieurement, sans ouverture de compte :** domicile/juridiction, entité et domaine web exacts, autorisation de fournir le service, catégorie retail/professionnel, règles nationales en vigueur, politique d’exécution et mécanismes de recours. Cette recherche n’a pas réalisé ces vérifications individuelles.

## 3. « Or » ne définit pas le contrat : spot, futures et CFD

Le chapitre 113 du règlement COMEX décrit un contrat Gold Futures portant sur cent onces troy, avec des caractéristiques de livraison, une tolérance de poids et une finesse minimale déterminées ; ce sont les spécifications de ce contrat, pas celles de tout symbole XAUUSD.[9]

La LBMA décrit ses benchmarks Gold/Silver Price comme des références pour l’or et l’argent non alloués livrés à Londres ; ce benchmark n’est donc pas une spécification de lot MT5.[10]

La FCA traite les CFD comme des dérivés complexes à risque élevé, où le levier amplifie pertes et autres coûts ; sa revue inclut aussi spread bets et rolling-spot-forex sous l’appellation collective « CFDs ».[3]

MetaQuotes distingue explicitement des modes de calcul Forex, CFD, futures et futures de bourse ; la propriété `SYMBOL_TRADE_CONTRACT_SIZE` fournit la taille du contrat du symbole.[6]

**Proposition de conception — classification obligatoire :** une chaîne `XAUUSD` ne doit pas suffire à choisir un modèle de marge, une taille de lot ou un calendrier. Stocker le produit juridique, le sous-jacent, le fournisseur de prix, l’échéance éventuelle, la devise de marge/profit, la taille de contrat et les conditions de livraison ou de règlement. Ne pas assimiler une cotation spot, un benchmark LBMA, un future COMEX et un CFD courtier. La propriété MT5 de calcul est utile au modèle, mais ne remplace pas le contrat juridique.

**Conséquence pour les expériences :** les données d’un future peuvent être une source de recherche distincte, mais leur emploi comme substitut aux prix exécutables du CFD exige une justification documentée ; ne pas transférer mécaniquement spread, volume, swaps ou résultats d’un marché vers l’autre.

## 4. Données MT5 : « ticks réels » n’est pas synonyme de reproduction parfaite

MetaQuotes indique que le mode de test sur ticks réels utilise les ticks accumulés par le courtier, issus des places de marché et fournisseurs de liquidité.[5]

Le testeur compare aussi les ticks aux barres minute : s’ils ne concordent pas, les ticks de la minute sont écartés et remplacés par des ticks générés ; s’il existe une barre minute sans ticks correspondants, le testeur génère également des ticks.[5]

La documentation indique que le spread est repris de l’historique ; lorsqu’il est inférieur ou égal à zéro, l’agent utilise le dernier spread connu au moment de la génération, et le testeur considère toujours le spread comme flottant.[5]

**Proposition de conception — preuves à conserver pour chaque test :**

- Nom exact du serveur, symbole et type de compte source, version/build du terminal et réglages du testeur.
- Intervalle demandé et réellement couvert ; provenance des ticks et barres minute ; trous, doublons, horodatages désordonnés et incohérences Bid/Ask.
- Journaux de synchronisation et anomalies de données ; ne pas annoncer « 100 % ticks réels » sur le seul nom du mode.
- Copie des spécifications instrument et coûts utilisés, avec leur date d’observation ; ne pas supposer que les conditions actuelles existaient sur tout l’historique.
- Résultats séparés pour l’historique nominal et les scénarios dégradés ; annoncer ce qui est observé, ce qui est remplacé et ce qui est simulé.

## 5. Coûts, stops et conditions du courtier

La revue FCA constate de fortes différences entre fournisseurs dans les frais overnight et leur divulgation ; elle relève aussi que certains appliquent ces frais séparément aux positions longues et courtes compensées, sans compensation des frais.[3]

MetaQuotes expose notamment `SYMBOL_SWAP_LONG`, `SYMBOL_SWAP_SHORT`, le modèle `SYMBOL_SWAP_MODE` et le jour `SYMBOL_SWAP_ROLLOVER3DAYS` ; le mode détermine les unités des valeurs de swap, qui ne doivent donc pas être supposées identiques d’un symbole à l’autre.[6]

`SYMBOL_TRADE_STOPS_LEVEL` représente une distance minimale en points pour les ordres stop, tandis que `SYMBOL_TRADE_FREEZE_LEVEL` indique une distance de gel des opérations ; leur présence justifie de traiter séparément validation initiale et possibilités de modification.[6]

Les modes d’exécution et de remplissage varient : la documentation indique notamment que `ORDER_FILLING_RETURN` n’est pas autorisé en Market Execution, et décrit les politiques applicables lorsque le prix change ou que le volume n’est pas entièrement disponible.[6]

**Proposition de conception — moteur de coûts :** modéliser Bid/Ask, commissions et minimums éventuels, financement overnight, jours de rollover, conversion de devises, volume réellement rempli, rejets et annulations. Vérifier les unités `point`, tick size, tick value et lot ; arrondir prix et volume selon la spécification du symbole, et non selon une convention universelle sur l’or.

**Proposition de conception — gaps et stops :** tester un saut de prix au-delà du stop, un spread élargi, une absence de cotation exploitable, un remplissage partiel et une impossibilité de modification dans la zone de gel. Ne pas créditer artificiellement le portefeuille d’un remplissage exactement au prix demandé. Les conditions précises de déclenchement, de slippage, de stop garanti éventuel et de priorité d’exécution restent à obtenir du courtier ; aucune garantie de stop n’a été vérifiée ici.

**Limite :** une modélisation réaliste des contraintes documentées ne reproduit pas automatiquement la liquidité ni le comportement d’un serveur particulier. Aucun coût, spread ou swap réel d’un courtier sélectionné n’est mesuré dans ce dossier.

## 6. OrderCheck, retcodes et prévention des doublons

MetaQuotes recommande `OrderCheck()` avant l’envoi : la fonction vérifie notamment les fonds et retourne des informations de marge et des erreurs de vérification.[7]

Un retour `true` de `OrderSend()` ne signifie pas que l’opération est exécutée ; la documentation demande d’examiner `retcode` et, si nécessaire, `retcode_external`, certains événements pouvant survenir après la réponse.[7]

Le suivi passe notamment par `OnTradeTransaction`, dont le gestionnaire peut être appelé plusieurs fois pour une seule requête.[7]

**Proposition de conception — uniquement avec un adaptateur simulé :**

1. Construire une intention avec identifiant stable, symbole exact, sens, volume, prix/stop, politique de remplissage et horodatage ; persister l’intention avant sa soumission au simulateur.
2. Valider spécifications, marge, données fraîches et verrous de risque ; représenter séparément le résultat du contrôle préalable et celui de l’exécution.
3. Distinguer les états `préparée`, `acceptée`, `partiellement exécutée`, `exécutée`, `rejetée`, `annulée` et `issue inconnue`.
4. Journaliser retour local, retcode serveur, retcode externe, tickets ordre/deal et volumes ; conserver le code brut avant sa traduction en catégorie. Cette recherche ne fournit pas une table exhaustive des codes numériques.
5. En cas de timeout, déconnexion ou résultat ambigu, **ne pas rejouer aveuglément la requête** : mettre en attente et réconcilier ordres, deals, positions et intentions persistées.
6. Dédupliquer les événements et tester les notifications répétées, retardées ou reçues dans un ordre inattendu ; un seul intent ne doit pas créer plusieurs expositions par défaut.
7. Sur rejet définitif, ne pas réduire arbitrairement les protections pour « faire passer » l’ordre. Sur nouvelle tentative explicitement permise par le scénario, borner les essais et revalider prix, coûts, marge et calendrier.

Il s’agit d’une architecture proposée : aucun mécanisme d’idempotence fourni par un courtier n’a été vérifié. Le magic number, le commentaire et le nom de stratégie ne sont pas acceptés ici comme preuve suffisante d’absence de doublon.

## 7. Calendrier macro et mode no-trade

Les fonctions du calendrier économique MQL5 utilisent l’heure du serveur de trading (`TimeTradeServer`) ; les horaires des structures `MqlCalendarValue` et les entrées des fonctions d’historique ne sont pas exprimés par défaut dans le fuseau local de l’utilisateur.[8]

Le calendrier permet de sélectionner les événements selon pays, devises et importance.[8]

**Proposition de conception — politique prudente à tester, non recette d’alpha :**

- Configurer une liste explicite d’événements à bloquer, par exemple décisions et conférences des banques centrales, inflation et emploi américains ; cette liste est un choix de risque, pas une prédiction d’effet sur XAUUSD.
- Paramétrer une fenêtre avant/après événement sans prétendre qu’une durée universelle serait optimale. Distinguer interdiction d’entrer et gestion des positions déjà ouvertes.
- Archiver UTC, heure serveur, décalage constaté et règle de changement d’heure ; tester les transitions saisonnières plutôt que coder un décalage fixe.
- Si calendrier absent, périmé, incohérent ou conversion temporelle incertaine, refuser les nouvelles entrées dans le scénario prudent et produire un motif explicite.
- En backtest, utiliser un calendrier et des publications disponibles au moment simulé ; ne pas injecter des révisions futures comme si elles avaient été connues en temps réel.
- Prévoir un verrou indépendant pour spread anormal, cotation périmée et incident de données : les événements non planifiés ne sont pas couverts par une simple liste d’annonces.

Aucune interface calendrier n’a été appelée depuis MT5, aucune compatibilité directe avec un testeur installé n’a été vérifiée et aucune baisse de drawdown due à ce filtre n’est démontrée.

## 8. Licences de données et conditions à archiver

La LBMA indique que les benchmarks Gold/Silver Price sont protégés et que leur utilisation commerciale, notamment pour la valorisation, le règlement ou la référence dans des contrats/instruments, requiert une licence IBA valide.[10]

Son annonce décrit aussi le déplacement des tables historiques vers un portail à partir de la semaine du 24 novembre 2025 ; il s’agit d’une annonce datée, et l’accès effectif au portail n’a pas été testé ici.[10]

**Proposition de conception — registre des droits :** pour chaque flux de ticks, historique, benchmark et calendrier, conserver fournisseur, contrat/version, mode d’accès, droits de téléchargement, conservation, usage automatisé, usage interne, redistribution et produits dérivés. Distinguer permission d’affichage d’un graphique, export de données et droit d’exploitation commerciale. Ne pas supposer que le caractère simulé, personnel ou pédagogique exonère automatiquement de toute licence. Ne pas publier de données brutes si le droit de redistribution est incertain.

**Dossier courtier à obtenir avant toute extension du périmètre :** spécifications XAUUSD et devises, calendrier des séances et fermetures, règles Bid/Ask et stops, swaps et jours multiples, commissions, limites de volume, filling modes, politique de liquidation, incidents/rejets, droits API/robots, droits sur données historiques et conservation des journaux. Aucun de ces contrats propres à un courtier n’a été obtenu dans cette recherche.

## 9. Critères d’acceptation proposés pour la simulation

Ces critères ne sont **pas encore exécutés** ; ils constituent le travail à transmettre au développement.

| Scénario à tester | Résultat attendu | Justification documentaire |
|---|---|---|
| Tick manquant ou incompatible avec une barre minute | Remplacement/anomalie identifié, provenance non masquée | Mode ticks réels MT5.[5] |
| Variation de spread et rollover | Coût explicite et traçable, pas de spread universel ni swap nul implicite | Testeur, propriétés et revue FCA.[5][6][3] |
| Stop trop proche ou zone de gel | Rejet/modification impossible représenté sans contourner la protection | Propriétés stops/freeze.[6] |
| Volume partiel ou politique incompatible | Traitement du reliquat conforme à la politique simulée | Modes de remplissage.[6] |
| Réponse positive sans deal confirmé | Pas de position fictive créée par le seul booléen | Sémantique OrderSend.[7] |
| Timeout puis événement répété | Réconciliation et absence de double exposition | Architecture proposée à partir du modèle événementiel.[7] |
| Heure serveur différente de l’heure locale | Fenêtre no-trade évaluée dans le bon référentiel | Calendrier MQL5.[8] |
| Licence ou contrat manquant | Source bloquée pour l’usage non autorisé ; aucune redistribution implicite | Exemple de licence benchmark LBMA.[10] |

## 10. Traçabilité, limites et reproduction

Le registre local `ledger.json` contient uniquement les dix sources retenues ; les citations sont propres à ce sous-dossier et ne doivent pas être fusionnées par simple renumérotation avec celles d’un autre agent. Les recherches brutes et tentatives d’extraction, y compris les échecs et pages finalement écartées, sont conservées dans `searches*.json` et `extractions/`.

Le fournisseur de recherche configuré a signalé l’absence de son SDK ; les résultats ont été servis par des mécanismes de repli. Certaines extractions étaient partielles ou vides. Les pages FCA, CME et LBMA non exploitables ont été remplacées par d’autres pages primaires ; la documentation du testeur a été récupérée directement en HTML, puis convertie en texte pour disposer des paragraphes manquants. Les extraits PDF ne sont pas des copies complètes des règlements : seules les propositions effectivement présentes sont exploitées.

`evidence_quotes.json` conserve les passages exacts, et `attach_evidence.py` les attache au registre avec le contrôle de présence dans leur fichier source. `sources_manifest.json` relie identifiants, URLs et fichiers de preuve. Le bloc Sources ci-dessous est généré par le script de citation, non saisi à la main.

Commandes de reproduction depuis ce dossier :

```bash
S=/Users/eulogemabiala/.hermes/skills/research/grounded-citations/scripts/sources.py
python3 attach_evidence.py
python3 "$S" --ledger ./ledger.json render --style evidence --replace-in REPORT.md
python3 "$S" --ledger ./ledger.json verify REPORT.md --evidence --strict
```

Le contrôle de citations vérifie les identifiants, URLs et présence des preuves ; il ne remplace ni une validation juridique actuelle, ni un audit des données, ni des tests d’exécution. Aucune estimation de performance n’a été produite.

## Sources

[1] https://www.amf-france.org/fr/actualites-publications/communiques/communiques-de-lamf/lamf-met-en-garde-le-public-sur-des-offres-frauduleuses-dinvestissement-par-le-biais-de-robots-de — L'AMF met en garde le public sur des offres frauduleuses d’investissement par le biais de robots de trading | AMF
    > "Plusieurs offres à l’argumentaire très semblable font miroiter des taux de rendement irréalistes (« 5 % à 15 % par mois », « jusqu’à 400 % par an ») obtenus grâce à un « robot de trading automatique » qui nécessite la souscription d’une licence, mensuelle ou annuelle, pouvant atteindre plusieurs centaines ou milliers d’euros."
    > "L’AMF rappelle que seules les sociétés agréées comme prestataires de services d’investissement en Europe sont autorisées à proposer des services de courtage tels que le trading, automatisé ou non, sur le Forex."
[2] https://www.esma.europa.eu/press-news/esma-news/esma-adopts-final-product-intervention-measures-cfds-and-binary-options — ESMA adopts final product intervention measures on CFDs and binary options
    > "·         20:1 for non-major currency pairs, gold and major indices;"
    > "2.    A margin close out rule on a per account basis. This will standardise the percentage of margin (at 50% of minimum required margin) at which providers are required to close out one or more retail client’s open CFDs;"
    > "3.    Negative balance protection on a per account basis. This will provide an overall guaranteed limit on retail client losses;"
    > "ESMA has adopted these measures in the official languages of the EU and they will remain in force for a period of three months from the date of application."
[3] https://fca.org.uk/publications/multi-firm-reviews/contracts-difference-providers-provision-price-and-value — Multi-firm review of contracts for difference providers’ provision of price and value
    > "We saw wide variations in the effective interest rates paid by retail clients on overnight funding charges by different firms. Firms did not provide adequate justification for these variations. We also saw firms not fully disclosing these charges and the impact they could have on a CFD’s overall performance, [PRIN 2A.5.3R, PRIN 2A.5.7G](https://handbook.fca.org.uk/handbook/prin2a/prin2as5?timeline=true)."
    > "Firms were applying overnight funding charges separately on each client position, with no offset allowed where retail clients hold long (buy) and short (sell) positions in the same CFD. This can result in clients’ matched positions potentially incurring significant ongoing charges, [PRIN 2A.9](https://handbook.fca.org.uk/handbook/prin2a/prin2as9?timeline=true)."
    > "- Consumers already active in, or considering trading, CFDs. These complex derivatives are considered high-risk investments due to the potential for the leverage they provide, magnifying both trading losses and other costs."
[4] https://cftc.gov/PressRoom/PressReleases/8854-24 — CFTC Customer Advisory Cautions the Public to Beware of Artificial Intelligence Scams | CFTC
    > "With the growth of the use of AI in everyday life, scammers are making claims that it can generate huge returns using bots, trade signal algorithms, crypto-asset arbitrage algorithms, and other AI-assisted technology. The prevalence of social media platforms and “influencers” makes it even easier for fraudsters to spread false information. The advisory warns investors that claims of high or guaranteed returns are red flags of fraud and that strangers promoting these claims online should be ignored."
    > "The advisory helps investors identify and avoid potential scams, including a reminder that AI technology cannot predict the future. It also lists four important items investors may consider, including researching the background of a company or trader, before trusting their money to trading bots or trade-signal providers."
[5] https://www.mql5.com/en/docs/runtime/testing — Testing Trading Strategies - MQL5 programs - MQL5 Reference
    > "The price difference between the Bid and the Ask prices is called the spread. During testing, the spread is not modeled but is taken from historical data. If the spread is less than or equal to zero in the historical data, then the last known (at the moment of generation) spread is used by testing agent."
    > "The tester compares the tick data to the minute bar parameters: a tick should not exceed the bar's High/Low levels, also initial and final ticks should coincide with the bar's Open/Close prices. The volume is compared as well. If a mismatch is detected, all ticks corresponding to this minute bar are discarded. Generated ticks are used instead (like in the "Every tick" mode)."
    > "If a symbol history has a minute bar with no tick data for it, the tester generates ticks in the "Every tick" mode. This allows plotting a correct chart in the tester in case a broker's tick data is insufficient."
    > "Testing and optimization on real ticks are as close to real conditions as possible. Instead of generated ticks based on minute data, it is possible to use real ticks accumulated by a broker. These are ticks from exchanges and liquidity providers."
[6] https://www.mql5.com/en/docs/constants/environment_state/marketinfoconstants — Documentation on MQL5: Symbol Properties / Constants, Enumerations and Structures
    > "| SYMBOL_TRADE_STOPS_LEVEL | Minimal indention in points from the current close price to place Stop orders | int |"
    > "| SYMBOL_TRADE_FREEZE_LEVEL | Distance to freeze trade operations in points | int |"
    > "| SYMBOL_TRADE_CONTRACT_SIZE | Trade contract size | double |"
    > "| SYMBOL_SWAP_ROLLOVER3DAYS | The day of week to charge 3-day swap rollover | [ENUM_DAY_OF_WEEK](/en/docs/constants/environment_state/marketinfoconstants#enum_day_of_week) |"
    > "Methods of swap calculation at position transfer are specified in enumeration ENUM_SYMBOL_SWAP_MODE. The method of swap calculation determines the units of measure of the [SYMBOL_SWAP_LONG](/en/docs/constants/environment_state/marketinfoconstants#enum_symbol_info_double) and [SYMBOL_SWAP_SHORT](/en/docs/constants/environment_state/marketinfoconstants#enum_symbol_info_double) parameters. For example, if swaps are charged in the client deposit currency, then the values of those parameters are specified as an amount of money in the client deposit currency."
    > "While sending a trade request for execution at the current time (time in force), we should keep in mind that financial markets provide no guarantee that the entire requested volume is available for a certain financial instrument at the desired price. Therefore, trading operations in real time are regulated using the price and volume execution modes. The modes, or execution policies, define the rules for cases when the price has changed or the requested volume cannot be completely fulfilled at the moment."
    > "| Return | No identifier | | In case of partial filling, a market or limit order with remaining volume is not canceled but processed further. When sending an order, the [ORDER_FILLING_RETURN](/en/docs/constants/tradingconstants/orderproperties#enum_order_type_filling) filling type should be specified for this policy. Return orders are not allowed in the Market Execution mode (market execution — SYMBOL_TRADE_EXECUTION_MARKET). |"
[7] https://www.mql5.com/en/docs/trading/ordersend — Documentation on MQL5: OrderSend / Trade Functions
    > "In case of a successful basic check of structures (index checking) returns true. However, this is not a sign of successful execution of a trade operation. For a more detailed description of the function execution result, analyze the fields of result structure."
    > "It is recommended to check the request before sending it to a trade server. To check requests, use the [OrderCheck()](/en/docs/trading/ordercheck) function. It checks if there are enough funds to execute the trade operation, and returns many useful parameters in the [results of trade request checking](/en/docs/constants/structures/mqltradecheckresult):"
    > "When sending a market order (MqlTradeRequest.action=[TRADE_ACTION_DEAL](/en/docs/constants/tradingconstants/enum_trade_request_actions)), the successful result of the OrderSend() function does not mean that the order has been executed (appropriate trades have been performed). In this case, 'true' means only that the order has been successfully placed in the trading system for further execution. The trade server can fill in the deal or order field values in the returned [result structure](/en/docs/constants/structures/mqltraderesult), if it is aware of these data when forming a response to an OrderSend() call. Generally, event(s) of executing trades corresponding to an order may happen after sending a response to the OrderSend() call. Therefore, for any type of a trade request, when receiving the OrderSend() execution result, we should first check the retcode trade server response code and the retcode_external external system response code (if necessary) available in the obtained [result structure](/en/docs/constants/structures/mqltraderesult)."
    > "The result of executing the trade request on a server sent by OrderSend() function can be tracked by [OnTradeTransaction](/en/docs/event_handlers/ontradetransaction) handler. It should be noted that OnTradeTransaction handler will be called several times when executing one trade request."
[8] https://www.mql5.com/en/docs/calendar — Economic Calendar - MQL5 Reference
    > "All functions for working with the economic calendar use the trade server time (TimeTradeServer). This means that the time in the MqlCalendarValue structure and the time inputs in the CalendarValueHistoryByEvent/ CalendarValueHistory functions are set in a trade server timezone, rather than a user's local time."
[9] https://www.cmegroup.com/content/dam/cmegroup/rulebook/COMEX/1a/113.pdf — Chapter 113 Gold Futures
    > "113101. CONTRACT SPECIFICATIONS The contract for delivery on futures contracts shall be one hundred (100) troy ounces of gold with a weight tolerance of 5% either higher or lower. Gold delivered under this contract shall assay to a minimum of 995 fineness and must be a brand approved by the Exchange."
[10] https://lbma.org.uk/articles/lbma-benchmark-prices-data-tables-are-moving — LBMA Benchmark Prices Data Tables Are Moving | LBMA
    > "The LBMA Gold and Silver Price benchmarks are the global benchmark prices for unallocated gold and silver delivered in London, and are administered by [ICE Benchmark Administration Limited (IBA)](https://www.ice.com/IBA "https://www.ice.com/iba") ."
    > "The LBMA Gold and Silver Prices are intellectual property and are protected by applicable laws. Any use of the benchmark for commercial purposes including pricing, valuation, settlement, references in contracts or financial instruments requires a valid licence from IBA. For more information, please contact IBA's licensing team at [iba-licensing@ice.com](mailto:iba-licensing@ice.com) ."
