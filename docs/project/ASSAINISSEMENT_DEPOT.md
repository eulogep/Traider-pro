# Assainissement du dépôt : identifiants du compte démo

**Pour :** le propriétaire du dépôt. **État :** préparé, non exécuté. Les étapes 1 à 3 et 5 demandent vos droits ou votre décision. Une réécriture d'historique, une suppression de branche ou une demande à GitHub sont irréversibles ou visibles de tous : aucune n'est lancée sans votre accord.

Ce document ne contient aucune valeur. Pour la liste précise des emplacements, lancez le scanner : il ne les affiche jamais.

```bash
python3 mt5/secret_scan.py all      # résumé sans valeur : mt5/results/secret_scan.json (non suivi par git)
python3 mt5/preflight_demo.py       # état de la sécurité dans le contrôle préalable
```

## Ce qui est exposé
| Élément | Où | Remède |
|---|---|---|
| Mot de passe principal et mot de passe investisseur | `.env` d'un commit d'une branche publique, et la référence de sa pull request fermée | changement du mot de passe (étape 1), puis purge (étapes 3 et 4) |
| Numéro de compte | la même source, un document et un rapport Excel de référence, **dans l'historique de `main`** | ne disparaît qu'avec une réécriture d'historique ou un nouveau compte (étape 5) |
| Les mêmes valeurs, localement | `.env` et les transcriptions de sessions de `~/.claude/projects/…` | étapes 2 et 6 ; hors dépôt, à ne pas partager |

**L'historique public n'est pas le seul endroit.** Les valeurs ont été vues par les outils de cette machine et par des sessions d'assistant. **Seul le changement de mot de passe rend ces copies inoffensives ; la purge ne fait que les retirer de la vue.**

## Ordre à suivre
### 1. Changer les mots de passe, avant tout (vous)
Dans MT5 : *Outils → Options → Serveur → Changer*, pour le mot de passe principal **et** le mot de passe investisseur. Le terminal conserve le nouveau mot de passe si vous cochez la mémorisation. Ne le notez dans aucun fichier du dépôt.

Faites-le **avant** tout push : la branche `pilot/ato-gold-0.3` mentionne l'exposition dans sa documentation, et cette mention ne doit pas être publiée tant que l'ancien mot de passe est valable.

### 2. Vider `.env` des identifiants (vous)
Retirez les lignes de compte de `.env`. **Rien dans le code ne les lit** : le terminal utilise le compte déjà connu de lui, et le robot n'a besoin d'aucun identifiant. Conservez les deux clés d'origine.

### 3. Retirer la branche publique (vous)
```bash
git push origin --delete mt5-strategy-tester
git branch -D mt5-strategy-tester     # seulement après avoir vérifié que rien d'utile n'y reste
```
Cela ne suffit pas : la pull request fermée garde sa référence `refs/pull/9/head`, et GitHub conserve les commits, encore accessibles par leur empreinte.

### 4. Demander la purge à GitHub (vous)
Depuis [support.github.com](https://support.github.com), section *Sensitive data removal*. Modèle à adapter, sans y coller aucune valeur :

> Repository: eulogep/Traider-pro. Please purge sensitive data from cached views and pull request references: closed pull request #9 and its head ref. The exposed credentials have been rotated. The affected commit hash is provided below. No fork exists at the time of this request.

Ajoutez l'empreinte donnée par le scanner. Le dépôt compte 0 fork au 2026-11-09 : à revérifier juste avant l'envoi avec `gh api repos/eulogep/Traider-pro/forks --jq length`.

### 5. Décider du numéro de compte (vous)
Un numéro seul ne permet pas de se connecter, et le dépôt public en expose un depuis le 2026-11-05. Deux options :

| Option | Effet | Coût |
|---|---|---|
| **A. Ouvrir un nouveau compte démo (recommandé)** | le numéro publié devient celui d'un compte abandonné ; aucune réécriture d'historique | solde et historique repartent de zéro, ce qui convient à une première session |
| B. Réécrire l'historique de `main` | retire le numéro des deux fichiers | toutes les empreintes changent, tous les clones et les pull requests sont touchés, et les empreintes de référence (`SHA256SUMS`, runs, études) sont à revoir, car le fichier Excel est une référence vérifiée |

Si vous choisissez B, opérez sur un clone miroir neuf (`git clone --mirror`), avec `git filter-repo`, jamais dans la copie de travail. Le fichier Excel de référence ne doit pas être modifié à la main : il faudrait le remplacer par un nouvel export, avec mise à jour de `SHA256SUMS` et une décision écrite. **À ne préparer que si vous la demandez.**

Le numéro n'apparaît plus dans les documents courants de la branche `pilot/ato-gold-0.3` (`quant/docs/REFERENCE_V370.md`). Le rapport Excel reste tel quel, en application de la règle d'intégrité.

### 6. Nettoyer les copies locales (vous, après l'étape 1)
- Les transcriptions de sessions de `~/.claude/projects/-Users-eulogemabiala-Desktop-Developer-traider-pro/` contiennent les valeurs : ne pas les partager. Supprimez-les quand vous le souhaitez, elles ne servent pas au dépôt.
- Les worktrees `traider-pro-v02` et `traider-pro-v03` gardent l'ancienne version de `REFERENCE_V370.md`. Ces branches ne sont pas publiées.

### 7. Vérifier
```bash
python3 mt5/secret_scan.py all
git ls-remote origin | grep -E 'mt5-strategy-tester|refs/pull/9' || echo "références retirées"
```
Attendu après les étapes 1 à 4 : mot de passe et mot de passe investisseur absents de toute référence accessible et de `.env`. Le scanner cherchant aussi dans l'historique local, il continuera de les trouver tant que les objets locaux n'auront pas été purgés par git : ce n'est pas une nouvelle fuite.

## Éviter que cela se reproduise
1. **Jamais de `git add -A`.** Indexer par chemin, relire `git diff --cached --name-status`, puis `python3 mt5/secret_scan.py staged`, et commiter dans une commande séparée.
2. **Ne jamais écrire un identifiant dans un fichier du dépôt, même ignoré.** MT5 le garde déjà.
3. **Renommer les rapports MT5 avant de les citer ou de les importer :** le nom proposé par défaut contient le numéro de compte, et l'export Excel aussi.
4. **Facultatif :** activer *Secret scanning* et *Push protection* dans les réglages GitHub du dépôt. Cette protection ne reconnaît pas forcément un mot de passe MT5 : elle ne remplace pas le point 1.
