# C-LLM-TRADING-AGENT — Agent IA relié à un compte ou à une plateforme de trading

Fiche conceptuelle commune : chaque source garde sa propre fiche ; celle-ci compare les variantes et rassemble ce que le projet sait déjà. **Une expérience n'est pas dupliquée : elle se rattache ici.**

## Définition
Un modèle de langage reçoit des outils (skills, connecteurs MCP, shell) qui lui permettent de lire des données et, selon les droits, de préparer ou d'envoyer des ordres.

## Variantes rencontrées
| Ressource | Accès | Validation humaine | Mode par défaut |
|---|---|---|---|
| RL-0004 | clé MCP d'une plateforme crypto | **non mentionnée** | inconnu |
| RL-0005 / RL-0006 | serveur MCP d'Alpaca, via `trader-broker` | **oui, deux « yes »** et un contrôle de risque | paper trading |
| RL-0007 | portefeuille Ethereum généré par l'agent, shell, transactions | **aucune** (autonome) | réel |
| RL-0011 | TradingView Desktop par son port de débogage (CDP) : lecture du graphique, Pine, Strategy Tester, Replay, JavaScript arbitraire dans la page | **aucune** : les actions s'appliquent immédiatement | pas d'outil d'ordre, mais le panneau de trading reste atteignable si un courtier est connecté |

## Ce que le projet a déjà mesuré
- **Règle du projet** (`AGENTS.md`, règle 1) : aucun ordre, aucune connexion à un courtier, aucun identifiant stocké. Ce concept est donc documenté, **jamais mis en œuvre** sans décision écrite du propriétaire.
- Risque propre : un texte lu par l'agent peut l'influencer (injection), et une erreur d'interprétation devient un ordre.

## Expériences
aucune.

Les ressources liées sont tenues à jour dans `catalog.json` et `INDEX.md`. Un résultat négatif n'est jamais effacé.
