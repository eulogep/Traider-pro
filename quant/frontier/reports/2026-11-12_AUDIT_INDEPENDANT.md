# Opération Frontier — audit indépendant du laboratoire (2026-11-12)

**Qui :** un agent distinct de celui qui a écrit le code, sans accès aux données réelles, au registre ni aux rapports. Il n'a travaillé que sur des données synthétiques. **Verdict : aucun défaut critique.** Pas de fuite vers le futur sur les 378 configurations de l'or ; simulateur arithmétiquement correct.

## Constats et suites
| # | Gravité | Constat | Sens du biais | Suite |
|---|---|---|---|---|
| 1 | Haute | Le critère D2 est infranchissable quand les coûts dispersent les moyennes des essais : une stratégie de Sharpe net réel 2,0 n'y passait dans aucun monde simulé | pessimiste, aucun faux positif | **non corrigé** : relève du protocole, proposé dans l'écart n° 2 |
| 2 | Haute | La garde des périodes scellées laissait mesurer toute une grille sur SEL avec un gel vide | optimiste dès que SEL aurait été touchée | **corrigé** : gel complet exigé avant ouverture, un passage par candidat, 3 candidats au plus par jeu, une grille ne tourne que sur DEV, la période de stress est gardée aussi |
| 3 | Moyenne | Le plateau D5 compte le sens opposé comme voisin : inatteignable pour 42 configurations sur 378 | pessimiste | **non corrigé** : proposé dans l'écart n° 2 |
| 4 | Moyenne | Le placebo à sens aléatoire ne contrôle pas la dérive : une règle acheteuse sans talent passe D4 dans 8 à 12 % des cas sur un marché haussier | optimiste pour les règles acheteuses | **non corrigé** : proposé dans l'écart n° 2 |
| 5 | Moyenne | Le portefeuille n'est pas un seul livre : un actif pèse 100 % quand il cote seul et un tiers quand trois cotent ; le placebo n'a pas les mêmes poids ; le nombre d'essais devrait se cumuler sur les quatre jeux | inconnu sur les rendements, optimiste sur N | **EXP-0011 est à refaire** ; son verdict (aucun candidat) n'en dépend pas |
| 6 | Moyenne | Séries journalières sans empreinte, réservation en double acceptée, grille modifiée puis recommitée acceptée | — | **corrigé** : empreinte enregistrée et vérifiée à chaque lecture (1 512 séries existantes relevées), double réservation refusée, fiche modifiée refusée |
| 7 | Basse | Sur un marché ouvert 24 h sur 24, le jour où New York recule son horloge, une décision pouvait voir 60 minutes en avant | optimiste | **corrigé** : minutes de séance comptées en temps réellement écoulé, contrôle de monotonie |
| 8 | Basse | Horodatage des décisions sur barres de 5 min, intention expirant après la fin des données, nuits de week-end comptées pour la crypto, annualisation sur 252 jours, drawdown ignorant les pertes latentes | mixte | **corrigés** : horodatage et expiration ; **documentés** : les trois autres |
| 9 | Basse | Le Reality Check n'est pas studentisé : sa puissance s'effondre quand beaucoup d'essais sont dominés par les coûts | pessimiste | usage exploratoire seulement ; proposé dans l'écart n° 2 |

## Effet des corrections sur les essais déjà enregistrés
Les essais enregistrés ne sont jamais remesurés : ils restent ce qu'ils étaient. Une **remesure exploratoire, hors registre**, a été faite avec le code corrigé pour savoir si une conclusion changerait (`2026-11-12_REMESURE_EXPLORATOIRE_APRES_AUDIT.json`).

| Jeu | Essais dont le net change | Écart moyen (points de %) | Écart maximal | Positifs avant / après | t ≥ 2,5 avant / après | Meilleur t avant / après |
|---|---|---|---|---|---|---|
| Or | 4 sur 378 | 0,005 | 0,5 | 37 / 37 | 0 / 0 | 2,195 / 2,195 |
| BTC | 245 sur 378 | 0,69 | 12,5 | 98 / 98 | 1 / 1 | 2,672 / 2,672 |
| ETH | 264 sur 378 | 0,70 | 13,8 | 84 / 84 | 1 / 1 | 2,523 / 2,565 |

- **Aucune conclusion ne change.** Les mêmes configurations restent en tête, la bande de bruit reste positive dans 12 cas sur 12 sur BTC et ETH.
- **L'écart individuel n'est pas négligeable sur la crypto** (jusqu'à 14 points sur des configurations à très nombreux trades) : dix journées de changement d'heure suffisent. L'auditeur l'avait estimé négligeable ; la mesure dit qu'il est sans effet sur les conclusions, pas sur chaque chiffre.

## L'estimateur du Sharpe déflaté
L'auditeur a simulé 300 mondes sans aucun avantage brut (378 essais, 5 ans), avec des coûts dispersés :

| Définition de la variance | Seuil obtenu (Sharpe annualisé) | Vrai maximum par chance | Une stratégie de Sharpe net 2,0 passe-t-elle ? |
|---|---|---|---|
| Variance observée des Sharpe nets (protocole d'origine) | 3,5 à 6,1 | 0,6 à 1,0 | jamais |
| Variance des Sharpe bruts | 1,2 à 1,3 | idem | 53 à 73 % des cas |
| Variance théorique 1/T, tous les essais | 1,33 | idem | 53 à 73 % des cas |
| Bootstrap centré | 1,1 à 1,3 | idem | 53 à 73 % des cas |

Faux positifs : 0,7 % au plus, quelle que soit la définition.

**Recommandation de l'auditeur :** variance théorique 1/T avec N = tous les essais du jeu, **en gardant le critère éliminatoire à 0,90**. C'est une constante connue avant tout essai, jamais sous le vrai maximum dans ses simulations, et indépendante des essais ajoutés. Non établi : le texte exact de la publication (non relu), la structure réelle de corrélation des essais, et la validité de 1/T pour des séries journalières avec beaucoup de zéros.

Cette recommandation est **plus stricte** que mon écart n° 1 refusé, qui rendait le critère seulement informatif.
