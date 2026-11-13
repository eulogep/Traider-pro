# Sources des fiches d'hypothèses : vérification du 2026-11-13

Les fiches `FH-01` à `FH-83` citent leurs sources de mémoire. Un agent de littérature les a vérifiées **par des sources secondaires** : aucun article n'a pu être lu en entier (fichiers PDF illisibles sans installer d'outil). Les fiches déjà mesurées ne sont pas modifiées : les corrections sont consignées ici.

| Source citée | Vérification | Correction à retenir |
|---|---|---|
| Gao, Han, Li & Zhou (2018), *Market intraday momentum*, JFE 129(2) | confirmée | SPY, 1993-2013 ; la première demi-heure, mesurée depuis la clôture de la veille, prédit la dernière |
| Zarattini & Aziz (2023), *Can Day Trading Really Be Profitable?* | confirmée, document de travail | **porte sur QQQ et TQQQ seulement, pas sur des actions** ; range de 5 minutes, objectif à 10 R : les grilles de FH-01 n'en sont pas une réplique |
| Holmberg, Lönnbark & Lundström (2013), Finance Research Letters 10(1) | confirmée | contrats à terme sur le pétrole brut |
| Zarattini, Aziz & Barbon (2024), *Beat the Market* | confirmée, document de travail, **non relu par des pairs** | recul de 14 jours, multiplicateur 1, marques de 30 minutes, sortie sur bande et VWAP, clôture en fin de séance : conforme à FH-81 à FH-83. Résultats publiés tous en échantillon ; aucune réplication indépendante trouvée |
| Bailey & López de Prado (2014), *The Deflated Sharpe Ratio*, JPM 40(5) | confirmée ; phrase de définition non retrouvée | de mémoire : variance des Sharpe estimés des essais, N = nombre d'essais **indépendants** |
| White (2000), Econometrica 68(5) ; Hansen (2005), JBES | confirmées | — |
| Connors & Alvarez (2008) ; Bollinger (2001) | non vérifiées | ouvrages de praticiens, sans valeur de preuve |
| « Liquidity sweeps », « smart money concepts » (FH-02 à FH-05) | recherche faite | **aucune preuve quantitative relue par des pairs** ; seulement des backtests de vendeurs et de forums |
| Moskowitz, Ooi & Pedersen (2012), *Time series momentum*, JFE 104(2) | confirmée | règle publiée **mensuelle** : 12 mois de recul, 1 mois de détention. Critiques : Kim, Tse & Wald (2016) ; Huang, Li, Wang & Zhou (2020) |

## Sources de données : conditions vérifiées
| Source | Verdict | Motif |
|---|---|---|
| BCE, cours de référence de l'euro | **utilisable** | réutilisation gratuite en citant la source ; cours indicatifs |
| EIA (pétrole WTI et Brent au comptant) | **utilisable**, y compris commercialement | publications du gouvernement américain, domaine public |
| Archive publique Binance | recherche personnelle seulement | CC BY-NC-SA, pas d'usage commercial ni d'exécution réelle |
| FRED | à éviter | usage personnel, clé d'API obligatoire, clause interdisant le développement de logiciels |
| Tiingo (offre gratuite) | recherche personnelle seulement | « personal use », pas de partage |
| LBMA (prix de l'or) | **interdit** sans licence | licence IBA exigée |
| Dukascopy | **interdit** en téléchargement automatisé | pas de robot sans accord écrit, pas de base de données |
| Stooq, Kraken, HistData, Nasdaq Data Link, Alpha Vantage | incertain | conditions illisibles ou absentes |

**Conséquence :** aucune source propre n'a été trouvée pour les indices, les actions, les ETF, ni pour le change intrajournalier. Ces marchés restent hors du laboratoire tant que le courtier cible ou une source sous licence ne les fournit pas.
