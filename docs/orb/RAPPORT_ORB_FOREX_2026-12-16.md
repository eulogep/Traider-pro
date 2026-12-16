# ORB sur le Forex — rapport du 2026-12-16 (EXP-0020)

**Conclusion : aucune stratégie ORB n'est retenue sur le Forex.** 108 essais sur EUR/USD et USD/JPY ; 0 candidat. Aux coûts stressés, qui servent au verdict, une seule configuration sur 54 est positive pour chaque paire ; aux coûts sévères, aucune. Tout est en simulation ; aucun ordre n'a été envoyé.

Ce rapport complète `RAPPORT_ORB_2026-12-16.md`, qui portait sur l'or, BTC et ETH et notait « le Forex n'a pas été testé ». Cette limite est levée pour deux paires.

## 1. Ce qui a été mesuré, et ce qui ne pouvait pas l'être
| | Prévu au mandat | Fait |
|---|---|---|
| EUR/USD | oui | **oui**, 2017 |
| USD/JPY | oui | **oui**, 2019 |
| GBP/USD | oui | **non** : aucun export M1 n'existe sur cette machine |
| Filtre d'actualités | oui | **non testable** : calendrier 2020-2024, données 2017 et 2019 |

Les deux fichiers utilisés sont les seuls exports Forex présents : `export_EURUSD_M1_20170101_20171231.csv` et `export_USDJPY_M1_20190101_20191231.csv`, de même provenance que l'or (Strategy Tester, serveur MetaQuotes-Demo), lus sans les modifier et vérifiés par empreinte SHA-256.

**Le spread est observé, pas modélisé** — c'est un progrès par rapport à BTC et ETH : médiane 0,7 pip sur EUR/USD, 0,8 pip sur USD/JPY. Aucune commission n'est modélisée, faute de la connaître : le verdict en est d'autant plus indulgent.

## 2. Limite décisive, écrite avant la mesure
Une seule année par paire, soit environ 250 séances et donc au plus ~250 trades par configuration, contre 1 270 pour l'or. Atteindre t = 2,5 exigerait un avantage par trade environ **2,2 fois plus grand** que sur l'or. Il n'existe aucune période hors échantillon.

Conséquence inscrite dans les hypothèses avant d'ouvrir les données : **ce jeu ne peut produire qu'un rejet ou un résultat non concluant, jamais un candidat.** Le résultat obtenu est un rejet, pas un « non concluant » : les moyennes sont négatives, pas simplement imprécises.

## 3. Méthode
Identique à EXP-0017, code de stratégie inchangé. Range des premières minutes de la séance ouverte à son heure locale ; entrée à la cassure ; une entrée par jour au plus ; stop obligatoire ; objectif 2 fois le risque ; sortie forcée en fin de séance. Plan en étoile : une référence, un seul facteur changé à la fois, plus les deux répliques de la règle publiée. Risque 0,5 % du capital de départ par trade, sans composition.

Séances : Tokyo, Londres, New York. COMEX est retirée, propre à l'or.

## 4. Résultats
### Référence, coûts stressés
| Paire | Séance | Trades | Réussite | Profit factor | Gain moyen par trade | Net | (coûts nominaux) |
|---|---|---|---|---|---|---|---|
| EUR/USD | Tokyo | 247 | 28 % | 0,59 | −0,298 R | −36,8 % | −7,7 % |
| EUR/USD | Londres | 248 | 30 % | 0,73 | −0,195 R | −24,1 % | −3,6 % |
| EUR/USD | New York | 248 | 30 % | 0,79 | −0,151 R | −18,7 % | +7,2 % |
| USD/JPY | Tokyo | 244 | 34 % | 0,77 | −0,147 R | −17,9 % | +10,7 % |
| USD/JPY | Londres | 246 | 19 % | 0,40 | −0,516 R | −63,4 % | −33,7 % |
| USD/JPY | New York | 246 | 26 % | 0,56 | −0,325 R | −40,0 % | −9,4 % |

R = le montant risqué sur un trade. **Les six combinaisons perdent aux coûts stressés.** Deux sont positives aux coûts nominaux, c'est-à-dire en supposant un spread jamais dégradé, aucun glissement et aucune commission.

### Tous les essais
| | EUR/USD 2017 | USD/JPY 2019 |
|---|---|---|
| Essais | 54 | 54 |
| Positifs, coûts nominaux | 14 | 17 |
| Positifs, coûts stressés | 1 | 1 |
| Positifs, coûts sévères | 0 | 0 |
| Meilleur t (il faut 2,5) | 0,20 | 1,30 |
| Meilleur Sharpe annuel | 0,18 | 1,50 |
| Sharpe maximal attendu **par chance** | 2,63 | 4,46 |
| Réussite à 2 pour 1, médiane ; maximum* | 30 % ; 45 % | 28 % ; 43 % |
| Candidats | **0** | **0** |

\* configurations d'au moins 150 trades.

Le point important : sur les deux paires, **le meilleur Sharpe observé est inférieur à celui qu'un tirage au hasard produirait** sur le même nombre d'essais (0,18 contre 2,63 ; 1,50 contre 4,46). Le labo n'a donc pas trouvé moins qu'un seuil exigeant — il a trouvé moins que le hasard.

## 5. L'objectif « 50 % de réussite à 2 pour 1 »
C'est l'objectif de la discussion avec Thybor. Sur 108 configurations, **une seule l'atteint** :

> USD/JPY, séance de Tokyo, range 15 min, entrée au contact, volume relatif ≥ 1,5.
> **55 % de réussite**, 44 trades, net +6,2 % aux coûts stressés.

Trois raisons de ne pas la retenir, toutes écrites avant la mesure :
1. **44 trades.** Son t vaut 1,30 pour un seuil de 2,5 : l'écart au hasard n'est pas démontrable.
2. **−6,2 % aux coûts sévères.** Elle ne survit pas à une dégradation d'exécution.
3. **Le filtre qui la produit divise le nombre de trades par cinq** et n'avait aucun effet stable dans EXP-0017, sur 204 essais et dix combinaisons de marché.

Choisir cette configuration parce qu'elle atteint 55 % serait exactement la faute que le protocole interdit : retenir un réglage d'après son résultat.

Par ailleurs, aucune configuration d'au moins 150 trades n'atteint 50 % sur l'une ou l'autre paire. L'arithmétique de l'objectif reste juste — 50 % à 2 pour 1 donne bien une espérance positive — mais aucune règle testée ne produit ce taux de façon mesurable.

## 6. Les courtes périodes trompent, ici aussi
EUR/USD, séance de Tokyo, référence, coûts stressés :

| 1 jour | 2 jours | 1 semaine | 2 semaines | 1 mois | 3 mois | 6 mois | 1 an |
|---|---|---|---|---|---|---|---|
| +1,0 % | +2,0 % | +2,6 % | +5,5 % | **+7,8 %** | +2,5 % | −4,2 % | **−36,8 %** |

Un mois de backtest aurait montré +7,8 % et un maximum de perte de 1,6 %. L'année entière perd 36,8 % avec une perte maximale de 45,3 %. C'est la combinaison la plus flatteuse à un mois **et** la pire à un an.

## 7. Exécution dégradée (référence, net sur l'année)
| | EUR/USD Londres | USD/JPY Tokyo |
|---|---|---|
| Référence stressée | −24,1 % | −17,9 % |
| Spread × 5 | −90,5 % | −142,9 % |
| Glissement × 10 | −76,2 % | −130,6 % |
| Entrée retardée de 5 min | −23,8 % | −22,8 % |
| Stop exécuté 60 min trop tard | −24,4 % | +0,3 % |
| Déconnexion, sortie 24 h plus tard | −25,5 % | −23,1 % |

La sensibilité au spread est la même que sur l'or : c'est le coût, pas la règle, qui décide.

## 8. Ce que ce rapport ne dit pas
- **GBP/USD n'est pas testé.** Il faudrait un export M1 depuis le terminal, ce que l'agent ne peut pas faire seul.
- **Deux années seulement, et pas les mêmes** (2017 et 2019) : aucune comparaison entre paires n'est possible, et aucun régime de marché n'est couvert deux fois.
- **D10 n'est pas satisfait, il est non évalué** : l'auditeur de risques extrêmes rend « INSUFFISANT » sur les 108 essais, faute d'hypothèse de choc définie pour le Forex. À lui seul, ce point interdit tout candidat, indépendamment des chiffres ci-dessus.
- **Rien n'est réfuté de l'article de 2024.** Son gain vient du choix quotidien de 20 actions parmi ~7 000 ; sur une paire unique, ce moteur n'existe pas.
