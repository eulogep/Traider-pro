# Bibliothèque de recherche en trading

Un seul endroit pour **conserver, analyser, classer et relier aux expériences** toute ressource sur le trading : vidéos et transcriptions, stratégies, dépôts GitHub, articles, robots, outils d'IA. Elle couvre plusieurs marchés (forex, métaux, indices, actions, crypto, matières premières) ; XAUUSD n'y est qu'un cas d'étude.

**Ce n'est pas une source de stratégies validées.** Une fiche décrit ce qu'une source affirme, ce qui manque et ce qu'il faudrait tester. Une priorité ne prouve aucune performance. Seule une expérience enregistrée, avec version du code, périodes, coûts, mesures et résultat, peut faire changer une ressource de statut.

## Règles
1. **La source est immuable.** Une source texte est copiée dans `sources/<id>/` en lecture seule, avec son empreinte SHA-256. Ces copies de contenus tiers ne sont pas publiées dans ce dépôt public : voir `sources/README.md`. Une vidéo n'est jamais copiée, seule son empreinte est notée.
2. **Rien n'est inventé.** Ce que la source ne dit pas est marqué **INCONNU**. Les performances annoncées sont citées et séparées des résultats vérifiés.
3. **Un gain spectaculaire n'augmente jamais une priorité.** Les affirmations sont extraites automatiquement et n'entrent pas dans le calcul de la proposition.
4. **Aucun code externe n'est exécuté.** L'import lit du texte seulement et refuse exécutables et binaires. Un lien est enregistré, jamais téléchargé. Aucun skill ni connecteur tiers n'est installé sans autorisation du propriétaire.
5. **Les résultats négatifs ne sont jamais effacés,** et un verdict n'est jamais réécrit.
6. **Le robot ATO Gold Pilot 0.3.1 Demo est hors de cette bibliothèque** : elle ne le modifie pas, ne le compile pas et ne lance aucun testeur.

## Structure
| Dossier | Contenu |
|---|---|
| `00_INBOX/` | ressources importées, fiche en brouillon, en attente de relecture |
| `01_STRATEGIES/` | stratégies et règles de trading |
| `02_RISK_MANAGEMENT/` | protections, money management, gestion du risque |
| `03_AI_TOOLS/` | Claude Skills, MCP, agents, automatisations |
| `04_MARKET_RESEARCH/` | recherches sur les marchés et les actifs |
| `05_BOTS_AND_PLATFORMS/` | robots existants et infrastructures |
| `06_EXPERIMENTS/` | registre des expériences : passées (référencées) et proposées |
| `07_KNOWLEDGE_BASE/concepts/` | fiches conceptuelles communes, qui relient les sources d'une même idée |
| `08_REPORTS/` | bilans, comparatifs, démonstration d'import |
| `sources/` | copies immuables des sources texte (locales) |
| `examples/` | fichier fictif pour la démonstration et les tests |
| `catalog.json` | **source de vérité** : ressources, concepts, expériences |
| `taxonomy.json` | catégories, marchés, concepts, statuts, priorités, mots-clés des propositions |
| `INDEX.md` | index lisible, **généré** depuis `catalog.json` |
| `tools/library.py` | l'outil, bibliothèque standard Python uniquement |

**Pas de doublon avec ce qui existe déjà.** Les fiches qui confrontent une source au code restent dans `docs/knowledge/` (KB-NNN), et le dossier Hermes dans `docs/research/`. Les protocoles et résultats de nos expériences restent dans `mt5/`. La bibliothèque les **référence** : RL-0008 et RL-0009 pointent vers KB-002 et KB-001, et EXP-0001 à EXP-0007 vers les documents de `mt5/`.

## Ajouter une ressource
```bash
# 1. doublon ? (empreinte exacte et concepts proches)
python3 trading-research-library/tools/library.py dupes --file ma_transcription.txt
# 2. import : empreinte, copie immuable, entrée et fiche brouillon dans 00_INBOX, proposition de catégorie et de priorité
python3 trading-research-library/tools/library.py add --file ma_transcription.txt --url https://… --title "…" --shared-by "…" [--media video.mp4]
python3 trading-research-library/tools/library.py add --url https://github.com/o/r --type repository --title "…"     # lien seul, rien téléchargé
# 3. une personne complète la fiche (14 sections), corrige au besoin les concepts dans 00_INBOX/<id>.json, retire la marque BROUILLON
# 4. validation : la fiche rejoint son dossier, l'index est régénéré
python3 trading-research-library/tools/library.py validate RL-0012 --category strategies --priority P2 --market forex --reason "…" \
    --utility moyenne --module moteur_backtest --utility-reason "…"
python3 trading-research-library/tools/library.py verify
# plus tard : réévaluer la priorité ou l'utilité ; l'évaluation précédente est conservée dans assessment_history
python3 trading-research-library/tools/library.py assess RL-0012 --priority P3 --reason "…"
```

## Retrouver
```bash
python3 trading-research-library/tools/library.py search --category strategies
python3 trading-research-library/tools/library.py search --market crypto --priority P4
python3 trading-research-library/tools/library.py search --status analysé --concept C-LIQUIDITY-SWEEP
python3 trading-research-library/tools/library.py search --text "fair value gap"
python3 trading-research-library/tools/library.py search --utility moyenne --module risk_guardian
```

## Du statut à l'expérience
`nouveau → analysé → formalisé → prêt_à_tester → testé → retenu / rejeté / inconclusif`

- On avance d'une étape à la fois (`status`).
- `prêt_à_tester` et `testé` exigent une expérience enregistrée dans `catalog.json`, avec sa fiche dans `06_EXPERIMENTS/`. `link` rattache une ressource à une expérience sans changer son statut.
- `retenu`, `rejeté` et `inconclusif` exigent le statut `testé` et une expérience au même verdict, **avec son résultat**.
- Un verdict est définitif : une variante devient une nouvelle ressource ou une nouvelle expérience.
- Une expérience précise la version du code, les marchés, les périodes, les coûts, les mesures et le résultat. Ses statuts : `proposé → protocole_figé → en_cours → retenu / rejeté / inconclusif`.
- Les règles de `mt5/V03_PROTOCOL.md` restent valables : périodes réservées, critères écrits avant la mesure, aucun réglage choisi d'après les résultats.

## Deux évaluations distinctes
- **La priorité de recherche (P1 à P4)** dit si l'idée vaut un test.
- **L'utilité technique** dit ce que le code d'AI Trader Optimizer peut reprendre de la ressource, que la stratégie marche ou non. Un dépôt rejeté comme stratégie peut contenir un garde-fou utile ; une stratégie prometteuse peut ne rien apporter au code.

### Priorités
| | Sens |
|---|---|
| P1 | valeur expérimentale élevée et mise en œuvre réaliste |
| P2 | prometteur, mais demande des données ou une adaptation |
| P3 | idée à surveiller |
| P4 | rejetée, non vérifiable ou redondante |

### Utilité technique
| | Sens |
|---|---|
| élevée | apporte une méthode, une donnée ou un garde-fou qui manque, réutilisable presque tel quel |
| moyenne | utile après réécriture ou adaptation dans notre code |
| faible | référence ou comparateur seulement, rien à intégrer |
| nulle | rien à intégrer, ou contraire aux règles du projet |

Elle cite les **modules** concernés : `moteur_backtest`, `risk_guardian`, `validation_recherche`, `audit_ea`, `simulations_externes`, `robots_mt5` (robots de recherche, jamais le robot démo), `donnees`, `bibliotheque`. Elle n'est **jamais proposée automatiquement** : une personne la fixe à la validation, avec une raison écrite. « Utile » ne veut jamais dire « à installer » : un code tiers est réécrit chez nous, jamais exécuté.

### Comment la priorité est proposée
La proposition automatique ne regarde que des signaux de règles (entrée, stop, objectif, clôture), les signaux de promotion (« commente », « DM », « lien en bio ») et les expériences déjà faites sur le même concept. Une personne la confirme ou la change, avec une raison écrite. Une réévaluation passe par `assess`, qui garde l'évaluation précédente et ne change jamais le statut.

## Tests
`quant/tests/test_research_library.py`, lancés avec `pnpm quant:test`. Ils couvrent la cohérence du catalogue, l'index généré, l'intégrité des sources, l'import de bout en bout, les doublons, le refus des exécutables, l'absence d'effet des gains annoncés et les règles de statut.
