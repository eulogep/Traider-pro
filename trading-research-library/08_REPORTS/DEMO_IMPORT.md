# Démonstration d'import, 2026-11-11

Exécutée sur une **copie temporaire** de la bibliothèque, supprimée ensuite : le catalogue réel ne contient pas ce fichier fictif. Elle se refait avec les tests automatisés `quant/tests/test_research_library.py`, notamment `test_import_demo_end_to_end` et `test_priority_and_technical_utility_are_two_separate_assessments`.

**Refaite le 2026-11-11, après l'ajout de l'utilité technique.** `validate` exige désormais `--utility` et `--utility-reason`, et la commande `assess` a été ajoutée. La première version de cette démonstration est dans l'historique git.

Fichier importé : `examples/demo_transcription.txt`. **Il est fictif**, écrit pour l'essai, et ne vient d'aucune vidéo. Il contient volontairement une règle proche de RL-0002 et une performance spectaculaire.

Ce que montre la sortie ci-dessous, copiée telle quelle :

| Contrôle | Résultat observé |
|---|---|
| Concepts déjà connus | RL-0001 et RL-0002, plus les expériences rejetées EXP-0001 et EXP-0003 |
| Affirmation « ninety five percent win rate … 12,000 dollars » | extraite, marquée non vérifiée, **sans effet sur la priorité** |
| Second import du même fichier | refusé (doublon exact) |
| Validation d'un brouillon non relu | refusée |
| Utilité technique sans raison écrite | refusée |
| Réévaluation de l'utilité | acceptée, évaluation précédente conservée, statut inchangé |
| Statut `retenu` sans test | refusé |
| Copie de la source modifiée | détectée par `verify` |

```text
$ library.py verify            # état de départ
bibliothèque cohérente

$ library.py dupes --file examples/demo_transcription.txt
doublon exact : aucun
concepts reconnus : C-LIQUIDITY-SWEEP, C-SESSION-EFFECTS
ressources sur les mêmes concepts : RL-0001, RL-0002

$ library.py add --file examples/demo_transcription.txt --title "Démo : balayage du haut asiatique à l'ouverture de Londres" --shared-by test
RL-0011 ajoutée à l'inbox : 00_INBOX/RL-0011.md (brouillon)
  empreinte : 77e919496fb1cd7fde996863a409f5cfc3af45fac3f426b17992d1ed75dbf0f4
  proposition : catégorie strategies, priorité P2, marchés metaux, concepts C-LIQUIDITY-SWEEP, C-SESSION-EFFECTS
  - règles explicites détectées (entry, stop, target) : formalisation possible
  - concept déjà testé : EXP-0001, EXP-0003 ; relire ces résultats avant toute nouvelle expérience
  - 1 affirmation(s) de performance non vérifiée(s) : aucun effet sur la priorité
  ressources proches : RL-0001, RL-0002
  ensuite : compléter la fiche, retirer la marque BROUILLON, puis `validate RL-0011 --category … --priority … --utility … --utility-reason …`

$ library.py add --file examples/demo_transcription.txt --title "même fichier"        # doublon exact
refusé : doublon exact de RL-0011 : rien n'est importé
(code de sortie 2)

$ library.py validate RL-0011 --category strategies --priority P2 --utility faible --utility-reason "démo"     # fiche encore marquée BROUILLON
refusé : la fiche est encore un brouillon : la relire, la compléter et retirer la marque BROUILLON
(code de sortie 2)

# une personne relit la fiche, la complète et retire la marque BROUILLON (simulé ici)
$ library.py validate RL-0011 --category strategies --priority P3 --market metaux --utility faible --utility-reason "fichier fictif : rien à intégrer"
RL-0011 indexée : 01_STRATEGIES/RL-0011.md, P3, utilité faible, analysé

$ library.py validate RL-0011 --category strategies --priority P3 --utility moyenne      # utilité sans raison écrite
usage: library.py validate [-h] --category CATEGORY --priority PRIORITY
                           --utility UTILITY --utility-reason UTILITY_REASON
                           [--module MODULE] [--status STATUS]
                           [--reason REASON] [--market MARKET] [--topic TOPIC]
                           id
library.py validate: error: the following arguments are required: --utility-reason
(code de sortie 2)

$ library.py search --concept C-LIQUIDITY-SWEEP
RL-0001  P2  moyenne  analysé      strategies       inconnu            Reel : Liquidity Sweep, change of character, break of structure, fair value gap
RL-0002  P2  moyenne  formalisé    strategies       metaux, forex      Reel : balayage asiatique du haut ou du bas de New York, puis retournement (or)
RL-0011  P3  faible   analysé      strategies       metaux             Démo : balayage du haut asiatique à l'ouverture de Londres
3 ressource(s)

$ library.py assess RL-0011 --utility nulle --reason "réévaluation de démonstration"
RL-0011 : priorité P3, utilité nulle (aucun module) ; statut inchangé : analysé ; évaluation précédente conservée

$ library.py search --utility nulle
RL-0003  P4  nulle    analysé      bots_platforms   crypto             Reel : « Night Shift », scanner nocturne de jetons crypto
RL-0004  P4  nulle    analysé      ai_tools         crypto             Reel : connecteur Claude – plateforme crypto par MCP
RL-0005  P4  nulle    analysé      ai_tools         inconnu            Reel : « skill trader », onze skills Claude pour le day trading
RL-0011  P3  nulle    analysé      strategies       metaux             Démo : balayage du haut asiatique à l'ouverture de Londres
4 ressource(s)

$ library.py status RL-0011 retenu        # jamais retenue sans test
refusé : retenu exige le statut testé et une expérience au verdict retenu avec son résultat : rien n'est validé sans test
(code de sortie 2)

$ library.py verify
bibliothèque cohérente

# une source modifiée est détectée (simulé : on ajoute un caractère à la copie)
$ library.py verify
PROBLÈME : RL-0011 : SOURCE MODIFIÉE, empreinte différente de 77e919496fb1cd7f
1 problème(s)
(code de sortie 1)
```
