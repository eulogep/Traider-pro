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
