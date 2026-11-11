# Journal des décisions

Format : date · décision · raison · alternatives écartées.

## 2026-11-03 — v0.2

**D-01 · Développer dans `ai-trader-optimizer-v0.1/` sans renommer le dossier.** *(remplacée par D-20)*
Les chemins existants (README, commandes) restent valides. Le nom du dossier ne reflète plus la version (0.2.0
dans `pyproject.toml`) ; renommage possible plus tard, en une opération isolée.

**D-02 · Conserver `core.py` intact comme référence figée.**
Un test prouve que le nouveau moteur, avec les règles v0.1 rendues explicites (`LEGACY_V01_RISK`), reproduit
exactement ses trades (entrées, sorties, sens, lots, P&L à 0,01 près) sur deux jeux synthétiques. L'application
n'utilise plus `core.py`. Exclu de ruff pour rester identique à l'octet près.

**D-03 · Règles cachées de v0.1 rendues explicites et configurables.**
« Arrêt après le premier gain du jour » (`stop_after_daily_win`) et « 2 pertes max par jour »
(`max_losses_per_day`). Profil par défaut v0.2 : arrêt après gain **désactivé**, 2 pertes/jour conservé.

**D-04 · La limite de perte journalière inclut le risque du trade envisagé (par défaut).**
Corrige le dépassement mesuré (−0,49 % pour une limite de 0,30 %). Idem pour le drawdown maximal.
Désactivable pour reproduire v0.1.

**D-05 · ATR de la baseline 1.0.0 = moyenne simple du True Range (comme v0.1).**
Continuité des résultats. Paramètre `atr_method: wilder` disponible (ATR MT5/TradingView). Toute évolution du
défaut se fera via une nouvelle version de spec (1.1.0), jamais en modifiant 1.0.0.

**D-06 · Spécifications de stratégies en YAML + schéma pydantic (`extra="forbid"`).**
Lisible par le trader, validé strictement, bornes des paramètres déclarées dans le fichier. JSON Schema écarté
(pydantic le génère si besoin via `StrategySpec.model_json_schema()`).

**D-07 · Les stratégies ne fixent jamais la taille des positions.**
Le Risk Guardian calcule la taille ; la martingale/grille est refusée au chargement et par le Guardian ;
`allow_martingale` ne peut pas valoir `True` dans cette version. Le contrôle anti-martingale vérifie que le risque
prévu ≤ % fixe du capital **actuel** (une première version comparait au risque USD du trade précédent : rejetée car
elle refusait des trades légitimes selon l'arrondi des lots).

**D-08 · Fail-closed partout.** Contrat incomplet, devise de cotation ≠ devise du compte (aucune conversion
gérée), données avec trou avant l'entrée, stop invalide, exception dans le Guardian ⇒ refus journalisé.

**D-09 · Import : rejet global, jamais de correction silencieuse.**
Pas de tri automatique, pas de suppression de doublons, pas de comblement de trous. Horodatages sans fuseau
acceptés seulement si l'utilisateur **déclare** le fuseau ; heures ambiguës/inexistantes (DST) refusées.
Conversion décimale exacte (`float()`), car `pd.to_numeric` n'est pas exact au dernier bit (empreintes instables).

**D-10 · Stockage : SQLite (stdlib) + fichiers CSV/CSV.gz.** Pas de PostgreSQL ni de Parquet : inutile pour le
MVP, fichiers lisibles par le trader. Les runs sont identifiés de façon déterministe.

**D-11 · Pas de FastAPI ni de React pour la v0.2.** Streamlit appelle directement les moteurs ; une API n'apporte
pas de valeur tant qu'il n'y a qu'un utilisateur local. L'app React « Traider Pro » existante (racine du dépôt) est
une maquette à données aléatoires ; elle n'a pas été modifiée ni reliée.

**D-12 · Streamlit écoute uniquement sur `localhost`** (`.streamlit/config.toml`) : par défaut il exposait le
laboratoire sur le réseau (URL réseau et externe affichées au démarrage).

**D-13 · Aucun modèle IA entraîné.** Pas de dataset réel adapté ; interfaces et splits chronologiques préparés.

**D-14 · Séparation des stratégies par dossier** : `baseline/`, `pilot_trader/`, `third_party/`. Une stratégie
tierce avec `usage_rights: unclear` est refusée à l'exécution.

**D-16 · (0.2.1) Le Guardian refuse un stop situé dans le spread** plutôt que d'élargir silencieusement le stop :
élargir changerait la stratégie à l'insu de son auteur.

**D-17 · (0.2.1) Correspondance contrat ↔ données par préfixe de symbole** (`XAUUSD.m`, `XAUUSD-DEMO` acceptés ;
`GOLD` exige un contrat nommé `GOLD`). Simple et explicite ; un mauvais préfixe reste possible (question posée à Codex).

**D-18 · (0.2.1) Empreinte du code dans `run_id`.** Couvre `data`, `features`, `strategies`, `backtest`, `risk`,
`analytics`. Les versions de pandas/numpy ne sont pas incluses (à décider).

**D-19 · (0.2.1) Produit cible : React (`client/`) + API Python** ; Streamlit reste la console de recherche jusqu'à la
parité ; Express retiré à terme. Détails et plan : `../../docs/project/CONSOLIDATION_AUDIT.md`. FastAPI non ajouté sans accord.

**D-20 · (2026-11-03) Renommage des dossiers.** `ai-trader-optimizer-v0.1/` → `quant/` (moteur quantitatif ; la version
vit dans `pyproject.toml`, pas dans un nom de dossier) ; `ai-trader-optimizer/` → `archive/legacy-student-ai-trader-optimizer/`.
`client/`, `server/`, `shared/` inchangés : suivis par Git, modifiés localement par le propriétaire, référencés par Vite,
tsconfig, Netlify et `components.json`. Le nom du package (`ai_trader_optimizer`) et de la distribution ne changent pas.
Les deux dossiers renommés n'étaient pas suivis par Git : déplacement simple (`mv`), pas d'historique à préserver.
Le `.venv` a été recréé (il contient des chemins absolus).

**D-21 · (0.3) FastAPI pour l'API du moteur.** Réutilise les modèles pydantic existants (pas de schéma dupliqué),
OpenAPI gratuite ; starlette/uvicorn étaient déjà installés par Streamlit (installation à blanc vérifiée : aucune
mise à jour forcée). Synchrone : un backtest d'un an tient en ~4 s ; file d'attente reportée.

**D-22 · (0.3) L'API renvoie les résultats relus depuis le catalogue**, pas l'objet en mémoire : ce qui est affiché
est ce qui est stocké et exportable.

**D-23 · (0.3) React = interface principale, Streamlit = console de recherche.** La page Backtest React remplace
l'ancienne maquette (récupérable via Git). Les écrans sans équivalent React (Market Data détaillé, Strategy Lab,
Trade Journal, Risk, Settings du moteur) restent dans Streamlit jusqu'à leur migration.

**D-24 · (0.3) Proxy Vite + contournement d'Express pour `/api/v1`.** Le navigateur ne parle qu'à une origine
(pas de CORS en usage normal). Sans contournement, `express.json()` consomme le corps des POST (prouvé : test en échec).

**D-25 · (0.3) Port 8765** au lieu de 8000, occupé sur cette machine par Docker sur toutes les interfaces
(`localhost` aurait pu atteindre le conteneur via IPv6).

**D-26 · (0.3) Types TS du contrat écrits à la main + test d'intégration contre la vraie API** plutôt qu'un
générateur OpenAPI (nouvelle dépendance npm et modification du lockfile non souhaitées dans cet incrément).

**D-27 · (0.3.1) Empreinte de résultat = SHA-256 complet (64 hex)** sur la sérialisation canonique des artefacts ;
les identifiants de run/données restent des préfixes de 16 hex (adresses, pas preuves).

**D-28 · (0.3.1) Détection de corruption ≠ authenticité.** Pas de signature dans ce prototype local ; documenté.

**D-29 · (0.3.1) Bornes de fenêtre en temps de disponibilité** (`trade_end` sur clôtures, `trade_start` sur ouvertures).
Change la valeur attendue d'un ancien test (`test_outside_window_and_trade_end_truncate_data`) qui figeait la fuite.

**D-30 · (0.3.1) Mode recherche par défaut, mode supervisé imposé côté serveur** (`ATO_RISK_POLICY`), plutôt que
d'interdire toute exploration des hypothèses de risque en recherche.

**D-31 · (0.3.1) Protection des mutations par en-tête personnalisé + Origin/Host** plutôt qu'un jeton secret : outil
local mono-utilisateur, pas de secret à distribuer ; un processus local reste capable d'appeler l'API (pas d'authentification).

**D-32 · (0.3.1) TP franchi à l'ouverture exécuté au niveau du TP** (gap favorable non crédité, cohérent avec la
convention TP conservatrice existante) ; SL franchi à l'ouverture exécuté à l'ouverture (pire que le stop).

**D-33 · (0.3.1) MAE/MFE en bornes inférieures prouvées** plutôt que d'exposer des extrêmes potentiellement postérieurs
à la sortie.

**D-34 · (0.3.1) Provenance : première déclaration immuable**, déclarations de même nature ajoutées à l'historique,
déclaration contradictoire refusée. Le nom du fichier n'est qu'un garde-fou de saisie, pas une vérification.

**D-35 · (0.5) Le Strategy Tester de MT5 comme second moteur indépendant**, sur demande du propriétaire (2026-11-08) :
nos robots (`mt5/`) refusent de démarrer hors du testeur, aucun ordre n'atteint un compte, aucun identifiant n'est
manipulé. Le package `MetaTrader5` reste exclu (Windows uniquement, et il permettrait d'envoyer des ordres). Les `.ex5`
de tiers ne sont pas lancés : leur analyse continue de passer par leurs rapports.

**D-36 · (0.5) Les trois robots du trader pilote dans le testeur**, sur accord explicite du propriétaire (2026-11-08) :
liste fermée, testeur uniquement, `AllowLiveTrading=0`, ni décompilation ni copie. Complète D-35 : pour ces trois robots
seulement, le `.ex5` est lancé. Tout autre `.ex5` de tiers reste exclu. Leur grille suit un plan fixé d'avance
(`../../mt5/OPTIMIZATION_PLAN.md`).

**D-37 · (0.5) ATO Gold EA : stratégie simple, limites sur l'équité, démo hors du binaire.** Cassure de Donchian avec
tendance d'unité supérieure plutôt qu'une combinaison d'indicateurs, avec des paramètres courants fixés avant tout test.
Limites évaluées sur l'équité à chaque tick, parce que le solde de V3.70 masquait l'effondrement. Les protections doivent
être observées en action : une injection de panne, à 0 par défaut, permet d'atteindre celles que le budget de risque
empêcherait sinon de se déclencher. La variante démo est un correctif non appliqué plutôt qu'un paramètre : aucune
option du binaire du dépôt ne peut ouvrir un compte. 2025 et 2026 restent réservées à une version gelée.

**D-15 · Python 3.12 pour l'environnement local** : Python 3.15 (défaut Homebrew) n'a pas de roues pandas.

## 2026-11-08 — Recherche d'un avantage (ATO Gold EA v0.2)

**D-v02-1 · Rejet des trois hypothèses du protocole v0.2.** Aucune ne remplit les neuf critères fixés avant les mesures. S1 est positive les deux années mais ne bat pas la dérive de l'or
chaque année (t = 1,25) : l'écarter malgré un net positif est le rôle même du critère 6, car 2023 et 2024 sont deux années de forte hausse. *Écarté :* assouplir un seuil après lecture, ou relancer
une variante sur les mêmes années. *Écarté aussi :* consulter 2025 pour S1 « pour voir » : le protocole réserve ces années à une stratégie retenue.

**D-v02-2 · Clôture de la campagne des robots commerciaux : aucun réglage ne convient.** Conclusion prévue par le plan après l'échec au final. *Écarté :* rejouer 2026 avec une taille plus petite, ce que le plan interdit de présenter comme validé.

**D-v02-3 · Test de S1 sur 2020-2022, années jamais utilisées, plutôt que nouveau réglage sur 2023-2024.** Seule façon de séparer un avantage de la hausse de l'or sans consommer 2025-2026. Choisir S1 après lecture est un biais assumé : seuils inchangés, un critère manqué abandonne S1. Résultat : abandon.

**D-v03-1 · Découpage v0.3 : 2020-2024 exploration, 2017-2019 sélection, 2015-2016 validation, 2025-2026 stress seulement, futur en final.** 2025-2026 sont déjà connues et ne valident plus rien. *Écarté :* garder 2025-2026 comme validation, ce qui ignorerait ce que nous savons déjà de ces années. Proposition soumise au propriétaire.

**D-v03-2 · Retrait de deux idées après exploration : retour à la moyenne en range et cassure après compression.** Aucun appui sur 2020-2024 (ratio de variance proche de 1 ; l'amplitude suit le niveau présent). Retirées avant tout test, sans essai consommé.

## 2026-11-09 — Produit et recherche séparés

**D-pilot-1 · Un produit distinct, `ATO_Gold_Pilot`, plutôt qu'une modification de `ATO_Gold_EA`.** Les expériences terminées restent intactes, et l'identité des trades avec v0.1.1 sert de preuve de non-régression. Stratégie volontairement inchangée et perdante en simulation : on teste l'exécution, pas un avantage. La démo reste un correctif non appliqué.

**D-pilot-2 · 0.3.1 plutôt qu'une correction silencieuse de 0.3.0.** 0.3.0 a été figée comme demandé, puis la relecture pour un compte a montré des défauts, dont un de sécurité. L'empreinte de 0.3.0 reste la preuve de ce qui a été testé ; 0.3.1 refait toute la vérification et prouve les mêmes trades sur 2023 et 2024. Ses répétitions en ticks réels ne sont pas refaites : elles sont uniques, et les décisions n'ont pas changé.

**D-pilot-3 · Le robot ne lit pas le numéro de compte.** Le propriétaire veut une autorisation limitée au compte concerné ; le robot refuse tout compte réel et tout autre serveur, mais ne distingue pas deux comptes démo du même serveur. Lire `ACCOUNT_LOGIN` lèverait ce doute, mais irait contre la règle interdisant de lire un identifiant et contre un test : à décider par le propriétaire, pas par l'agent. En attendant, il vérifie à l'écran.

**D-lib-1 · Une bibliothèque qui référence, plutôt qu'une seconde base de connaissances (2026-11-11).** `docs/knowledge/` garde les fiches qui confrontent une source au code, `mt5/` les protocoles et les résultats ; la bibliothèque les relie par des identifiants. *Écarté :* déplacer ou recopier ces documents, ce qui aurait créé deux versions d'un même résultat.

**D-lib-2 · Transcriptions de tiers conservées localement, non publiées.** Le dépôt est public et ces textes appartiennent à leurs auteurs ; l'empreinte dans `catalog.json` suffit à prouver qu'une copie est intacte. Les fiches citent de courts extraits. À revoir si le propriétaire en décide autrement.

**D-lib-3 · Aucune priorité P1 à l'import initial.** Aucune des sept ressources ne fournit des règles complètes ; les deux plus codables (RL-0001, RL-0002) restent P2. Les performances annoncées n'entrent jamais dans la priorité.

**D-lib-4 · Priorité et utilité technique séparées (propriétaire, 2026-11-11).** La priorité dit si l'idée vaut un test ; l'utilité dit ce que notre code peut en reprendre, que la stratégie marche ou non : RL-0009 est P3 mais d'utilité élevée, RL-0010 est rejetée mais reste un comparateur. L'utilité n'est jamais proposée automatiquement, et toute réévaluation garde la précédente. *Écarté :* une note unique, qui aurait mélangé « à tester » et « à réutiliser ».

**D-lib-5 · EXP-0008 formalisée après comparaison, pas lancée (propriétaire, 2026-11-11).** Elle diffère de S1 et de S3 par le niveau de référence, la condition et le sens, et deux de ces différences se contrôlent sans regarder un résultat : les portes G1 et G3. Seuil t ≥ 2,4, car c'est la troisième hypothèse testée sur la séance asiatique. Stop, objectif et taille repris de la v0.2, faute d'indication dans la source. Le protocole n'est ni figé ni codé ; tout essai attend l'approbation du propriétaire et une autorisation de backtest.

**D-pilot-4 · Nouveau compte démo plutôt que réécriture d'historique (propriétaire, 2026-11-09).** L'ancien compte et ses mots de passe sont compromis ; le numéro publié devient celui d'un compte abandonné, et aucune empreinte de référence n'est touchée. Session de 5 jours ouvrés au plus, du lundi au vendredi, robot identique à `ato-gold-pilot-0.3.1` plus le correctif d'empreinte `c0425dbdb3000f4d`. 0.3.0 n'est jamais utilisée sur un compte. Aucune optimisation lancée.

**D-v03-4 · H1 et H3 closes, H5 non lancée (propriétaire, 2026-11-09).** Résultats négatifs sur la seule répétition 2020-2024. Critères, chiffres et code inchangés ; périodes réservées non consommées. Toute nouvelle stratégie sera justifiée avant tout essai : `../../mt5/V03_CLOSURE.md`.

**D-v03-3 · 2017-2019 non ouverte.** H1 n'atteint pas le seuil d'information écrit à l'avance (46 changements sur 5 ans, soit environ 28 sur 3 ans) ; H3 ne montre pas d'effet sur la répétition. *Écarté :* baisser le seuil de 30 après lecture ; consommer une période réservée sans perspective de conclusion.
