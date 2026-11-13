# Opération Frontier — classement des stratégies et décision d'éligibilité (2026-11-13)

**Tout est simulation, sur des périodes de développement.** Aucune période scellée n'a été ouverte. Registre : `../registry/trials.jsonl`, 1 532 essais pré-enregistrés, chaîne intacte. Données : serveur MetaQuotes-Demo (or) ; archive publique Binance, CC BY-NC-SA 4.0, usage non commercial (BTC, ETH) ; source : BCE (change).

## Décision d'éligibilité
| Question | Réponse |
|---|---|
| Une stratégie est-elle éligible à un compte réel ? | **Non. Aucune.** |
| Une stratégie est-elle éligible à un essai sur compte démo ? | **Non.** Aucune n'a passé les critères de développement ; aucune n'a donc vu une période scellée. |
| Le robot générique est-il éligible à un compte, même démo ? | **Non.** Il n'a jamais tourné dans le Strategy Tester : l'environnement isolé n'a pas de compte. |
| Le robot générique est-il prêt pour des tests dans le Strategy Tester ? | **Oui** : il compile sans erreur, et sa logique passe 26 tests d'incidents en simulation. |
| Que faudrait-il pour changer ces réponses ? | une stratégie qui passe D1 à D8, puis SEL, puis VAL ; le robot rejoué dans le testeur et comparé trade par trade à la simulation ; les conditions réelles du courtier ; une autorisation écrite |

## Classement des familles testées, par solidité de la preuve
Classement selon le protocole d'origine. « Meilleur t » : meilleure configuration au coût stressé ; le seuil est 2,5, et il faut en plus sept autres critères.

| Rang | Famille | Actifs | Essais | Meilleur t | Verdict | Pourquoi |
|---|---|---|---|---|---|---|
| 1 | Momentum Asie → Londres | or, BTC, ETH | 48 | 2,20 (or) | inconclusif | positif sur l'or avec survie au coût sévère, mais voisins de grille faibles et rien sur la crypto |
| 2 | Bande de bruit, adaptation à stop fixe | or, BTC, ETH | 36 | 2,29 (ETH) | inconclusif, **déclassée** | positive dans 35 cas sur 36, mais la règle publiée (rang 9) ne confirme rien : l'effet tient à la façon de sortir |
| 3 | Balayage de fin de New York pendant l'Asie | or, BTC, ETH | 192 | 2,52 (ETH) | rejeté | une seule configuration au-dessus du seuil, famille indiscernable du hasard, effacée par les coûts sur l'or |
| 4 | Retour à la moyenne Bollinger | or, BTC, ETH | 144 | 2,67 (BTC) | rejeté | ne survit pas au coût sévère, voisins faibles |
| 5 | Tendance sur 7 paires de change, règle publiée | change | 8 | 0,93 | rejeté | 1,6 % par an pour 18 % de drawdown sur la période la plus favorable |
| 6 | Cassure du range d'ouverture | or, BTC, ETH | 324 | 1,35 (or) | rejeté | aucune configuration ne survit au coût sévère |
| 7 | Retour à la moyenne RSI(2) | or, BTC, ETH | 144 | < 1 | rejeté | confirme EXP-0002 |
| 8 | Momentum de fin de séance, Londres → New York | or, BTC, ETH | 72 | < 0,9 | rejeté | négatif dans les deux sens |
| 9 | Bande de bruit fidèle à la publication | or, BTC, ETH | 12 | 0,28 | rejeté | t de −0,71 à +0,28 |
| 10 | Fenêtres horaires, balayages de Londres, extrêmes de la veille | or, BTC, ETH | 174 | < 0 | rejeté | la dérive seulement, ou pire |
| — | Portefeuille à réglage unique | trois actifs | 378 | 2,30 | inconclusif, **mesure à refaire** | l'audit a montré que ce n'était pas un seul livre |

**Lecture.** Sur 1 532 essais, deux configurations dépassent t = 2,5, soit 0,13 %, et douze dépassent 2,0. Le hasard seul en donnerait environ 0,6 % au-dessus de 2,5 : il n'y a donc **pas plus de « bons » résultats que ce que la chance produit**. À l'inverse, 714 essais sont nettement négatifs (t ≤ −2) : les coûts dominent. Les deux premiers rangs sont des pistes, pas des candidats.

## Ce qui est solide, indépendamment des stratégies
| Élément | Preuve |
|---|---|
| Laboratoire | audit indépendant sans défaut critique ; 28 tests ; registre où rien ne se réécrit |
| Moteur de risque | spécification Python testée, portage MQL5 compilé |
| Robot générique | 26 tests d'incidents en simulation, redémarrage en pleine session sans divergence |
| Séparation d'avec la session démo | environnement MT5 isolé, aucune écriture côté démo, binaire démo inchangé |

## Ce qui reste incertain
- **Les coûts.** Ceux de l'or viennent d'un serveur de démonstration ; ceux de la crypto et du change sont modélisés. Voir `mt5/BROKER_CHECKLIST.md`.
- **Le critère de significativité.** L'audit a montré que le Sharpe déflaté du protocole est infranchissable tel qu'écrit. Sa proposition (écart n° 2) attend la décision du propriétaire. Avec elle, le meilleur essai serait à 0,33 pour un seuil de 0,90 : la conclusion ne changerait pas.
- **Les marchés non couverts.** Aucune source de données propre pour les indices, les actions, les ETF et le change intrajournalier.
