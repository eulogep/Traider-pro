# Où en est AI Trader Optimizer — 25 novembre 2026

Thybor, voici le bilan de nos semaines de travail, en clair. **Tous les résultats sont des simulations sur l'historique, jamais des gains réels**, et aucun ordre n'a été passé sur un compte.

## En une page
- **Nous avons testé 617 façons de trader différentes**, en plus de 1 800 mesures. Cela comprend :
  - nos propres robots sur l'or ;
  - tes trois robots commerciaux ;
  - 390 règles de notre laboratoire sur l'or, le bitcoin, l'ether et le change ;
  - la stratégie Armand que tu nous as transmise.
- **Aucune n'a prouvé qu'elle gagne de façon fiable.** Certaines ont gagné en simulation, mais trop peu pour exclure la chance, ou seulement tant que les frais restaient bas, ou seulement pendant un temps.
- **Ce que nous avons appris vaut plus que les résultats eux-mêmes.** Ces enseignements sont écrits et vérifiables (section 3).
- **Nous avons construit des outils qui servent pour la suite :**
  - un robot MetaTrader qui sait se protéger, testé dans MetaTrader ;
  - un système qui transforme un PDF de stratégie en règles testables, en signalant ce qui n'est pas clair ;
  - un module de signaux Telegram compatible FX Mate, en test ;
  - un outil pour comparer l'historique réel de ton agent avec notre reproduction.
- **Rien n'est prêt pour de l'argent réel**, et nous expliquons pourquoi (section 5).

## 1. Ce que nous avons testé
| Quoi | Combien | Résultat |
|---|---|---|
| Nos robots sur l'or (5 idées, puis ATO Gold) | 25 essais dans MetaTrader | tous écartés |
| Tes robots Gold Grid V3.70, X V4.1 et Gold EA | 208 réglages | très positifs en 2023-24, puis liquidés en juillet 2026 |
| Notre laboratoire : 390 règles sur l'or, le bitcoin, l'ether et le change | 1 532 mesures | aucune ne passe nos critères |
| La stratégie Armand V5.2 de ton PDF | 13 versions, puis 27 essais pour comprendre | perd ; archivée |

## 2. Les résultats encourageants, et pourquoi ils ne suffisent pas
- **Un balayage de fin de New York sur l'ether** a gagné 27 % en 4 ans et demi, chaque année. C'est le seul réglage de sa famille à ce niveau : il ressemble à un coup de chance.
- **Une règle sur le bitcoin** gagne 70 % de ses trades, mais elle perd dès que les frais montent un peu.
- **Armand gagne avant les frais**, très peu : +0,04 % de mouvement de prix par trade. Les frais coûtent trois fois plus, et il trade 27 fois par jour.
- **Tes robots à grille ont gagné presque tout le temps**, jusqu'au jour où une seule perte a effacé des mois de gains.

## 3. Ce que nous avons appris, et qui reste vrai pour toute stratégie
1. **Plus une stratégie trade souvent, plus les frais décident du résultat.** Il faut d'abord comparer ce qu'un trade rapporte avant frais à ce qu'il coûte.
2. **Gagner quelques jours ou quelques semaines ne prouve rien.** Armand a autant de journées gagnantes qu'une stratégie qui choisit son sens à pile ou face, et le hasard a lui aussi ses journées à +30 %.
3. **Un levier ×30 laisse très peu de marge.** Un stop à 1,2 % est proche du prix de liquidation, et une suite de pertes vide le compte en quelques mois.
4. **Huit cryptos ne font pas huit paris indépendants.** Elles montent et baissent ensemble, si bien que huit positions reviennent presque à une seule, très grosse.
5. **Un simulateur peut se tromper dans l'ordre des événements d'une bougie.** Nous en avons trouvé et corrigé plusieurs cas, chacun avec un test.
6. **À force d'essayer beaucoup de règles, certaines gagnent par chance.** C'est pourquoi nous fixons nos critères avant de regarder les résultats.

## 4. Ce qui est prêt
| Élément | Ce qu'il fait | État |
|---|---|---|
| **Robot ATO Frontier 0.2.0** | robot MetaTrader qui reçoit n'importe quelle stratégie, avec un moteur de protection : taille calculée depuis le stop, limite de perte par jour, arrêt à −10 %, plafond de lots et d'ordres, refus en cas de déconnexion, arrêt d'urgence | **fonctionne dans le testeur de MetaTrader**, identique au centime à notre simulation ; pas encore sur un compte |
| **Intégration rapide** | tu nous donnes un PDF, une vidéo transcrite ou des règles : en quelques minutes, nous avons la liste des règles, des points flous et des questions à te poser | prêt (sur ton PDF Armand, il a trouvé seul les quatre variables non définies et les termes sans seuil, comme « trop loin ») |
| **Signaux Telegram et FX Mate** | publication des signaux, de leurs modifications, des clôtures gagnantes **et perdantes**, et des arrêts d'urgence, sans doublons ni signaux périmés | **en test seulement**, sans canal réel. FX Mate ne documente publiquement que les ordres au marché avec un stop et un objectif ; le reste attend la réponse de leur support |
| **Comparaison avec ton agent** | à partir d'un export anonymisé de ton historique, nous vérifions si notre reproduction d'Armand fait les mêmes trades que toi | prêt (`PROCEDURE_HISTORIQUE_ANONYMISE.md`) |

## 5. Ce qui manque avant de l'argent réel
1. **Une stratégie qui gagne de façon prouvée**, sur des années que nous n'avons jamais regardées. Nous n'en avons pas encore.
2. **Les vraies conditions de Vantage** : quelles cryptos, quels lots minimaux, quel levier, quels frais. Le site refuse nos lectures automatiques : il faudra relever ces informations dans ton terminal.
3. **Les réponses de FX Mate** : format exact des messages, ordres limites, plusieurs objectifs, break-even, clôtures, et la façon dont il calcule la taille des positions.
4. **Plusieurs semaines sur un compte démo**, incidents compris.
5. **Ton accord écrit**, pour une version, un compte et une période.

**Pour avancer avec toi, nous avons besoin de :**
- tes réponses au questionnaire sur Armand (`QUESTIONS_THYBOR.md`) ;
- l'export anonymisé de l'historique de ton agent ;
- les fiches de spécification des symboles crypto de ton compte Vantage ;
- les réponses du support FX Mate.

**Jamais de mot de passe ni de clé d'API** : nous n'en avons pas besoin.
