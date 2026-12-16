# EXP-0019 — remplacer 2a par une version robuste aux régimes : protocole fixé le 2026-12-16, avant calcul

**Statut : recherche. Rien n'est adopté ici.** Une adoption demande un nouveau contre-audit **et** l'accord du propriétaire. Données synthétiques seulement.

## Idée, fixée par la cause trouvée et non par les chiffres
Garder la barre de 2a (maximum attendu parmi N essais sans talent) mais mesurer l'incertitude de la moyenne par **blocs longs**, ce qui tient compte de la dépendance dans le temps. Avec B blocs de même longueur, t est la moyenne des blocs divisée par son erreur type ; sa probabilité est lue dans la loi de Student à B − 1 degrés, puis convertie en écart normal z. Un essai passe si t (Newey-West) ≥ 2,5 **et** Φ(z − z*) ≥ 0,90, avec z* = (1 − γ)Φ⁻¹(1 − 1/N) + γΦ⁻¹(1 − 1/(N·e)).

## Candidats, trois et pas un de plus
R20 (blocs d'environ 63 jours), R60 (21 jours), R120 (10 à 11 jours).

## Étape 1, choix (graine 5001, 1 000 mondes par case, N = 378, T = 1 260)
Cases : indépendants ; autocorrélation 0,1 et 0,2 ; régimes commun et par essai (persistance 0,98) ; coûts dispersés ; Student à 3 degrés. Détection : un seul essai de Sharpe 2, les autres nuls.
On retient le candidat dont **toutes** les cases ont ≤ 5 % de faux gagnants et dont la détection est la plus haute. Si aucun ne convient, l'expérience s'arrête.

## Étape 2, confirmation (graine 7001, 2 000 mondes par case, une seule fois, candidat retenu seulement)
Cases nouvelles : persistance 0,95 et 0,99 ; autocorrélation 0,15 ; N = 50 et 1 532 ; trades sur 5 % des jours ; saut de moyenne unique au milieu de l'échantillon (espérance totale nulle).
**Réussite :** ≤ 5 % partout et détection d'un Sharpe de 2 ≥ 50 % à N = 378. Sinon, échec publié et protocole d'origine conservé.

## Hors de portée
Le krach rare (5,7 à 100 % de faux gagnants avec 2a) **ne peut pas** être corrigé par un test sur les rendements. Il relève de l'auditeur de risques extrêmes (EXP-0018), qui a un droit de veto.

## Attente écrite d'avance
Avec 5 ans et 378 essais, l'arbitrage sera dur : plus de robustesse coûte de la détection. Un échec sur la détection est probable pour R20.

---

# Résultat de l'étape 1, 2026-12-16 : **échec, l'expérience s'arrête ici**
Source : `robust_select.json`.

| Candidat | Pire taux de faux gagnants (case) | ≤ 5 % partout | Détection d'un Sharpe de 2 isolé |
|---|---|---|---|
| R20 | 1,9 % (régimes par essai) | oui | **21,4 %** |
| R60 | 5,6 % (régimes par essai) | non | 45,9 % |
| R120 | 9,9 % (régimes par essai) | non | 51,7 % |

- R20 est le seul candidat recevable, mais il manquerait environ quatre bonnes stratégies sur cinq. Il ne peut pas atteindre les 50 % exigés à l'étape 2. **Celle-ci n'a donc pas été lancée**, ce qui s'écarte de la lettre du protocole : l'étape 2 aurait dû suivre le choix de R20. La raison est que son critère de détection porte sur la même case que l'étape 1, et que 21,4 % sur 1 000 mondes en est trop loin pour être un hasard.
- **Le protocole d'origine reste en vigueur.**
- **Ce que cela apprend :** avec cinq ans de données et 378 essais, aucun des trois réglages ne protège des régimes tout en gardant une bonne détection. Le remède est dans les données (historique plus long) ou dans la discipline (moins d'essais, mieux choisis), pas dans un seuil plus souple.
