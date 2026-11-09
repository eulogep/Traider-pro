# Assainissement du dépôt : identifiants du compte démo

**Pour :** le propriétaire du dépôt. **Décision du 2026-11-09 :** nouveau compte MetaQuotes-Demo ; l'ancien compte et ses mots de passe sont **compromis et abandonnés** (option A ci-dessous). Création et vérification du nouveau compte : `mt5/DEMO_ACCOUNT_SETUP.md`. **État :** préparé, non exécuté. Les étapes 1 à 3 et 5 demandent vos droits ou votre décision. Une réécriture d'historique, une suppression de branche ou une demande à GitHub sont irréversibles ou visibles de tous : aucune n'est lancée sans votre accord.

Ce document ne contient aucune valeur. Pour la liste précise des emplacements, lancez le scanner : il ne les affiche jamais.

```bash
python3 mt5/secret_scan.py all      # résumé sans valeur : mt5/results/secret_scan.json (non suivi par git)
python3 mt5/preflight_demo.py       # état de la sécurité dans le contrôle préalable
```

## Ce qui est exposé
| Élément | Où | Remède |
|---|---|---|
| Mot de passe principal et mot de passe investisseur | `.env` d'un commit d'une branche publique, et la référence de sa pull request fermée | ancien compte abandonné (étape 1), puis purge (étapes 3 et 4) |
| Numéro de compte | la même source, un document et un rapport Excel de référence, **dans l'historique de `main`** | devient celui d'un compte abandonné ; pas de réécriture d'historique (étape 5) |
| Les mêmes valeurs, localement | `.env` et les transcriptions de sessions de `~/.claude/projects/…` | étapes 2 et 6 ; hors dépôt, à ne pas partager |

**L'historique public n'est pas le seul endroit.** Les valeurs ont été vues par les outils de cette machine et par des sessions d'assistant. **Seul l'abandon de l'ancien compte rend ces copies inoffensives ; la purge ne fait que les retirer de la vue.**

## Ordre à suivre
### 1. Abandonner l'ancien compte, avant tout (vous)
Créez le nouveau compte et supprimez l'ancien du terminal : `mt5/DEMO_ACCOUNT_SETUP.md`, sections B à D. L'ancien compte n'est plus jamais connecté, ni par vous, ni par le testeur, ni par le robot. Changer son mot de passe n'est pas nécessaire.

Faites-le **avant** tout push : la branche `pilot/ato-gold-0.3` mentionne l'exposition dans sa documentation, et cette mention ne doit pas être publiée tant que l'ancien compte reste enregistré dans le terminal.

### 2. Vider `.env` des identifiants (vous)
Retirez les lignes de compte de `.env`, et n'y écrivez rien du nouveau compte. **Rien dans le code ne les lit** : le terminal utilise le compte déjà connu de lui, et le robot n'a besoin d'aucun identifiant. Conservez les deux clés d'origine.

### 3. Retirer la branche publique (vous)
```bash
git push origin --delete mt5-strategy-tester
git branch -D mt5-strategy-tester     # seulement après avoir vérifié que rien d'utile n'y reste
```
**Vérifié le 2026-11-09 : aucune perte de travail.** `mt5-strategy-tester` ne contient rien de plus que `mt5-tester`, déjà intégrée à `origin/main`, hormis le `.env` exposé et une version plus ancienne de `quant/docs/MT5_TEST_BASELINE_2026.md`. Les résultats de recherche (`mt5/results/`, fixtures, campagnes, branches `experiment/*`, étiquettes `ato-gold-pilot-*`) ne sont touchés par aucune étape de ce document.

Cela ne suffit pas : la pull request fermée garde sa référence `refs/pull/9/head`, et GitHub conserve les commits, encore accessibles par leur empreinte.

### 4. Demander la purge à GitHub (vous)
Depuis [support.github.com](https://support.github.com), section *Sensitive data removal*. Modèle à adapter, sans y coller aucune valeur :

> Repository: eulogep/Traider-pro. Please purge sensitive data from cached views and pull request references: closed pull request #9 and its head ref. The exposed demo account has been abandoned and removed from use. The affected commit hash is provided below. No fork exists at the time of this request.

Ajoutez l'empreinte donnée par le scanner. Le dépôt compte 0 fork au 2026-11-09 : à revérifier juste avant l'envoi avec `gh api repos/eulogep/Traider-pro/forks --jq length`.

### 5. Numéro de compte : option A retenue le 2026-11-09
Un numéro seul ne permet pas de se connecter, et le dépôt public en expose un depuis le 2026-11-05. Deux options :

| Option | Effet | Coût |
|---|---|---|
| **A. Ouvrir un nouveau compte démo (recommandé)** | le numéro publié devient celui d'un compte abandonné ; aucune réécriture d'historique | solde et historique repartent de zéro, ce qui convient à une première session |
| B. Réécrire l'historique de `main` | retire le numéro des deux fichiers | toutes les empreintes changent, tous les clones et les pull requests sont touchés, et les empreintes de référence (`SHA256SUMS`, runs, études) sont à revoir, car le fichier Excel est une référence vérifiée |

**Option A retenue : aucune réécriture d'historique n'est préparée.** Pour mémoire, B devrait se faire sur un clone miroir neuf (`git clone --mirror`), avec `git filter-repo`, jamais dans la copie de travail. Le fichier Excel de référence ne doit pas être modifié à la main : il faudrait le remplacer par un nouvel export, avec mise à jour de `SHA256SUMS` et une décision écrite. **À ne préparer que si vous la demandez.**

Le numéro n'apparaît plus dans les documents courants de la branche `pilot/ato-gold-0.3` (`quant/docs/REFERENCE_V370.md`). Le rapport Excel reste tel quel, en application de la règle d'intégrité.

### 6. Nettoyer les copies locales (vous, après l'étape 1, sans urgence)
- Les transcriptions de sessions de `~/.claude/projects/-Users-eulogemabiala-Desktop-Developer-traider-pro/` contiennent les valeurs : ne pas les partager. Supprimez-les quand vous le souhaitez, elles ne servent pas au dépôt.
- Les worktrees `traider-pro-v02` et `traider-pro-v03` gardent l'ancienne version de `REFERENCE_V370.md`. Ces branches ne sont pas publiées.

### 7. Vérifier
```bash
python3 mt5/secret_scan.py all
git ls-remote origin | grep -E 'mt5-strategy-tester|refs/pull/9' || echo "références retirées"
```
Attendu après les étapes 1 à 4 : ancien compte supprimé du terminal ; mot de passe et mot de passe investisseur absents de toute référence accessible et de `.env`. Le scanner cherchant aussi dans l'historique local, il continuera de les trouver tant que les objets locaux n'auront pas été purgés par git : ce n'est pas une nouvelle fuite.

## Éviter que cela se reproduise
1. **Jamais de `git add -A`.** Indexer par chemin, relire `git diff --cached --name-status`, puis `python3 mt5/secret_scan.py staged`, et commiter dans une commande séparée.
2. **Ne jamais écrire un identifiant dans un fichier du dépôt, même ignoré.** MT5 le garde déjà.
3. **Renommer les rapports MT5 avant de les citer ou de les importer :** le nom proposé par défaut contient le numéro de compte, et l'export Excel aussi.
4. **Facultatif :** activer *Secret scanning* et *Push protection* dans les réglages GitHub du dépôt. Cette protection ne reconnaît pas forcément un mot de passe MT5 : elle ne remplace pas le point 1.
