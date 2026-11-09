# Recherche scientifique — amélioration falsifiable d’un bot XAUUSD/Forex

**Dossier de recherche du 8 novembre 2026.** Périmètre : littérature primaire, limites de transfert, protocole expérimental proposé. Aucun bot exécuté, aucun backtest produit, aucun code de trading modifié, aucun secret consulté.

## 1. Conclusion décisionnelle

**La littérature sélectionnée ne démontre pas qu’un bot XAUUSD M1 sera rentable.** Elle justifie surtout de mieux mesurer les faux positifs, les risques et les coûts avant d’ajouter de la complexité. Le biais de sélection entre variantes, les distributions non normales et les essais multiples rendent un bon Sharpe de backtest insuffisant.[1][2][3]

Ordre recommandé, qui constitue une **proposition de recherche et non un résultat empirique** :

1. Rendre les simulations de coûts et d’exécution réfutables ; ne pas promouvoir une stratégie avec le seul moteur OHLC M1 à coûts constants.
2. Compléter les garde-fous déjà annoncés par un inventaire complet des essais, une analyse DSR et une analyse PBO correctement interprétées.
3. Tester le dimensionnement par volatilité comme contrôle du risque, sans présumer qu’il ajoute du rendement.
4. Étudier des tendances à horizons plus lents et des filtres de risque autour des annonces, chacun contre une référence simple.
5. N’essayer le meta-labeling qu’après stabilisation d’un signal primaire et des données de coûts.

**Contexte fourni par le mandant, non audité ici** : le projet possède déjà un walk-forward purgé, un bootstrap cluster et un registre expérimental des essais ; son moteur utilise des OHLC M1 et des coûts constants, sans swap ni marge. Ces capacités ne sont donc ni présentées comme absentes, ni considérées comme correctement implémentées sans inspection.[unverified]

## 2. Ce que les dix sources permettent réellement de conclure

Le mot **preuve** ci-dessous désigne un résultat documenté dans le domaine de l’étude, pas une garantie universelle. Une **hypothèse** est une adaptation à tester. **Non transférable directement** signifie que l’horizon, l’instrument, le marché, les coûts ou le protocole diffèrent.

| Source primaire | Résultat exploitable | Limite décisive pour le projet | Statut de l’adaptation |
|---|---|---|---|
| Bailey & López de Prado, DSR, 2014 | Correction de l’inflation du Sharpe liée à la sélection et à la non-normalité.[1] | Dépend notamment du nombre effectif d’essais, de la durée et des moments estimés ; ne répare pas des prix d’exécution irréalistes. | Méthode pertinente ; résultat du bot inconnu. |
| Bailey et al., PBO, version 2015 | Cadre d’évaluation du risque qu’un gagnant in-sample se classe mal out-of-sample.[2] | Le PBO dépend de l’univers de stratégies soumis au test ; les combinaisons CSCV ne sont pas une simulation purement chronologique du déploiement. | Diagnostic complémentaire, pas remplacement du walk-forward. |
| Harvey, Liu & Zhu, 2016 | Les critères usuels de significativité deviennent trop permissifs après de nombreux tests ; discussion des corrections multiples.[3] | Le seuil emblématique t > 3 concerne leur contexte de facteurs actions ; ce n’est pas une loi du trading M1. | Transférer le principe de multiplicité, pas le seuil isolé. |
| Moreira & Muir, working paper 2016 | Portefeuilles dont l’exposition mensuelle varie inversement avec la variance réalisée précédente.[4] | Facteurs et portefeuille ; ni stop ATR intraday ni garantie de gain sur l’or. | Hypothèse de gestion de risque. |
| Cederburg et al., 2020 | Sur 103 stratégies actions, résultats beaucoup moins convaincants pour des mises en œuvre OOS réalisables ; instabilité structurelle.[5] | Ne réfute pas toute gestion du risque, mais contredit une promesse générale de surperformance. | Contre-épreuve obligatoire pour le sizing. |
| Moskowitz, Ooi & Pedersen, 2012 | Momentum temporel dans 58 instruments futures ; persistance de un à douze mois.[6] | Portefeuille diversifié, futures et horizons mensuels ≠ CFD/spot XAUUSD M1. | Motivation de recherche, aucune validation du scalping. |
| Barsky et al., Chicago Fed, 2021 | Étude des taux réels, anticipations d’inflation et pessimisme ; niveaux annuels, innovations trimestrielles, différences journalières.[7] | Associations et stabilité de régime, pas signal causal minute par minute. | Variables de contexte à tester avec disponibilité historique. |
| Andersen et al., working paper 2002 | Les surprises macroéconomiques sont liées aux sauts de moyenne conditionnelle des changes.[8] | Réaction de prix observable ≠ profit capturable après publication, latence et spread. | Motive d’abord un test de réduction du risque d’annonce. |
| Gu, Kelly & Xiu, working paper révisé 2019 | Intérêt des interactions non linéaires pour les primes de risque actions.[9] | Panel de milliers d’actions, rendements mensuels, pas une seule série XAUUSD intraday. | Choix de comparateurs ML, pas preuve de profit FX. |
| Joubert, 2022 | Cadre de meta-labeling au-dessus d’une stratégie primaire.[10] | Résumé public seulement dans cette collecte : détails de l’expérience et coûts non vérifiés. | Faible force probante pour la rentabilité ; hypothèse de filtrage. |

### Force relative des sources

Les articles méthodologiques DSR, PBO et tests multiples sont les plus directement utiles pour la **qualité de décision**.[1][2][3]

Le couple Moreira–Muir / Cederburg est particulièrement instructif parce qu’il oblige à distinguer résultat de régression, stratégie réalisable et stabilité hors échantillon.[4][5]

Les études momentum et macro donnent des mécanismes et des comparateurs, mais leurs résultats ne constituent pas une validation du bot visé.[6][7][8]

Il en va de même des résultats ML sur les actions.[9]

Le corpus est ciblé, non une revue systématique exhaustive ni une preuve d’absence de recherches plus récentes. Les dates distinguent versions de travail et publications ; un working paper institutionnel reste une source primaire, mais n’est pas automatiquement la version finale publiée.

## 3. Surapprentissage, DSR, PBO et multiplicité

### 3.1 DSR : corriger la sélection, pas certifier le futur

Le Deflated Sharpe Ratio adapte le seuil du Probabilistic Sharpe Ratio pour tenir compte de la multiplicité des essais ; son calcul utilise aussi la longueur de série, l’asymétrie et la kurtosis des rendements.[1] Le nombre pertinent n’est pas seulement celui des stratégies finalement retenues : l’étude traite également le cas d’essais dépendants.[1]

**Recommandation méthodologique** : faire du registre existant la source de vérité de toutes les variantes observées : famille de signal, paramètres, périodes, univers, filtres, modèle de coûts, architecture ML, graines, critères de sélection et interventions humaines. Une modification faite après examen du résultat est un nouvel essai, même sans nouvelle ligne de code. Conserver les candidats perdants et abandonnés.

**À préenregistrer** : unité temporelle des rendements, benchmark, traitement des jours plats, correction éventuelle de dépendance, définition du nombre effectif d’essais et analyse de sensibilité à ce nombre. Publier aussi le nombre brut d’essais connus, sans prétendre que les essais oubliés peuvent être reconstruits exactement. Calculer sur une série de valeur de portefeuille nette et cohérente, pas sur des trades supposés indépendants.

**Limite** : une valeur DSR élevée n’est ni une probabilité de gain du prochain trade, ni une probabilité bayésienne que la stratégie restera rentable. Elle ne valide pas la causalité, le futur régime, la qualité du broker ou le réalisme de la simulation. Le DSR ne doit pas devenir lui-même une métrique optimisée par essais répétés.

### 3.2 PBO : un diagnostic de sélection relatif à la matrice testée

Dans la définition opérationnelle citée, le PBO décrit la probabilité conditionnelle qu’une configuration optimale in-sample sous-performe la médiane out-of-sample.[2] **Il ne désigne pas la probabilité de perte d’argent** : une stratégie peut battre une médiane négative tout en perdant, ou être positive tout en se classant sous la médiane.

**Proposition** : conserver une matrice de rendements alignés pour les variantes admissibles ; analyser le rang OOS du gagnant IS et la dégradation des performances. Déclarer le choix des blocs, l’échantillon commun et les variantes exclues. Comparer plusieurs découpages annoncés à l’avance sans retenir uniquement celui donnant le meilleur PBO.

**Point critique** : la CSCV répartit symétriquement des sous-échantillons entre apprentissage et test ; ce n’est pas l’équivalent d’un entraînement uniquement sur le passé à chaque date.[2] Garder le walk-forward chronologique purgé comme estimation opérationnelle principale. Employer le PBO comme diagnostic de sensibilité au processus de sélection, avec prudence face aux ruptures de régime.

### 3.3 Tests multiples : ne pas convertir t > 3 en règle magique

Harvey, Liu et Zhu proposent un cadre de tests multiples et expliquent pourquoi les seuils habituels deviennent inadéquats face au nombre de facteurs testés ; leur résumé cite un seuil t supérieur à 3.[3] Le papier discute notamment Bonferroni, Holm et BHY, avec des objectifs de contrôle distincts.[3]

**Proposition adaptée au projet** :

- Définir la famille d’hypothèses avant les tests : par exemple « toutes les variantes de filtre d’annonces comparées à la même base ».
- Pour une décision de promotion, préférer un contrôle explicite du risque d’au moins un faux positif dans la famille, plutôt qu’une collection de p-values isolées. Une procédure de Holm est un candidat méthodologique, sous réserve de p-values individuelles valides.
- Pour l’exploration de nombreux candidats, une logique de contrôle des fausses découvertes peut être étudiée, mais ne pas la présenter comme un certificat pour chaque candidat.
- Utiliser le bootstrap cluster existant sur les **différences appariées** de performance, avec des clusters cohérents avec les dépendances ; ne pas multiplier artificiellement la taille d’échantillon en traitant chaque trade comme indépendant.
- Les jours où plusieurs paires portent une exposition USD commune doivent rester liés dans le rééchantillonnage. Les labels se chevauchant et les trades traversant plusieurs jours demandent une analyse de sensibilité aux blocs.

Ces choix constituent un protocole proposé, pas un audit de l’implémentation du projet. DSR, PBO, tests corrigés et holdout ne sont pas quatre preuves indépendantes qu’il faudrait multiplier ; ils répondent à des problèmes partiellement différents.

## 4. Momentum temporel : piste crédible, extrapolation M1 non établie

Moskowitz, Ooi et Pedersen rapportent une persistance des rendements sur des horizons de un à douze mois dans 58 instruments futures, avec inversion partielle aux horizons plus longs.[6] La diversification entre classes d’actifs occupe une place centrale dans les résultats de portefeuille.[6]

**Ce qui n’est pas démontré** : que l’or seul présente le même profil net de coûts ; qu’un futur coté et un produit XAUUSD de broker sont interchangeables ; que la persistance mensuelle valide une moyenne mobile à quelques minutes ; ou que multiplier les indicateurs de tendance augmente l’information disponible.

**Hypothèse H-MOM** : une règle directionnelle simple, lente et préenregistrée conserve un avantage net sur l’instrument réellement négocié. Pour une adaptation intraday, H1/H4 peuvent constituer des expériences séparées ; ce choix est une proposition, pas un horizon validé par l’article. Une étude D1 avec lookbacks exprimés en mois est plus proche du domaine d’origine, mais exige un traitement correct du financement overnight.

**Falsification** : comparer peu de variantes à volatilité et exposition comparables ; séparer résultat individuel XAUUSD et panier FX ; vérifier des sous-périodes intactes, les deux directions et plusieurs flux de prix si légalement disponibles. Abandonner la thèse d’un avantage robuste si le résultat dépend d’un seul lookback, d’une période sélectionnée, d’un instrument choisi après coup ou disparaît à des coûts plausibles. Une adaptation M1 qui échoue ne réfute pas le résultat académique mensuel ; elle réfute son transfert local.

## 5. Dimensionnement par volatilité : contrôle du risque avant recherche d’alpha

Moreira et Muir construisent des portefeuilles dont les rendements mensuels sont pondérés par l’inverse de la variance réalisée du mois précédent.[4] **Inverse de variance et inverse de volatilité ne sont pas identiques** ; appliquer un multiplicateur 1/σ à un bot n’est donc pas une réplication exacte du papier.

Cederburg et ses coauteurs examinent 103 stratégies actions et mettent en évidence des résultats OOS beaucoup moins favorables pour des variantes réalisables, avec une instabilité des régressions sous-jacentes.[5] Ce résultat ne rend pas inutile une limite de risque : il interdit surtout d’affirmer que « volatility targeting » crée systématiquement de l’alpha.

**Hypothèse H-VOL** : un ciblage de volatilité ex ante réduit le risque de queue, à risque moyen comparable et après coûts, sans dégradation excessive du rendement net. Comparateurs proposés : taille fixe, simple taille fixe réduite, cible 1/σ plafonnée, et seulement ensuite variante inverse de variance comme expérience distincte.

**Protocole proposé** : estimation avec données strictement antérieures ; plancher de volatilité ; plafond de levier et de notionnel ; bornes de variation des tailles ; règles de marge explicites ; normalisation de risque déterminée sur le train uniquement. Mesurer drawdown, pertes de queue, durée sous le précédent sommet, turnover, utilisation du capital et Sharpe net. Ne pas calibrer la cible avec la volatilité réalisée de toute la période de test.

**Falsification** : si la réduction de risque n’est pas meilleure qu’une simple réduction fixe du levier à exposition comparable, le modèle dynamique n’a pas démontré de valeur ajoutée. Si la surperformance repose sur une hausse du levier dans une période calme suivie d’un risque de marge ignoré, elle n’est pas admissible. Le moteur annoncé sans marge ne permet pas de valider cette dernière condition.[unverified]

## 6. Macro : distinguer contexte de régime et exploitation d’annonces

### 6.1 Or : les taux réels ne sont pas une règle de trading universelle

L’étude de la Chicago Fed examine les anticipations d’inflation, les taux d’intérêt réels et le pessimisme, à plusieurs fréquences ; elle signale notamment que le co-mouvement négatif simple entre taux réels et prix réel de l’or n’apparaît pas avant 2001 dans ces données.[7] Ses résultats diffèrent selon les spécifications, notamment pour l’inflation.[7]

**Hypothèse H-MACRO** : les informations macro disponibles au moment de la décision améliorent un filtre de risque ou une classification de régime, sans imposer un signe fixe au signal de prix. Taux réels, pente des taux et force du dollar peuvent être des candidats ; les deux derniers ne sont pas ici présentés comme des résultats démontrés par cette étude.

**Protocole proposé** : données point-in-time ; fuseaux horaires et heures de publication ; dates de première disponibilité des séries ; révisions ; jointures as-of ; distinction taux nominal, proxy d’inflation attendue et taux réel. Une série quotidienne connue après la clôture ne doit pas alimenter rétrospectivement toutes les minutes du même jour. Estimer les transformations et régimes sur le train uniquement.

**Falsification** : comparer modèle prix seul, modèle prix + macro, et filtre simple à exposition moyenne équivalente. Vérifier que l’apport persiste après décalage à l’heure réellement disponible, après coût des données et dans des régimes différents. Un effet qui disparaît dès le respect des horaires est une fuite d’information, pas un alpha.

### 6.2 Forex : réagir à une surprise ne garantit pas de gagner

Andersen et ses coauteurs relient les surprises — écarts entre attentes et réalisations — aux sauts de moyenne conditionnelle des changes.[8] Leur échantillon comporte des rendements à cinq minutes sur la période 1992–1998 ; ce domaine historique et cette mesure des prix ne démontrent pas une exécution rentable actuelle sur compte retail.[8]

**Hypothèse H-NEWS prioritaire** : éviter ou réduire les nouvelles entrées autour d’annonces préspécifiées réduit les mauvaises exécutions et les pertes extrêmes. L’alternative « trader la surprise immédiatement » reste une expérience de priorité inférieure nécessitant consensus horodaté, publication effective, latence et prix exécutables.

**Falsification** : calendrier figé avant l’évaluation ; fenêtres d’exclusion fixées sur train ; contrôle retirant aléatoirement autant de trades dans des blocs comparables de session/volatilité ; mesure de l’effet net et de son coût d’opportunité. Un filtre qui semble bon seulement parce qu’il négocie moins doit battre une simple réduction d’activité comparable.

**Coûts à traiter** : le spread, le slippage, la latence et les refus d’exécution autour des événements ne doivent pas être remplacés par une constante favorable. Sans cotations bid/ask événementielles, le résultat reste une simulation indicative, non une preuve d’exécutabilité.

## 7. Machine learning et meta-labeling : démontrer l’apport incrémental

Gu, Kelly et Xiu étudient près de 30 000 actions sur 1957–2016 et attribuent une partie des gains prédictifs aux interactions non linéaires exploitées par arbres et réseaux.[9] Les rendements cibles et le panel actions de l’étude diffèrent fondamentalement d’une série unique XAUUSD M1.[9] Ne pas transférer ses Sharpe, sa taille d’échantillon effective ou son classement de modèles au bot.

Le résumé de Joubert définit le meta-labeling comme une couche ML au-dessus d’une stratégie primaire pour filtrer des faux positifs et dimensionner les positions ; il mentionne une expérience contrôlée.[10] **Limite de lecture** : seul le résumé public a été récupéré pour cette source ; les détails de ses données, coûts, séparation train/test et résultats ne sont pas vérifiés ici. Aucune promesse quantitative n’en est tirée.

**Hypothèse H-META** : un classifieur de faible complexité améliore la sélection des opportunités du signal primaire, à turnover et risque comparables. Il apprend l’opportunité de prendre un trade proposé ; il ne doit pas être présenté comme une validation indépendante du signal primaire.

**Protocole proposé** :

1. Geler la définition du signal primaire et du label avant le test externe. Si ce signal est lui-même appris, produire les exemples d’entraînement du meta-modèle avec des prédictions primaires cross-fittées, sans apprentissage sur leur propre résultat futur.
2. Définir un label cohérent avec le P&L **net** et le véritable horizon de décision. Un simple label « touche la barrière haute » n’est pas une preuve de profit après spread, financement et ambiguïté des bougies.
3. Conserver la séparation temporelle imbriquée : entraînement, validation des hyperparamètres et seuils, test externe ; purger les chevauchements de labels, et adapter les exclusions au calendrier réel des informations.
4. Normalisation, imputation, sélection de variables, calibration de probabilités et seuil de prise de trade sont appris sur le train/validation, jamais sur le test.
5. Comparer : primaire seul ; primaire à taille réduite ; filtre aléatoire avec taux d’acceptation comparable ; régression logistique régularisée ; arbre peu profond. Ne tester des modèles plus complexes qu’après justification.
6. Rapporter calibration, Brier/log-loss et précision-rappel, mais décider sur l’apport net, le risque et la stabilité. Une meilleure accuracy seule ne suffit pas ; les faux positifs et faux négatifs peuvent avoir des conséquences financières différentes.

**Falsification** : l’apport doit survivre à des ablations de variables, aux coûts réalistes, au test externe et à une comparaison à activité équivalente. Les permutations de labels doivent préserver les blocs temporels pertinents ; un modèle qui conserve une performance anormalement forte sous placebo exige une recherche de fuite avant toute interprétation économique. Si l’avantage dépend du réglage répété du seuil sur le test, considérer ce test comme consommé.

## 8. Réalisme économique : préalable transversal

Cette section est une **spécification expérimentale proposée** à partir des limites de moteur fournies, et non une description auditée du code.[unverified]

### 8.1 Coûts et comptabilité

Construire un scénario de référence avec spread bid/ask observé, commissions réelles, slippage mesuré ou borné, financement/swap lorsqu’applicable, conversion de devise, exigences de marge et tailles minimales. Documenter le contrat exact du produit : spot, CFD ou future ne se substituent pas implicitement.

Si les achats/ventes sont déjà valorisés sur ask/bid, ne pas ajouter une deuxième fois le même spread. Le coût d’un scénario doit être explicite par composante et par jambe ; ne pas confondre commission par côté et commission aller-retour. Tester séparément coûts ordinaires et coûts conditionnels à la volatilité, à la session et aux annonces.

**Stress tests proposés, non estimations de marché** : multiplier les coûts observés par 1,5 puis 2 ; ajouter une latence plausible mesurée ; dégrader les exécutions autour des événements ; publier le coût de rupture pour lequel l’espérance nette devient nulle. Les valeurs 1,5 et 2 sont des conventions de stress à préenregistrer, pas des coûts supposés vrais.

### 8.2 OHLC M1 : incertitude de trajectoire

Lorsque stop et objectif sont touchés dans la même bougie, l’ordre des événements n’est pas identifiable à partir du seul OHLC. Proposition : afficher une borne prudente et une borne favorable, puis résoudre les cas économiquement importants avec des données plus fines ; ne jamais choisir systématiquement la trajectoire la plus profitable.

Une information dépendant du close ne doit pas être exécutée rétroactivement à un prix disponible avant sa connaissance. Proposer une exécution au prochain prix admissible, avec coût et latence définis. Distinguer prix de déclenchement et prix de remplissage en cas de gap. Contrôler fuseaux horaires, heure d’été, trous de données, bougies dupliquées et changements de convention du fournisseur.

**Règle de décision proposée** : si la rentabilité change de signe entre les bornes de trajectoire plausibles, le moteur n’a pas identifié une stratégie exploitable. Aucun DSR ou PBO ne résout cette ambiguïté de données.

## 9. Plan de falsification préenregistrable

Les critères ci-dessous sont des propositions à fixer **avant** d’observer les nouveaux résultats. Aucun seuil numérique de succès n’est présenté comme universel.

| Priorité / expérience | Comparaison | Mesure principale | Critère d’échec ou de non-promotion | Dépendance bloquante |
|---|---|---|---|---|
| P0 — Réalisme des coûts | Simulation actuelle vs coûts variables et trajectoires prudentes | Espérance nette, coût de rupture, impact des ambiguïtés | Avantage annulé par coûts plausibles ou par remplissages prudents | Données bid/ask, conditions de contrat, marge/swap |
| P1 — Robustesse de sélection | Gagnant vs ensemble préenregistré des candidats | DSR sensible aux essais ; PBO ; OOS chronologique | Résultat dépendant d’essais cachés, de fenêtres sélectionnées ou d’une variante isolée | Registre complet et matrice alignée |
| P2 — H-VOL | Taille fixe, fixe réduite, 1/σ plafonné | Risque de queue à risque moyen comparable ; gain net | Aucune amélioration contre réduction fixe, levier/marge non réalistes | Moteur de capital et coûts de rebalancement |
| P3 — H-MOM | Quelques règles lentes vs références simples | Rendement net OOS par instrument et portefeuille | Fragilité de paramètres ou effet absent après financement/coûts | Historique suffisant, financing overnight |
| P4 — H-NEWS | Filtre d’annonce vs base et retrait aléatoire apparié | Réduction des pertes extrêmes et gain net à activité comparable | Gain expliqué seulement par baisse d’activité ou fuite de calendrier | Calendrier point-in-time, cotations événementielles |
| P5 — H-MACRO | Prix seul vs prix + macro | Gain net incrémental OOS | Apport perdu après disponibilité réelle des variables | Séries point-in-time et révisions |
| P6 — H-META | Primaire vs filtres simples et ML | Différence de performance nette appariée | Pas de gain stable, dépendance au seuil optimisé, placebo suspect | Labels exécutables, cross-fitting, données suffisantes |

### Règles communes de décision

- Fixer l’unité de risque, l’échantillon, le budget d’essais et les critères d’arrêt avant exécution.
- Conserver le walk-forward purgé existant ; auditer ses frontières au regard des labels, des features et des périodes de détention. Ajouter un vrai holdout final non utilisé pour sélectionner des familles.
- Rapporter les différences appariées, intervalles d’incertitude et résultats par blocs temporels, pas seulement la meilleure valeur agrégée. Publier la sensibilité à la longueur des blocs du bootstrap existant.
- Distinguer trois décisions : **rejet**, **inconclusif faute d’information**, **candidat à une observation supplémentaire**. Une non-significativité ne prouve pas une absence d’effet ; un intervalle très large ne justifie pas une promotion.
- Pour une promotion, exiger à la fois plausibilité d’exécution, apport économiquement utile, robustesse statistique adaptée à la multiplicité et compatibilité avec les limites de risque annoncées. Définir à l’avance ce qu’est un apport économiquement utile.
- Une surveillance quotidienne ne doit pas devenir une suite illimitée de tests de significativité. Si l’on veut un arrêt statistique adaptatif, il faut un protocole séquentiel dédié, hors validation apportée par ce corpus.
- Un passage en observation simulée/paper trading pourra mesurer les écarts d’exécution ; il ne sera pas une preuve suffisante de profit sur capital réel. Aucune exécution de ce type n’a été menée dans cette mission.

## 10. Périmètre légal et limites de conclusion

Les pistes proposées utilisent des informations publiques ou licenciées, des modèles statistiques et des contrôles de risque. Elles ne supposent ni information privilégiée, ni manipulation de marché, ni ordres trompeurs, ni contournement de restrictions de données ou du broker.

**Conformité à vérifier séparément** : juridiction du compte, statut du client, produit, broker, autorisation d’automatisation, conditions d’API, licences de données et éventuelles contraintes de redistribution. Aucune recherche réglementaire spécifique n’a été faite dans ce sous-rapport ; il ne certifie donc pas la conformité juridique d’un déploiement.[unverified]

**Inconnues décisives** : historique réellement disponible, broker et produit exact, spreads et slippages observés, fréquence de trading, taille de compte, exposition maximale admissible, séries macro point-in-time, coûts de financement et exhaustivité du registre d’essais. Ces inconnues interdisent une promesse de performance ou un réglage de levier individualisé.

## 11. Traçabilité et vérification

- `ledger.json` : correspondance stable entre les dix identifiants et leurs sources, avec extraits probants enregistrés par le script de citations.
- `search_*.json` : requêtes et résultats bruts des recherches.
- `extract_*.json`, `extract_batch1_*.json`, `source_*.txt` : extractions web conservées ; certaines sont abrégées par le fournisseur et ne doivent pas être confondues avec des textes intégraux.
- `paper_*.pdf`, `fulltext_*.txt` : PDF originaux et textes locaux avec repères de pages pour neuf sources ; le meta-labeling reste documenté par son résumé public seulement.
- `pdf_retrieval*.json` : résultats des téléchargements ; échec TLS sur le domaine personnel de Pedersen résolu avec la copie hébergée par NYU, sans désactiver la validation TLS.
- `quote_registration.json` : résultat de l’attachement des citations verbatim ; les retours à la ligne sont normalisés et certaines césures/ligatures de PDF sont conservées.
- `SOURCES.md`, `EVIDENCE.md` : bibliographie et extraits générés à partir du ledger ; les identifiants sont locaux à ce sous-dossier et ne doivent pas être fusionnés aveuglément avec ceux d’autres rapports.

La validation `--evidence` contrôle l’existence des identifiants et d’extraits associés ; elle ne remplace pas l’évaluation scientifique de l’extrapolation. Aucun chiffre de performance du bot n’a été calculé. La sortie de vérification est conservée dans `verification.txt`.

Commande de reproduction, depuis ce sous-dossier :

```bash
python3 /Users/eulogemabiala/.hermes/skills/research/grounded-citations/scripts/sources.py \
  --ledger ledger.json verify REPORT.md --strict --evidence
```

## Sources

[1] https://davidhbailey.com/dhbpapers/deflated-sharpe.pdf — Bailey & López de Prado (2014) — The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting and Non-Normality
[2] https://davidhbailey.com/dhbpapers/backtest-prob.pdf — Bailey, Borwein, López de Prado & Zhu (2015) — The Probability of Backtest Overfitting
[3] https://people.duke.edu/~charvey/Research/Published_Papers/P118_and_the_cross.pdf — Harvey, Liu & Zhu (2016) — … and the Cross-Section of Expected Returns
[4] https://www.nber.org/system/files/working_papers/w22208/w22208.pdf — Moreira & Muir (2016 working paper) — Volatility Managed Portfolios
[5] https://www.lehigh.edu/~xuy219/research/COWY.pdf — Cederburg, O’Doherty, Wang & Yan (2020) — On the performance of volatility-managed portfolios
[6] https://docs.lhpedersen.com/TimeSeriesMomentum.pdf — Moskowitz, Ooi & Pedersen (2012) — Time series momentum
[7] https://chicagofed.org/publications/chicago-fed-letter/2021/464 — Barsky, Epstein, Lafont-Mueller & Yoo (2021) — What Drives Gold Prices?
[8] https://nber.org/system/files/working_papers/w8959/w8959.pdf — Andersen, Bollerslev, Diebold & Vega (2002 working paper) — Micro Effects of Macro Announcements: Real-Time Price Discovery in Foreign Exchange
[9] https://nber.org/system/files/working_papers/w25398/w25398.pdf — Gu, Kelly & Xiu (2018, revised 2019 working paper) — Empirical Asset Pricing via Machine Learning
[10] https://doi.org/10.3905/jfds.2022.1.098 — Joubert (2022) — Meta-Labeling: Theory and Framework (abstract only)
