# Règle d'adoption de la correction 2a — fixée le 2026-12-16, avant lecture du contre-audit

**Mandat :** propriétaire, 2026-12-16 : « intégrer 2a après un contre-audit indépendant » ; « si le contre-audit échoue, conserver le protocole actuel et documenter les causes ».
**État au moment d'écrire :** le contre-audit est lancé, aucun de ses chiffres n'est connu. L'auditeur est un modèle différent de celui qui a conçu 2a. Il écrit son propre simulateur avant de lire celui d'EXP-0016, avec ses propres graines. Il travaille sur données synthétiques seulement.

## Définition soumise à l'audit
2a garde D2 tel quel (t de Newey-West ≥ 2,5 **et** Sharpe déflaté ≥ 0,90, N = tous les essais du jeu) et remplace une seule quantité : la variance des Sharpe entre essais. Observée dans la version d'origine, elle devient **1/T**, la variance d'un Sharpe estimé sur T jours quand le vrai Sharpe est nul.

## Cases du domaine central (T = 1 260 jours)
N ∈ {10 ; 50 ; 378 ; 1 532} ; trades sur au moins 5 % des jours ; autocorrélation journalière ≤ 0,1 ; changements de régime à moyenne nulle ; coûts dispersés ; asymétrie positive ; pertes rares visibles dans l'échantillon (au moins une tous les 250 jours).

## Règle
1. **Adoption** si, dans toutes les cases centrales simulées, le taux de mondes avec un faux gagnant est ≤ 5 % (estimation ponctuelle ; « à la limite » si l'intervalle de Wilson contient 5 %), **et** si la détection d'un Sharpe de 2 est ≥ 50 % à N = 378, **et** si l'audit ne trouve aucun défaut d'implémentation qui change un verdict.
2. **Hors du domaine central** (moins de 5 % de jours actifs, autocorrélation ≥ 0,2, krach plus rare que l'échantillon), un dépassement n'annule pas l'adoption : il devient une **condition d'éligibilité écrite** de l'évaluateur V2, ou un cas que l'auditeur de risques extrêmes doit couvrir.
3. **Refus** si une case centrale dépasse 5 % au-delà de l'incertitude, si la détection échoue, ou si un défaut change un verdict. Le protocole d'origine reste alors en vigueur.
4. Aucun seuil (2,5 ; 0,90 ; 1/T) n'est retouché au vu de ces chiffres.

## Vérification formelle des anciens essais
Les 1 532 essais enregistrés sont rejugés avec 2a depuis leurs séries journalières, dont l'empreinte est contrôlée. **Le résultat ne change aucun verdict officiel** : il vérifie seulement l'affirmation « aucun ancien essai ne passerait ».

---

# Décision — 2026-12-16, après le contre-audit : **2a n'est PAS adoptée**

Le protocole d'origine (D2 = t ≥ 2,5 et Sharpe déflaté ≥ 0,90 avec la variance observée) **reste en vigueur**. 2a reste une lecture exploratoire.

| Case centrale | Faux gagnants avec 2a | Plafond | |
|---|---|---|---|
| Essais indépendants, N = 10 à 1 532 | 0,1 à 1,9 % | 5 % | tenu |
| Trades sur 5 ou 10 % des jours | 0,5 % | 5 % | tenu |
| Autocorrélation 0,1 | 2,4 % | 5 % | tenu |
| Coûts dispersés ; asymétrie positive | 0 % | 5 % | tenu |
| **Régimes à moyenne nulle** (commun ; par essai) | **9,3 % ; 20,0 %** | 5 % | **dépassé** |
| **Krach visible, 1 par 250 jours** (la moitié ; presque toute la variance) | **5,7 % ; 91 %** | 5 % | **dépassé** |
| Détection d'un Sharpe de 2 isolé, N = 378 | 62 % | ≥ 50 % | tenu |

- **L'auditeur concluait « confirmé sous conditions ».** La règle écrite avant ses résultats est plus stricte : les régimes sont dans le domaine central. C'est la règle qui tranche.
- **Contrôle croisé** (`contre_audit_2a/controle_croise.py`, code du projet, autres générateurs, autre graine) : 22,0 % en régimes, 8,0 % à autocorrélation 0,2, 0,2 % sur essais indépendants. Même conclusion.
- **Cause.** La formule mesure l'incertitude du Sharpe comme si les journées étaient indépendantes. Quand la moyenne change par périodes, l'incertitude réelle est plus grande. La variance observée entre essais (version d'origine) absorbe une partie de cet effet ; 1/T l'ignore.
- **Ce que l'audit corrige dans EXP-0016.** La détection de 72 % à un Sharpe de 2 supposait une famille de 30 bons essais. Pour **un seul** bon essai, elle est de 62 % à N = 378 et de 44 % à N = 1 532. Les scénarios n'avaient ni régime de moyenne ni autocorrélation au-dessus de 0,1.
- **Vérification des anciens essais** (`recheck_2a.json`) : **0 sur 1 532** passerait avec 2a ; meilleur Sharpe déflaté 0,33 pour un seuil de 0,90. Ce refus ne prive donc aucune stratégie connue.
- **Aucun ancien rapport, verdict ou fichier scellé n'est modifié.**
