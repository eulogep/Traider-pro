# Compléments vérifiés après revue croisée

**8 novembre 2026 · recherche documentaire, simulation seulement.** Ces points complètent les rapports [science](../science/REPORT.md), [réglementation/exécution](../regulatory_execution/REPORT.md) et [communautés](../communities/REPORT.md). Les extraits effectivement récupérés figurent dans `sources/` ; le registre autonome est `ledger.json`. Les propositions ci-dessous ne sont ni une validation de stratégie ni un audit juridique d'un compte précis.

## Priorité 1 — mieux compter les coûts et le temps d'exécution

Dans un large ensemble d'anomalies actions, Novy-Marx et Velikov constatent que les coûts de transaction réduisent la rentabilité et la significativité statistique ; leur étude décrit aussi une différence entre seuil d'achat et seuil de conservation pour limiter le turnover.[2] **Transfert limité :** ce résultat n'identifie pas une inefficience XAUUSD, ne donne aucun seuil de rentabilité M1 et n'autorise pas à copier les coûts ou paramètres des actions.

**Expérience à préenregistrer :** même signal et mêmes limites de risque, comparés avec (a) coûts observés et (b) règle qui refuse les allers-retours marginaux ; mesurer rendement net, turnover, exposition, pertes extrêmes et nombre d'essais. Rejeter la modification si le gain disparaît avec Bid/Ask et commissions plausibles ou s'explique seulement par la baisse d'activité. Le filtre lui-même est une **hypothèse locale non testée**.

La documentation MT5 précise que le mode « No Delay » du testeur exécute au prix demandé sans requote et représente des conditions « idéales » ; les options de délai servent à éprouver l'effet du temps de traitement.[3] **Test :** journaliser le mode de délai de chaque run, puis comparer le même EA sous plusieurs hypothèses de délai et de rejets, sans choisir a posteriori celle qui gagne. Le délai aléatoire du testeur n'est pas automatiquement celui d'un courtier réel.

## Priorité 2 — deux tests de causalité du moteur

Un correctif LEAN documente qu'un calcul de glissement d'un ordre à l'ouverture pouvait utiliser le cours de clôture du **même jour**, indisponible au moment du fill ; la PR corrige cette dépendance dans LEAN.[4] **Ce n'est pas un défaut démontré du moteur Traider Pro.** Test de non-régression proposé : changer uniquement le futur de la bougie ou du jour, garder les données disponibles à la décision et au fill, puis exiger le même prix d'exécution. Vérifier le slippage et la conversion de devise, pas seulement le signal.

Un signalement LEAN sur des futures décrit un ordre en attente rempli sur une cotation de la séance précédente ; sa vérification de fraîcheur est comparée à l'heure de soumission plutôt qu'à celle du fill.[5] C'est un **bug rapporté sur une configuration futures** avec reproduction publiée par son auteur, non une reproduction ici et non une preuve sur XAUUSD/MT5. Test proposé : une intention soumise avant fermeture, un long intervalle sans tick, une réouverture et un ordre encore en attente ; refuser ou qualifier une cotation périmée à l'instant du fill, puis rapprocher ordre, position et journal.

## Priorité 3 — données macro et droit applicable

L'AMF annonçait en 2019 une mesure nationale durable relayant à compter du 1er août les restrictions temporaires CFD de l'ESMA, pour la commercialisation en France ou à partir de la France à des clients non professionnels.[1] Cela précise la réserve historique du [rapport réglementaire](../regulatory_execution/REPORT.md), qui citait seulement la mesure ESMA de 2018. **Ne pas en déduire** la classification du client, la juridiction du compte, le contrat négocié ou le texte consolidé applicable aujourd'hui : les confirmer auprès de l'AMF et des documents de l'entité retenue avant toute décision hors simulation.

ALFRED conserve des millésimes de séries économiques, mais indique que les observations ajoutées et révisées arrivent généralement dans la journée ouvrable qui suit leur diffusion.[6] Une valeur datée d'un jour n'est donc pas une preuve de disponibilité à la minute de l'annonce. Le contrat de données proposé dans [02](../02_DONNEES_MACRO_POINT_IN_TIME.md) reste prioritaire : date de référence, publication, réception, disponibilité et révision distinctes. **Test :** une révision et un délai d'ingestion ne changent jamais rétroactivement un signal passé.

## À écarter

Ici, « faille » veut dire biais de backtest, faiblesse de risque ou hypothèse d'inefficience **légale** à vérifier. Ne pas chercher de manipulation de carnet, d'informations confidentielles ou de vulnérabilité d'un courtier. Aucune publication de recherche ne garantit un gain ; un meilleur taux de trades gagnants peut masquer une distribution de pertes destructrice, comme le montrent les rapports locaux [mt5/RESEARCH_V02.md](../../../../mt5/RESEARCH_V02.md) et [mt5/OPTIMIZATION_PLAN.md](../../../../mt5/OPTIMIZATION_PLAN.md).

## Limites de cette revue

Les six pages retenues ont été récupérées, une citation textuelle par source est attachée au registre, et les propositions ont été séparées des faits externes. Pas d'installation, pas d'essai du testeur ni de compte, pas d'ordre, pas de validation de la législation actuelle par analyse de textes consolidés. Les études actions et les signalements LEAN ne doivent pas être transférés comme résultats expérimentaux du bot.

## Sources

[1] https://www.amf-france.org/fr/actualites-publications/communiques/communiques-de-lamf/options-binaires-et-cfd-lamf-adopte-des-mesures-dintervention-lechelle-nationale — L’AMF CFD 2019
    > "Le périmètre de cette mesure, durable, reste en tous points équivalent à celui de la mesure de l'ESMA"
[2] https://www.nber.org/papers/w20721 — Trading costs NBER
    > "In all cases transaction costs reduce the strategies’ profitability and its associated statistical significance, increasing concerns related to data snooping."
[3] https://www.metatrader5.com/en/terminal/help/algotrading/testing — MT5 Strategy Testing
    > "In this mode, all orders are executed at requested prices without requotes. The mode is used to check how an EA would perform in "ideal" conditions."
[4] https://github.com/QuantConnect/Lean/pull/9763 — LEAN pull request 9763
    > "For a daily `TradeBar`, that value is the same-day `Close`, introducing look-ahead bias into the MOO fill price."
[5] https://github.com/QuantConnect/Lean/issues/9909 — LEAN issue 9909
    > "the bar ended 2 minutes before the order was placed, so `pricesEndTimeUtc + StalePriceTimeSpan < order.Time` is false even though at the moment of the fill the bar is 10 h 40 m old"
[6] https://alfred.stlouisfed.org/help — ALFRED Help
    > "New and revised observations are added to ALFRED as soon as possible following their release- typically within one business day."
