# Outils MetaTrader 5 (Strategy Tester uniquement)

Pilote le **Strategy Tester** de MT5 en ligne de commande (build macOS sous Wine) pour tester **nos** stratégies sur
l'historique du serveur, et les comparer au moteur Python. Simulation uniquement.

| Fichier | Rôle |
|---|---|
| `experts/ATO_ExportBars.mq5` | extrait les bougies réelles en CSV (aucune fonction d'ordre) |
| `experts/ATO_Baseline.mq5` | la stratégie de référence, avec les mêmes règles que le moteur Python |
| `experts/ATO_Gold_EA.mq5`, `AtoGoldCore.mqh`, `ATO_GoldCore_Tests.mq5` | notre robot autonome et ses tests : [`ATO_GOLD_EA.md`](ATO_GOLD_EA.md), résultats dans [`ITERATIONS.md`](ITERATIONS.md) |
| `run_tester.py` | compile, écrit la configuration de lancement, lance le testeur, récupère les résultats |
| `experts/ATO_Gold_Pilot.mq5`, `AtoPilotCore.mqh`, `ATO_PilotCore_Tests.mq5` | version de pilotage, même stratégie : [`PILOT_PROCEDURE.md`](PILOT_PROCEDURE.md). Testeur uniquement ; la démo est un correctif non appliqué |
| `run_pilot.py`, `session_report.py` | scénarios, redémarrage, comparaison trade par trade, tableau de suivi HTML |
| `run_gold.py` | ATO Gold EA : scénarios, contrôles de chaque run, comparaison aux robots commerciaux |
| `run_external_ea.py`, `run_grid.py`, `OPTIMIZATION_PLAN.md` | robots du trader pilote dans le testeur, grille de sélection et son plan fixé d'avance |
| `grid_pause.py` | pause et reprise de la grille entre deux essais, avec point de reprise contrôlé |
| `select_grid.py` | applique les critères du plan aux essais enregistrés, en lecture seule |
| `EXPLORATORY_DDVALUE.md` | test exploratoire de `InpDDValue`, séparé de la campagne ; résultats inclus |
| `summarize_external.py`, `summarize_gold.py`, `behaviour.py` | résumé d'un rapport MT5 ; comportement observé d'un robot |
| `compare_engines.py` | compare MT5 et le moteur Python : signaux, trades, résultat |
| `experts/ATO_Gold_Pilot_Demo.mq5`, `demo/AUTHORISED_BINARY.json` | **seul robot autorisé sur un compte** : Pilot 0.3.1 plus le correctif, nouveau compte MetaQuotes-Demo, 2026-11-16 → 2026-11-20 ; `run_pilot.py demo-check` le rejoue dans le testeur |
| `DEMO_PROCEDURE.md`, `demo/` | préparation du lancement sur compte démo |
| `DEMO_ACCOUNT_SETUP.md` | création et vérification du nouveau compte démo sur macOS, calendrier de la session de 5 jours |
| `DEMO_PREFLIGHT.md`, `preflight_demo.py` | contrôle préalable de la session et déroulement dans MT5 ; l'outil lit des fichiers et ne peut rien autoriser |
| `experts/ATO_ORB_Classic.mq5`, `run_orb.py` | prototype ORB (EXP-0017), **testeur uniquement**, famille rejetée : sert à contrôler le moteur Python trade par trade, sur 2020-2024 |
| `secret_scan.py` | recherche des identifiants dans le dépôt, l'historique et les résultats, sans jamais les afficher |
| `V03_CLOSURE.md` | clôture de H1 et H3, périodes encore disponibles |
| `results/` | sorties brutes, régénérables, hors Git |

```bash
# MT5 doit être fermé : le terminal se lance, teste, puis se ferme seul
python3 mt5/run_tester.py compile
python3 mt5/run_tester.py export   --from 2026.01.01 --to 2026.10.31
python3 mt5/run_tester.py baseline --from 2026.01.01 --to 2026.10.31 --model 1   # OHLC M1, quelques secondes
python3 mt5/run_tester.py baseline --from 2026.01.01 --to 2026.10.31 --model 4   # ticks réels, quelques minutes
cd quant && .venv/bin/python ../mt5/compare_engines.py --model 4
```

Dernier résultat : [`../quant/docs/MT5_TEST_BASELINE_2026.md`](../quant/docs/MT5_TEST_BASELINE_2026.md).

## Règles (vérifiées par `quant/tests/test_mt5_experts.py`)
- Les robots refusent de démarrer hors du testeur ; `ATO_Baseline` et `ATO_Gold_EA` revérifient avant chaque ordre.
- `AllowLiveTrading=0` dans la configuration de lancement ; aucun identifiant lu, passé ou stocké : le terminal utilise
  le compte qui y est déjà enregistré.
- Seuls nos robots sont lancés, ainsi que les trois robots du trader pilote, sur accord du propriétaire du 2026-11-08,
  dans le testeur uniquement, sans décompilation ni copie.
- `run_gold.py` refuse de lancer un testeur tant que la grille tourne. La grille laisse le terminal fermé quelques
  secondes entre deux essais : vérifier le terminal seul ne suffit pas. Une grille gelée sans point de reprise est aussi
  refusée.
- `grid_pause.py` ne tue jamais rien et gèle seulement juste après un essai enregistré. Gelée en plein essai, la grille
  pourrait croire à tort à un délai dépassé à la reprise.
- Ajouter un robot est un acte conscient : il faut mettre à jour le test.

## À savoir
- **Fuseau du serveur MetaQuotes-Demo : `Europe/Athens`**, mesuré sur la pause quotidienne (162 reprises sur 166 à 18:00
  heure de New York). Un autre serveur peut avoir un autre fuseau : refaire la mesure avant d'importer ses données.
- **Spread** : une bougie M1 enregistre le spread minimal de la minute. Seul le modèle 4 (ticks réels) reflète le spread
  réellement payé.
- **Dossier des fichiers communs** : il suit l'utilisateur Wine (`drive_c/users/<utilisateur macOS>/…/Common/Files/ATO`).
