# Organisation des agents et « Architecture parfaite » : audit du 2026-12-16

**Ce document est un audit et une proposition. Rien n'a été installé, aucun processus permanent n'a été créé, Hermes n'a pas été touché.**

## 1. Décision de principe
Presque tous les rôles demandés sont déjà, ou devraient être, des **fonctions Python déterministes** : coût d'IA nul, testables, rejouables. Un modèle de langage n'est utile que pour lire, rédiger et contredire. Il ne décide jamais d'une taille, d'un risque ni d'un ordre.

| Équipe | Rôles | Forme retenue | État | Coût d'IA |
|---|---|---|---|---|
| Recherche | lire une source, en tirer une hypothèse | agent **à la demande**, sortie = fiche de bibliothèque | existe (`platform/intake`, `trading-research-library`) | par source lue |
| Intelligence de marché | annonces datées, volatilité, séances, volume relatif | fonctions | existe (`orb_lab`) ; sans consensus historique | 0 |
| Décision | proposer sens, stop, objectif | fonction par stratégie | existe ; **aucune stratégie validée** | 0 |
| Validation | critères D1 à D10, risques extrêmes, placebo | fonctions | existe | 0 |
| Contre-audit | chercher l'erreur avec un autre modèle et un autre code | agent **à la demande**, avant toute règle nouvelle | utilisé une fois, avec effet (§ 4) | par audit |
| Exécution et surveillance | moteur de risque, journal, rapprochement, arrêt | fonctions | existe en simulation ; **aucun courtier branché** | 0 |
| Orchestration | lancer, rappeler, résumer | Hermes, par commandes en lecture | **proposé, non branché** | par échange |

Le coût en euros n'a pas été mesuré : aucun montant n'est avancé.

## 2. Les 11 skills de `day-trader-skill` (RL-0006)
Licence MIT. Rien n'a été cloné ni exécuté ; quatre fichiers `SKILL.md` sur onze ont été lus, le reste vient du README. Le dépôt juge lui-même son exemple « close to a coin flip ».

| Skill | Équivalent chez nous | Décision |
|---|---|---|
| scanner | `orb_lab` (séances, range, volume relatif) | déjà couvert pour l'or et la crypto ; un balayage de milliers d'actions exigerait d'autres données |
| news | calendrier CPI, emploi, Fed | couvert pour les dates ; texte d'actualité non repris |
| entry, exit | `orb_lab/strategy.py` | **testé, rejeté** |
| timemachine | placebo et essais enregistrés ; `armand` et Frontier | équivalent plus strict en place |
| budget, risk | `frontier/risk.py` | déjà couvert |
| broker | aucun | **refusé** : mène à un ordre réel si un compte réel est connecté |
| alerts | `platform/signals`, `orb_lab/signals.py` | couvert en simulation |
| analyst, pelosi | aucun | sans objet pour l'or, le Forex et la crypto |

**Forex :** même code possible, mais aucune donnée intrajournalière n'est enregistrée dans le laboratoire Frontier. Non testé.

## 3. « Architecture parfaite » du 23 juillet 2026
**Le document d'origine n'a pas été retrouvé sur ce Mac.** Seules des traces existent : EAES V4.3, EMP V1.0 et la boucle REA (observation, hypothèse, expérience, mesure, comparaison, validation, documentation). L'audit porte donc sur les composants cités, pas sur le document.

| Composant | Accès et licence | Apport possible ici | Décision |
|---|---|---|---|
| Google AI Co-Scientist | service Google, accès progressif sur inscription ([page officielle](https://deepmind.google/blog/co-scientist-a-multi-agent-ai-partner-to-accelerate-research/)) | générer des hypothèses | **non** : les hypothèses ne manquent pas, ce sont les avantages réels qui manquent |
| AlphaEvolve | service Google Cloud ouvert à tous depuis juillet 2026 ([annonce](https://cloud.google.com/blog/products/ai-machine-learning/alphaevolve-is-available-for-everyone)) ; prix non trouvé | optimiser un code mesurable | **non** : dépense à autoriser ; optimiser une règle sur le passé multiplie les essais |
| OpenEvolve | Apache-2.0 | même principe, local | **plus tard**, pour la vitesse du code, jamais pour chercher un gain |
| RD-Agent | MIT ; Linux et Docker | boucle recherche-code | **non** : même risque de multiplier les essais |
| SkillOpt | MIT | améliorer des consignes d'agent | **plus tard**, s'il existe un jeu de test d'agents |
| Graphify | Apache-2.0 | carte des liens du code | **à essayer en premier** si un besoin apparaît : lecture seule, sans lien avec les verdicts |
| TimesFM | code Apache-2.0 ; poids 3.0 non commerciaux | prévision de volatilité | **candidat**, versions ≤ 2.5 seulement, contre une référence simple |

Règle d'essai : une mesure avant, une mesure après, le même jeu de test. Pas de gain mesuré, pas d'adoption.

**Aucune comparaison avant/après n'a été faite pour ces sept composants** : aucun n'a été installé.

## 4. Ce que la boucle REA a réellement apporté
| | Avant | Après |
|---|---|---|
| Correction 2a | recommandée après EXP-0016 | **refusée** : le contre-audit a trouvé 9 à 20 % de faux gagnants en régimes changeants, un cas absent de nos tests |
| Détection annoncée | 72 % | 62 % pour une seule bonne stratégie |

C'est le seul usage d'agent dont la valeur est mesurée dans cette mission.

## 5. Armand V6 MoonX
| Niveau | État |
|---|---|
| Livré | prompt, configuration, changelog et notice, dans le dossier de livraison ; non modifiés |
| Vérifié par lecture | commence en observation ; interdit tout ordre, réel ou démo ; refuse si une donnée du courtier manque |
| Hypothétique | son comportement réel sur MoonX : **jamais exécuté**, aucun accès autorisé à la plateforme |
| Connu | la V5.2, dont V6 reprend les règles, perd nettement dans nos tests |

## 6. Suite proposée, dans l'ordre
1. Un seul pont pour Hermes : lire les rapports et dire ce qui a changé. Aucune écriture.
2. Un contre-audit à la demande avant toute nouvelle règle statistique.
3. TimesFM contre une moyenne mobile de la volatilité, si un besoin précis est écrit d'abord.
