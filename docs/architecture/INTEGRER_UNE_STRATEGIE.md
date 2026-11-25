# Intégrer une nouvelle stratégie : mode d'emploi

Le **développement technique** comprend les étapes 1 à 4. Il ne prouve rien sur la rentabilité. La **validation financière** comprend les étapes 5 et 6. Elle est indépendante et ne commence qu'avec un protocole commité.

| Étape | Commande ou fichier | Résultat |
|---|---|---|
| **1. Import** | `cd quant && PYTHONPATH=src .venv/bin/python scripts/ato_intake.py <fichier> --title "<nom>" --kind pdf\|transcript\|rules\|config\|history\|hypothesis [--register --shared-by "<qui>"]` | `docs/strategies/<nom>/` : `SPECIFICATION.md`, `QUESTIONS.md`, `strategy_stub.py`, `PREREGISTRATION_DRAFT.md`, `intake_report.json`. Avec `--register` : la ressource RL-NNNN dans la bibliothèque (empreinte, copie en lecture seule, fiche à compléter) |
| **2. Lever les ambiguïtés** | envoyer `QUESTIONS.md` à l'auteur ; noter chaque réponse ou hypothèse datée dans `SPECIFICATION.md` | une règle par ligne, sans zone floue cachée |
| **3. Coder les règles** | compléter `strategy_stub.py`. Barres et niveaux fixes → fonction d'intentions de `frontier.strategies`. Futures à marge isolée → `ArmandConfig` et `armand.signals` | une fonction déterministe |
| **4. Tests techniques** | test de causalité (perturber le futur ne change pas le passé), cohérence des niveaux, coûts | `pytest` vert |
| **5. Protocole** | compléter `PREREGISTRATION_DRAFT.md`, le copier en `trading-research-library/06_EXPERIMENTS/EXP-NNNN_….md`, l'ajouter à `catalog.json` (statut `protocole_figé`), **commiter avant tout passage** | horodatage qui fait foi |
| **6. Mesure et verdict** | simulateur existant aux coûts nominal, stressé et sévère, avec placebo (sens au hasard aux mêmes moments) et périodes scellées | statut `rejeté`, `retenu` ou `inconclusif` dans la bibliothèque ; un résultat négatif n'est jamais effacé |
| **7. Seulement si retenue : robot** | règles portées dans `ATO_Frontier_EA` (stratégie), protections inchangées ; `mt5/frontier_tester.py`, `frontier_compare.py`, `frontier_scenarios.py` | comparaison trade par trade avec la simulation, scénarios de protection |
| **8. Seulement si retenue : signaux** | `platform.signals.TradeSignal` → `dry_run(…, adapter=FXMateAdapter(...))` | messages en canal simulé ; fonctions FX Mate non confirmées bloquées |
| **9. Comparaison avec un historique réel**, si l'auteur en a un | `scripts/armand_import_thybor.py <export> --ours <trades.csv>` | taux de rapprochement, écarts d'entrées, de sorties, de volumes, de frais et de résultats |

**Interdits à chaque étape :**
- un ordre sur un compte, réel ou démo, sans autorisation écrite pour cette version, ce compte et cette période ;
- un identifiant dans le dépôt ;
- une règle choisie d'après les résultats ;
- une présentation d'un résultat simulé comme un gain réalisable.
