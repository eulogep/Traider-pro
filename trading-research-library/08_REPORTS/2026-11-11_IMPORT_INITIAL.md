# Import initial : cinq vidéos, deux dépôts, 2026-11-11

**Pour :** le propriétaire. **Aucun backtest, aucun ordre, aucune installation.** Le robot ATO Gold Pilot 0.3.1 Demo n'a pas été touché.

## Audit préalable
| Dossier | Contenu | Décision |
|---|---|---|
| `docs/knowledge/` | KB-001 et KB-002 : sources confrontées au code, avec leurs décisions | **gardé tel quel** ; référencé par RL-0009 et RL-0008 |
| `docs/research/` | dossier Hermes du 2026-11-08 (171 fichiers, non suivi par git) | **gardé tel quel** ; référencé par RL-0008 |
| `mt5/` | protocoles et résultats négatifs : v0.2 S1-S3, v0.3 H1 et H3, robots commerciaux, Donchian | **référencés** par EXP-0001 à EXP-0007, chiffres recopiés à l'identique |
| `reels_instagram_et_transcriptions/` | cinq vidéos, cinq transcriptions et une synthèse, non suivis par git | transcriptions importées par l'outil, vidéos enregistrées par leur empreinte seulement |

**Disponibilité des sources.** Les cinq transcriptions étaient présentes, identiques à celles de `~/Movies/Thybor /reels_instagram_et_transcriptions/`. Pour les deux dépôts GitHub, rien n'a été téléchargé : seuls le README, l'arborescence et, pour `day-trader-skill`, quatre `SKILL.md` ont été lus par l'API, en lecture seule. **Le code des dépôts n'a pas été lu ni exécuté** : les fiches le disent.

## Les sept ressources
| Id | Ressource | Priorité | Raison principale |
|---|---|---|---|
| RL-0001 | sweep, CHoCH, BOS, FVG | **P2** | règles plus explicites que la moyenne, six définitions à figer |
| RL-0002 | balayage asiatique de l'extrême de New York, puis retournement (or) | **P2** | testable sur nos données ; stop et objectif absents ; deux idées voisines déjà rejetées |
| RL-0003 | « Night Shift », scanner crypto nocturne | P4 | aucune règle ; contenu promotionnel |
| RL-0004 | connecteur Claude – plateforme crypto (MCP) | P4 | aucune stratégie ; connexion interdite par les règles du projet |
| RL-0005 | vidéo « skill trader » | P4 | redondante avec RL-0006, et contredite par lui |
| RL-0006 | dépôt `day-trader-skill` | P3 | aucun avantage revendiqué ; rejeu des issues et garde-fous à réécrire |
| RL-0007 | dépôt `automaton` | P4 | agent autonome doté d'un portefeuille : hors périmètre |

**Aucune ressource n'est classée P1.** Aucune ne fournit des règles complètes : stop, objectif, fenêtre et définitions manquent partout.

## Ce qui ressort
1. **RL-0002 recoupe nos résultats négatifs.** Deux hypothèses sur la séance asiatique de l'or ont déjà été rejetées (EXP-0001 et EXP-0003). RL-0002 en propose une troisième, de sens opposé à EXP-0003 : se retourner après le balayage au lieu de suivre la cassure. Elle tombe à l'heure où, sur notre serveur, le spread double et où aucune exécution n'est possible entre 23:00 et 23:59. Une expérience est **proposée**, pas lancée : EXP-0008.
   *Correction du 2026-11-11, après la comparaison règle par règle demandée par le propriétaire :* « de sens opposé à EXP-0003 » est inexact. S3 suivait la cassure du range asiatique pendant Londres ; EXP-0008 prend un autre niveau (fin de New York la veille), à un autre moment (l'Asie), et se retourne. Le détail est dans la fiche d'EXP-0008.
2. **Les performances annoncées ne valent rien en l'état** : 90 % de gain, 80 000 $ en six mois, 1 500 → 8 000 $ en une nuit, 40 000 → 230 000 $ en trois mois. Aucune ne vient avec des règles complètes, des coûts ou un test hors échantillon. Elles sont citées dans les fiches, sans effet sur les priorités.
3. **La vidéo RL-0005 contredit sa propre source.** Elle promet des « trades gagnants automatiquement » ; le dépôt qu'elle présente conclut « close to a coin flip », exige deux « yes » humains avant un ordre et paper-trade par défaut.
4. **Trois ressources sur sept relient une IA à un compte.** RL-0004 et RL-0007 le font sans validation humaine. Le projet l'interdit, et ces fiches expliquent pourquoi.

## Décisions qui vous reviennent
1. **Formaliser EXP-0008 ?** Il faudrait figer les neuf points de sa fiche, puis autoriser un backtest. Ce n'est pas autorisé aujourd'hui.
2. **Publier les transcriptions brutes ?** Elles sont locales par défaut, car ce sont des contenus de tiers sur un dépôt public. Les fiches n'en citent que de courts extraits.
3. **Revoir les priorités :** ce sont mes propositions argumentées, modifiables.
4. **Les vidéos et le zip de `~/Documents`** restent où vous les avez mis : la bibliothèque ne les déplace pas.
