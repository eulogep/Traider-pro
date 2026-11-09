# Backlog proposé et passation à Codex

## Périmètre

Recherche terminée lorsqu'un dossier sourcé et vérifié est livré. **Ce backlog n'est pas implémenté.** Il ne donne pas l'autorisation d'activer un compte, d'exécuter un EA tiers, de changer le protocole statistique existant ou de modifier les verrous du dépôt.

Lire d'abord `README.md`, `01_ETAT_DU_PROJET.md`, puis `03_PROTOCOLE_VALIDATION.md`. Les constats de code sont datés ; un fichier EA a été modifié en parallèle. Refaire la découverte avant de coder.

## Tickets classés

### P0-01 — État figé de la recherche et registre des essais

- **But :** éviter de comparer des variantes sous le même nom ou de sélectionner sur un faux hors-échantillon.
- **Zone :** `quant/src/ai_trader_optimizer/research/registry.py`, `mt5/OPTIMIZATION_PLAN.md`, manifeste de chaque expérience ; inspecter les contrats existants avant choix d'implémentation.
- **Travail :** inventorier périodes déjà vues, essais MT5/Python/notebooks, données et versions ; ne pas modifier les anciennes études scellées.
- **Acceptation :** chaque expérience retrouve code, données, contrat, coûts, paramètres et rôle de chaque période ; nouvel essai identifiable même s'il échoue ; replay reproduit le même résultat.
- **Test :** refus d'un résultat sans manifeste ; impossibilité d'écraser une étude ; tests des frontières temporelles.
- **Rollback :** ajout isolé et versionné, pas de migration destructive du catalogue.

### P0-02 — Coûts variables et P&L fidèle

- **But :** ne pas optimiser un avantage qui disparaît au spread réel.
- **Zone :** `quant/src/ai_trader_optimizer/backtest/engine.py`, `backtest/models.py`, modèles/imports de données ; sources techniques dans `regulatory_execution/REPORT.md`.
- **Travail :** définir unités et provenance bid/ask ; coût par instant d'exécution ; commissions entrée/sortie ; financement et conversions si nécessaires. Ne pas intégrer une courbe de coûts sans vérifier ce que l'export mesure réellement.
- **Acceptation :** cas analytiques long/short/gap/commission double côté, aucun double comptage, rejet données/coûts non interprétables ; rapport détaillant hypothèses, part du résultat liée aux coûts et couverture des données.
- **Test :** même signal et mêmes prix avec coûts imposés ; comparaison tick/testeur sur opérations identiques ; différence expliquée jusqu'au niveau trade.
- **Rollback :** nouveau moteur/version, anciens résultats conservés avec leur ancien modèle ; ne pas « réparer » les runs existants.

### P0-03 — Tests de sûreté du nouvel EA

- **But :** prouver le comportement des protections, sans confondre code présent et garantie.
- **Zone :** `mt5/experts/ATO_Gold_EA.mq5`, `AtoGoldCore.mqh`, tests MQL5 et `quant/tests/test_mt5_experts.py`.
- **Travail :** reprendre les points B–E de l'audit local ; le verrou journalier A apparaît déjà ajouté dans la seconde lecture, donc tester sa non-régression plutôt que le coder à nouveau.
- **Acceptation :** fermeture refusée réessayée selon politique bornée/observable, pas de nouvelle entrée après arrêt, validation du spread/marge aux nouvelles tentatives, journal cohérent sur sorties partielles et commissions, contrat exact vérifié.
- **Test :** injecter refus de prix puis spread élargi ; pertes suivies d'un rebond ; passage au jour suivant avec position résiduelle ; lot minimal ; gap ; données invalides ; mauvais symbole ; absence de ticks.
- **Point supplémentaire :** les injections de panne présentes dans la seconde lecture doivent rester impossibles à activer par accident dans une future configuration opérationnelle.
- **Rollback :** conserver les doubles verrous `MQL_TESTER`, aucun branchement au compte. Toute future persistance d'état/redémarrage nécessite une spécification distincte.

### P1-01 — Rejeu portefeuille des signaux filtrés

- **But :** ne pas prendre l'espérance de signaux isolés pour une performance réalisable.
- **Zone :** `quant/src/ai_trader_optimizer/research/`, moteur backtest et Risk Guardian.
- **Travail :** rejouer chronologiquement les prédictions hors échantillon déjà gelées, avec disponibilités des labels, contraintes de position, risque, coûts et arrêts ; comparer brut/filtré dans le même cadre.
- **Acceptation :** aucun chevauchement interdit, bilan exact, explication de chaque signal refusé ; séparation « qualité des signaux » / « portefeuille » dans l'API et l'interface.
- **Test :** nombreux signaux simultanés, limite journalière, filtre qui refuse tous les trades, sortie et entrée sur même bougie, disponibilité tardive.
- **Rollback :** endpoint/artefact de recherche versionné, pas d'altération du sens des anciennes études.

### P1-02 — Filtre calendrier et qualité point-in-time

- **But :** tester une abstention autour des annonces, pas inventer une prévision du marché.
- **Zone :** futur module d'import offline de calendrier ; réutiliser contrats de qualité existants.
- **Travail :** suivre `02_DONNEES_MACRO_POINT_IN_TIME.md` ; commencer par calendrier sans valeur macro ni consensus.
- **Acceptation :** historique horodaté et révisions conservées, règles DST testées, comportement explicite si donnée manquante ; ablation prédéfinie et gain net hors échantillon évalué.
- **Test :** jour férié, publication reportée, FOMC/minutes distinctes, source en retard, fuseau serveur différent de UTC.
- **Rollback :** filtre désactivable en simulation avec manifeste ; absence du filtre jamais dissimulée dans le rapport.

### P1-03 — Expérience Donchian H1 / EMA H4 pré-enregistrée

- **But :** tester le nouvel EA comme stratégie nouvelle, pas recycler les résultats du baseline.
- **Prérequis :** P0, données et périodes disponibles validées, paramètres/code figés.
- **Travail :** une configuration principale, éventuellement une ablation annoncée, aucun grand balayage d'indicateurs ; coûts et final jamais vus.
- **Acceptation :** rapport avec résultat y compris négatif, incertitude, sous-périodes, scénario stress, effectif informatif et critères définis avant consultation.
- **Test :** reproductibilité et couverture tick ; aucun changement de règle après lecture du final.
- **Rollback :** abandon explicite de la piste si elle échoue ; ne pas assouplir après coup les critères pour la sauver.

### P2-01 — IA simple, seulement si la question le justifie

- **But :** tester un gain marginal du modèle, pas lui donner la responsabilité du risque.
- **Travail :** modèle simple explicable, variables disponibles à l'instant de décision, transformations apprises dans chaque train, calibration sur jeu distinct si besoin, ablation.
- **Acceptation :** amélioration nette de portefeuille hors échantillon par rapport au bot brut, sans augmentation non acceptée des pertes extrêmes ; registre des modèles/seeds/hyperparamètres.
- **Refus :** une meilleure accuracy/AUC seule ne suffit pas ; le LLM ne doit pas générer librement volume, stop et ordre.
- **Limite :** peu d'observations indépendantes et changement de régime peuvent rendre l'apprentissage inutile même si le code est correct.

## À écarter comme raccourcis

- Martingale / moyenne à la baisse vendue comme augmentation de précision.
- Recherche de milliers de paramètres jusqu'à trouver une courbe parfaite.
- « IA qui connaît toutes les nouvelles » sans horodatage et disponibilité historique.
- Slippage nul, spreads minimaux et exécutions toujours remplies pour un bot sensible aux coûts.
- Copier un robot fermé ou payer une formation sur la seule preuve d'une capture de gains.
- Latency arbitrage supposé sans mesurer la latence, vérifier les contrats, la capacité réelle et les conditions du courtier.
- Wash trading, spoofing, manipulation, informations confidentielles ou failles de sécurité : hors périmètre. Ici « faille » signifie **biais à corriger ou inefficience légale à tester**, pas exploitation illicite.

## Prompt de reprise

> Tu reprends une recherche, pas un bot certifié rentable. Lis AGENTS.md et le dossier docs/research/2026-11-08-performance-trading. Vérifie les fichiers actuels, car une modification concurrente de l'EA a été observée. Ne touche pas aux verrous simulation et ne lance aucun robot tiers. Choisis avec MJ un ticket P0, reproduis le problème par un test avant modification, puis fournis diff, résultats réels, limites et rollback. N'utilise pas une période déjà vue comme final vierge. N'interprète ni les forums ni un papier scientifique comme une preuve de rentabilité de cet EA.

## Décisions qui restent humaines

Courtier/produit exact, budget de données éventuellement payantes, contraintes de risque, période future à réserver, choix d'un ticket et validation du périmètre d'implémentation. Rien dans le dossier ne promet un revenu ni ne décide d'un investissement à la place de MJ.
