# Protocole proposé : chercher un avantage, puis essayer de le réfuter

**Statut : proposition à pré-enregistrer, aucune expérience de marché exécutée ici.** Ce document ne remplace pas `mt5/OPTIMIZATION_PLAN.md` ni la campagne statistique existante. Toute modification de celles-ci doit respecter les règles du dépôt. Les bases méthodologiques et leurs limites sont détaillées dans `science/REPORT.md` ; l'exécution dans `regulatory_execution/REPORT.md`.

## 1. L'objectif à optimiser

Ne pas optimiser seulement le taux de trades gagnants. Viser **une espérance nette positive crédible, sous un budget de risque accepté, reproductible hors échantillon**.

Pour des gains/pertes moyens bruts et un coût moyen par trade exprimés dans la même unité :

`E_net = p × gain_moyen − (1 − p) × perte_moyenne − coût_moyen`

`p_équilibre = (perte_moyenne + coût_moyen) / (gain_moyen + perte_moyenne)`

Si les gains et pertes sont déjà nets, **ne pas retrancher une seconde fois les coûts**. Le spread et le glissement intégrés aux prix exécutés ne doivent pas non plus être facturés à nouveau.

Exemples **entièrement fictifs**, calculés par `calculs_pedagogiques.py`, sortie archivée dans `evidence/calculs_pedagogiques.json` :

| Cas fictif | Win rate | Gain brut / perte brute | Coût | Espérance nette |
|---|---:|---:|---:|---:|
| Petits gains et très grosse perte | 90 % | +1 R / −12 R | 0,05 R | −0,35 R/trade |
| Gains plus grands que pertes | 40 % | +2 R / −1 R | 0,05 R | +0,15 R/trade |

Pour SL 2 ATR / TP 3 ATR, le seuil théorique sans coûts est de 40 %, **uniquement** si chaque trade sort exactement à ces niveaux. Avec le coût fictif de 0,05 R, il devient 42 %. Le nouvel EA a aussi des sorties temporelles et de sécurité : sa distribution réelle ne se résume donc pas à ce calcul.

## 2. Prérequis avant de chercher des réglages

### G0 — Périmètre et provenance

Figer dans une fiche : instrument exact, type CFD/spot/future, courtier cible, devise du compte, taille de contrat, point/tick, pas de lot, horaires et fuseaux, commissions, spread, swap, marge, netting/hedging, droits des données. Tant que le courtier n'est pas connu : **scénarios de recherche seulement**, pas une simulation prétendument réaliste du compte de MJ.

### G1 — Validité logicielle

- Verrous simulation actifs et testés.
- Aucun accès au futur ; invariance des signaux passés lorsqu'on ajoute des données futures.
- Calculs monétaires, conversion, coûts et lots contrôlés sur cas analytiques.
- Rejeu déterministe à données et versions identiques.
- Tests des gaps, refus, arrondis, sorties partielles et dépassements des pertes nominales.
- Rapprochement Python / testeur sur une fenêtre commune, **trade par trade**, pas seulement le total final.

**STOP** si une différence significative reste inexpliquée. Un test logiciel vert n'est pas une preuve d'avantage financier.

### G2 — Données et coûts

- Historique bid/ask ou méthode explicite pour reconstruire ce qui manque.
- Couverture ticks vérifiée ; pas seulement l'étiquette « ticks réels ».
- Pas d'utilisation du minimum de spread d'une minute comme coût universel d'entrée.
- Scénarios de coûts usuels et stressés ; financement, week-ends et conversions si concernés.
- Macro point-in-time selon `02_DONNEES_MACRO_POINT_IN_TIME.md`.

**STOP** pour les conclusions intrabougies fines si seules des bougies sont disponibles.

## 3. Pré-enregistrement minimal

Avant de consulter un nouveau résultat, enregistrer :

```yaml
status: proposal_not_executed
experiment_id: ATO-RESEARCH-TO-ASSIGN
question: avantage net de la stratégie figée ou gain marginal d'un seul filtre
strategy_code_hash: REQUIRED
parameters_hash: REQUIRED
data_manifest_hash: REQUIRED
broker_contract_hash: REQUIRED
training_window: REQUIRED
validation_window: REQUIRED
untouched_final_window: REQUIRED
already_seen_periods: REQUIRED
variants_and_trial_budget: REQUIRED
primary_metric: net_expectancy_with_dependence_aware_uncertainty
secondary_metrics: [drawdown_equity, tail_loss, profit_factor, exposure, turnover]
cost_scenarios: REQUIRED
risk_acceptance_limits: OWNER_DECISION_REQUIRED
minimum_information_rule: REQUIRED
multiple_testing_policy: EXISTING_REGISTER_PLUS_ALL_EXTERNAL_TRIALS
acceptance_and_rejection_rules: REQUIRED
approval_scope: simulation_only
```

`REQUIRED` est un vrai blocage, pas une valeur par défaut. Les dates ne sont pas choisies ici pour ne pas réutiliser sans le savoir les périodes déjà explorées. Un final doit être réservé à l'avance et n'être consulté qu'une fois pour la décision annoncée.

## 4. Expériences prioritaires et falsification

| ID | Question, hypothèse | Comparaison | Ce qui réfute / rend inconclusif |
|---|---|---|---|
| E0 | Le nouvel EA brut possède-t-il un avantage ? | Règles et risque figés, aucun nouveau filtre ; coûts réalistes | Espérance nette non distinguable de zéro, perte ou échantillon insuffisant. Ne pas rebaptiser une absence de preuve en réussite. |
| E1 | Un filtre de coût évite-t-il des entrées économiquement absurdes ? | Même EA avec / sans un seuil de coût rapporté à ATR ou au risque | Amélioration uniquement sur l'entraînement, ou expliquée par moins d'exposition sans meilleur compromis risque/rendement. |
| E2 | Un filtre d'annonces réduit-il réellement le risque ? | Fenêtres figées, événements officiels, coûts d'exécution réalistes | Avantage absent hors échantillon, dépendance à une seule annonce, perte des gains sans réduction utile du risque. |
| E3 | Le filtre de tendance H4 aide-t-il le Donchian ? | Ablation : même EA sans ce filtre, même calendrier et règles de risque | Performance marginale négative/instable ou différence seulement due au sizing/exposition. |
| E4 | Un classement statistique simple sélectionne-t-il mieux les entrées ? | Régression logistique / modèle simple vs stratégie brute et sélection placebo contrôlée | Gain marginal non démontré, mauvaise calibration, fuite de labels ou dépendance à quelques trades. |
| E5 | Le résultat résiste-t-il à un autre flux ? | Même règle gelée, autre historique courtier comparable, sans re-réglage | Effet propre à un flux, coûts incompatibles ou contrats non comparables. |

**Ordre recommandé : G0–G2, puis E0 ; E1/E2/E3 séparément seulement si justifiés ; E4 plus tard.** Ne pas lancer toutes les combinaisons ni choisir après coup celle qui raconte la plus belle histoire. Les variantes et ablations comptent aussi dans les essais.

Une absence d'avantage brut n'interdit pas logiquement toute stratégie conditionnelle. En revanche elle interdit de prétendre qu'un filtre a « amélioré un bot déjà rentable » ; la stratégie filtrée doit être traitée comme une nouvelle hypothèse avec son propre budget de recherche.

## 5. Séparation temporelle et apprentissage

- Entraînement : apprentissage des paramètres, normalisations et éventuelle calibration.
- Validation : choix dans le budget préannoncé ; tout résultat utilisé pour choisir devient de la sélection.
- Walk-forward : n'utiliser que le passé disponible, purger les observations dont les labels chevauchent la frontière ; définir l'embargo selon les dépendances réelles, pas un nombre magique.
- Final : gel du pipeline complet avant consultation.
- Futur observé sans retouche : confirmation supplémentaire, jamais une garantie.

**Le registre doit couvrir les essais hors plateforme aussi** : notebooks, prompts d'IA, paramètres MT5, symboles, filtres et projets parallèles. Changer le nom d'une famille ne crée pas de nouvelles observations indépendantes.

Le mécanisme actuel d'inférence est expérimental ; ne pas lui ajouter DSR/PBO comme un tampon « certifié ». Choisir une méthode adaptée au plan, la calibrer sur des scénarios nuls et de dépendance, et faire contrôler ses hypothèses.

## 6. Mesures à publier, y compris celles qui déplaisent

- Performance brute et nette, décomposition des coûts sans double comptage.
- Espérance en R et monétaire, gains/pertes moyens, taux de réussite et intervalle.
- Profit factor avec effectif et distribution des pertes ; non défini si aucune perte, pas « infini donc validé ».
- Courbe d'équité incluant latent, drawdown, durée sous le pic, pire séance, queues de pertes et dépassements de stop.
- Rendements par période et régime **définis sans futur** ; exposition et turnover.
- Nombre de trades, nombre de grappes réellement informatives et concentration des gains.
- Intervalles tenant compte de la dépendance ; ne pas traiter des sorties fractionnées comme des trades indépendants.
- Pour l'IA : calibration si score interprété comme probabilité, stabilité, amélioration de P&L net après coûts, pas seulement AUC/accuracy.
- Toutes les variantes essayées, y compris les échecs.

**Pas de seuil universel « 30/50/100 trades = validé ».** Le minimum utile dépend de la taille de l'effet, de la dépendance, des régimes, du risque et de la puissance recherchée. La règle doit être décidée avant résultats ; sinon verdict « insuffisant ».

## 7. Stress et robustesse proposés

Ces scénarios sont des **tests d'ingénierie**, pas des probabilités estimées du futur :

- spreads et glissements observés en périodes défavorables ; multiplicateurs supplémentaires clairement étiquetés hypothétiques ;
- gaps franchissant le stop, absence de tick, marché fermé, requote, rejet et statut d'ordre inconnu ;
- jours fériés, changements DST, changements de contrat, financement accru ;
- paramètres voisins préannoncés, sans retenir le meilleur voisin ;
- suppression diagnostique des meilleurs trades pour détecter la concentration, sans en faire une règle automatique contre les stratégies trend ;
- simulations conservant des blocs temporels et rejouant sizing et arrêts, plutôt que permuter des P&L fixes ;
- séparation des incertitudes de données, modèle statistique, exécution et changement de régime.

Une stratégie trend peut légitimement gagner surtout sur peu de grands mouvements. La concentration impose plus de prudence et d'observation ; elle ne prouve pas seule un défaut.

## 8. Règles de décision

| État | Décision |
|---|---|
| Fuite, défaut d'intégrité ou simulation incohérente | **INVALIDE** : réparer, re-versionner, ne pas utiliser le résultat. |
| Espérance nette négative ou limites de risque dépassées | **REJETÉ pour ce protocole**. |
| Estimation positive mais incertitude importante | **INCONCLUSIF** ; pas d'autorisation de trading. |
| Résultat robuste hors échantillon, coûts et tests satisfaisants | **CANDIDAT À CONFIRMATION**, pas rentable garanti. |
| Futur et observations d'exécution cohérents | Décision humaine distincte pour toute évolution de périmètre. |

Le niveau de drawdown acceptable appartient à MJ et dépend de sa situation ; les chiffres du code ne valent pas consentement financier. Dans cette mission, **aucun compte démo ni réel n'est autorisé ou activé par ce document**.

## Question de décision difficile

**Si aucun résultat ne passe ce protocole, es-tu prêt à garder le système comme laboratoire et à ne pas trader, plutôt qu'à assouplir les critères jusqu'à obtenir un gagnant ?**
