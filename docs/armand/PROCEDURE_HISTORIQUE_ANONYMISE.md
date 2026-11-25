# Transmettre l'historique de ton agent, anonymisé — procédure pour Thybor

**Ce que nous demandons :** un fichier, rien d'autre. **Jamais** de mot de passe, de clé d'API, de code de double authentification ni d'accès à ton compte.

## 1. Exporter
1. Sur la plateforme où tourne ton agent (MoonX ou la bourse derrière), ouvre l'historique des positions fermées ou des trades : « Position history », « Trade history » ou « Closed P&L ».
2. Choisis toute la période où l'agent a tourné.
3. Clique sur « Export » ou « Download », au format CSV de préférence, sinon Excel.

## 2. Anonymiser
Supprime, ou laisse-nous supprimer automatiquement, toute colonne qui t'identifie :
- l'identifiant de compte, UID, ou nom d'utilisateur ;
- l'adresse e-mail ;
- l'adresse de portefeuille ;
- l'adresse IP ;
- le numéro de téléphone ;
- l'IBAN.

Garde les colonnes utiles : dates et heures (avec le fuseau horaire), instrument, sens, prix d'entrée et de sortie, quantité, frais, funding, résultat, levier, marge.

**Notre outil applique ces règles même si tu oublies :**
- **Colonnes d'identification :** il supprime à la lecture les colonnes de compte, d'utilisateur, d'ordre, d'e-mail, de portefeuille, d'adresse, d'IP, de téléphone et d'IBAN, et ne les conserve nulle part.
- **Colonnes d'accès :** il **refuse** un fichier qui contient une colonne de mot de passe, de clé d'API, de jeton ou de clé privée. Rien de ce fichier n'est alors lu ni conservé.

## 3. Envoyer, avec ces quatre informations
1. le fuseau horaire des dates (UTC ou heure de Paris) ;
2. si le résultat est **net** (frais déduits) ou **brut** ;
3. les paramètres réellement utilisés (levier, marge par trade, instruments), et leurs changements éventuels ;
4. le solde de départ, si tu veux bien.

Le fichier reste chez nous. Il n'est publié nulle part, n'entre pas dans le dépôt git et n'est partagé avec personne.

## 4. Ce que nous en faisons
```bash
cd quant
PYTHONPATH=src .venv/bin/python scripts/armand_import_thybor.py <fichier> \
    --ours ../docs/armand/results/armand-v5.2.1/V5.2-ORIG_trades.csv
```
Le rapport `<fichier>.comparaison.json` compare chacun de tes trades à notre reproduction : même instrument, même sens, ouverture à 15 minutes près.

| Comparaison | Ce que cela dit |
|---|---|
| **Signaux** : trades rapprochés, présents chez toi seulement, présents chez nous seulement | si nous déclenchons aux mêmes moments que ton agent |
| **Entrées et sorties** : écarts de prix et d'heure de clôture | si notre POI et nos sorties correspondent aux tiens |
| **Volumes** : écart de quantité | si la règle de taille (4 % de marge × 30) est la même |
| **Frais** | si nos hypothèses de coût sont réalistes pour ta plateforme |
| **Résultats** : même signe, totaux comparés | si notre reproduction gagne et perd comme ton agent |

Si les colonnes de ta plateforme ont des noms inhabituels, l'option `--map` les fait correspondre. Exemple : `--map closed_at="Close Time (UTC)",pnl="Realized P&L"`.

**Si le rapprochement est bon**, notre lecture du PDF est confirmée, et le verdict d'Armand vaut pour ton agent. **S'il est mauvais**, tes réponses au questionnaire (`QUESTIONS_THYBOR.md`) diront quelle règle nous avons mal comprise. Nous rejouerons alors la stratégie corrigée, comme une nouvelle version, sans effacer les résultats actuels.
