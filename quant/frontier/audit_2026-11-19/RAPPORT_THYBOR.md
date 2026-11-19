# AI Trader Optimizer — où en sommes-nous ? (19 novembre 2026)

Thybor, ce document répond à tes questions avec nos propres chiffres. **Tous les résultats sont des simulations sur l'historique, jamais des gains réels.** Le détail, avec les preuves fichier par fichier, est dans `RAPPORT_TECHNIQUE.md`.

## La page à retenir
- **Nous avons testé 1 532 configurations** de stratégies automatiques sur l'or, le bitcoin, l'ether et le change, plus les robots que tu nous as confiés.
- **Environ une sur cinq a gagné de l'argent en simulation**, une fois les frais comptés de façon prudente : 296 sur 1 532.
- **Aucune n'a passé nos tests de solidité.** Leurs gains sont trop faibles par rapport à ce que le hasard produit, ou disparaissent dès que les frais augmentent un peu, ou viennent de quelques trades seulement.
- **Gagner sur quelques semaines ou quelques mois ne prouve rien.** Presque toutes les stratégies perdantes ont eu de bons mois. L'une d'elles était à +50 % après 18 mois, et à −65 % trois ans plus tard.
- **Tes robots à grille ont gagné 80 % de leurs trades,** et ont été positifs 196 fois sur 196 en 2023 et 2024. Puis, en une semaine de juillet 2026, le compte simulé est passé de 67 939 $ à environ 3 000 $.
- **Le robot existe et ses protections fonctionnent en simulation.** Il ne lui manque pas du code : il lui manque une stratégie qui gagne de façon prouvée. Il n'est pas prêt pour de l'argent réel.
- **Le scénario « 50 € → 3 000 € en deux jours » n'a jamais existé.** Le plus fort gain sur deux jours de toutes nos simulations est de +35 %, sur un seul trade, dans une stratégie que nous avons écartée.

## 1. Qu'avons-nous testé ?
| Quoi | Combien | Sur quelle période |
|---|---|---|
| Or : 13 familles de stratégies (cassures d'ouverture, « balayages » de séance, momentum, retours à la moyenne, heures fixes) | 382 configurations | 2020 à 2024 |
| Bitcoin et Ether : les mêmes familles | 382 chacun | mi-2017 à début 2022 |
| Change, 7 paires : suivi de tendance | 8 configurations | 1999 à 2012 |
| Les mêmes réglages sur l'or, le bitcoin et l'ether à la fois | 378 | 2017 à 2024 |
| Nos robots ATO Gold et nos anciennes stratégies S1 à S3, H1, H3 | 25 tests MetaTrader | 2020 à 2026 |
| Tes robots Gold Grid V3.70, Gold Grid X V4.1 et Gold EA | 208 réglages | 2023 à 2026 |

## 2. Quelles stratégies ont gagné ?
Les cinq configurations historiquement les plus intéressantes, en combinant gain, régularité et résistance aux frais :

| # | Stratégie | Marché | Gain simulé, frais prudents | Ce qui l'empêche d'être utilisée |
|---|---|---|---|---|
| 1 | Aller contre le mouvement quand l'Asie dépasse le plus haut ou le plus bas de fin de New York, après confirmation | Ether | +27 % en 4 ans et demi, 6 années positives sur 6 | un seul réglage sur 64 atteint ce niveau ; le reste de la famille ressemble au hasard |
| 2 | Suivre le mouvement de la nuit asiatique pendant la matinée de Londres | Or | +13 % en 5 ans | pas assez de preuve ; près de 3 ans sans nouveau sommet entre 2021 et 2024 |
| 3 | « Bande de bruit » : suivre le prix quand il s'écarte de son mouvement habituel | Or, bitcoin, ether ensemble | +23 % en 7 ans | la règle exacte de la publication d'origine ne donne rien : le gain tenait à notre adaptation |
| 4 | Racheter les excès à la baisse (bandes de Bollinger) | Bitcoin | +23 % en 4 ans et demi, 70 % de trades gagnants | perd si les frais sont un peu plus élevés |
| 5 | Suivre la tendance de 12 mois | 7 paires de change | +22 % en 14 ans | 1,6 % par an, pour une baisse de 18 % en cours de route |

**La stratégie qui a gagné le plus,** une cassure de l'ouverture de Londres sur l'Ether, a fait +74 %. Elle est absente de ce tableau parce que :
- **elle ne gagne qu'un trade sur cinq ;**
- **cinq trades sur 1 661 font tout son gain :** sans eux, elle perd ;
- **elle a perdu jusqu'à 39 %** en cours de route ;
- **avec des frais un peu plus élevés, elle perd 124 %.**

## 3. Combien, et sur quelle durée ?
Dans nos simulations, chaque trade risque 0,5 % du capital. Un gain de +27 % sur 4 ans et demi correspond donc à environ **+6 % par an**, en plus de 1 000 trades. **En moyenne, un trade rapporte entre 0,01 % et 0,04 % du capital** : à peine plus que ce qu'il coûte en frais.

## 4. À quelle fréquence gagnaient-elles ?
| Stratégie | Trades gagnants | Mois gagnants |
|---|---|---|
| Ether, balayage de New York (n° 1) | 54 % | 66 % |
| Or, momentum Asie → Londres (n° 2) | 50 % | 50 % |
| Bitcoin, Bollinger (n° 4) | 70 % | 64 % |
| Ether, cassure de Londres (la plus rentable) | 22 % | 43 % |
| Ton robot Gold Grid V3.70 | 78 à 82 % | 12 sur 12 en 2023, 2024 et 2025 |

**Un taux de réussite élevé ne dit rien du résultat.** Ce qui compte, c'est la taille des gains comparée à celle des pertes (section 5).

## 5. Combien ont-elles perdu ?
**Les mots à distinguer :**
- **Un trade perdant :** une opération fermée en perte. Dans nos meilleures stratégies, une perte coûte environ 0,2 à 0,5 % du capital.
- **Une perte latente :** une position encore ouverte, en négatif. C'est ce qui a ruiné les robots à grille : ils gardent leurs positions perdantes ouvertes.
- **Une baisse (drawdown) :** le recul depuis le plus haut. Elle va de 4 à 39 % pour nos meilleures configurations. Notre robot ATO Gold ne l'a jamais laissée dépasser 10 %.
- **Un résultat final négatif :** on termine sous le capital de départ. C'est le cas d'ATO Gold en 2023 (−805 $ sur 10 000 $) et en 2024 (−380 $).

**Est-ce que certaines ont tout perdu ?**
- **199 configurations auraient vidé un compte réel :** leurs pertes cumulées dépassent 100 % du capital de départ. En simulation, elles continuaient de trader à taille fixe.
- **4 réglages de tes robots ont été liquidés par le courtier** dans le testeur : Gold Grid V3.70 et X V4.1 le 30 juillet 2026, et deux réglages de Gold EA en 2024, dont un dès le 8 janvier.

**L'exemple de Gold Grid V3.70, réglage choisi, en 2026,** avec un compte de 10 000 $ :

| Date | Solde |
|---|---|
| 1er janvier 2026 | 10 000 $ |
| 23 juillet 2026 | **67 939 $** |
| 30 juillet 2026 | 8 positions fermées de force par le courtier, dont trois de −10 349, −9 518 et −9 036 $ |
| fin octobre 2026 | **3 010 $** |

- **82 % de trades gagnants,** avec un gain moyen de 307 $ et une perte moyenne de 1 544 $.
- **Il ferme vite ses petits gains** et garde ses pertes en ajoutant des positions. Le jour où le prix ne revient pas, une seule perte efface des mois de gains.

## 6. Les gains étaient-ils réguliers ou concentrés ?
**Souvent concentrés :**
- **Cassures sur l'Ether :** 5 trades font plus que tout le gain.
- **Balayages sur le bitcoin :** 5 trades font 78 à 87 % du gain.
- **Exceptions, plus régulières :** le balayage sur l'Ether (n° 1), où les 5 meilleurs trades ne font que 9 % du gain, et Bollinger sur le bitcoin (n° 4), 26 %.

**Gagner à court terme, perdre à long terme : c'est la règle, pas l'exception.**
- Sur l'or, les 345 configurations perdantes ont toutes connu au moins un mois gagnant ; 271 ont connu un trimestre à plus de +2 %.
- Exemple, une cassure de Londres sur le bitcoin :

| Fin 2017 | Début 2019 | Fin 2020 | Fin 2021 | Début 2022 |
|---|---|---|---|---|
| +15 % | **+50 %** | −2 % | −35 % | **−65 %** |

- **Notre robot ATO Gold, perdant sur 2023 et sur 2024,** a quand même eu de bons mois : +237 $ en mars 2023, +297 $ en avril 2024, et 26 semaines gagnantes sur 53 en 2024.

## 7. Pourquoi des stratégies gagnantes sont-elles rejetées ?
Parce qu'un gain en simulation ne suffit pas. Sur les 296 configurations gagnantes :
- **toutes** ont un gain trop faible pour être distingué du hasard, vu le nombre de stratégies essayées : en en testant 1 500, certaines gagnent forcément par chance ;
- **250** perdent dès que les frais augmentent un peu ;
- **272** ne fonctionnent qu'avec un réglage très précis, et leurs voisins échouent ;
- **206** ne gagnent que sur une partie de la période ;
- **97** ont des baisses trop fortes.

## 8. Les meilleures pistes à étudier
1. **Le balayage de fin de New York sur l'Ether et le bitcoin :** positif dans 94 réglages sur 128 avec des frais prudents, mais très sensible aux frais.
2. **Le momentum Asie → Londres sur l'or :** gain modeste, mais résistant aux frais.
3. **Des marchés que nous n'avons pas pu tester,** faute de données propres : indices, actions, change heure par heure. L'historique de ton courtier pourrait les ouvrir.

Chacune devra être re-testée sur des années que nous n'avons jamais regardées, avant de parler d'argent.

## 9. Où en est le robot ?
| Élément | État |
|---|---|
| ATO Gold Pilot 0.3.1 | fonctionne techniquement, toutes ses protections ont été testées ; sa stratégie perd. La session démo prévue du 16 au 20 novembre n'a laissé aucune trace à ce jour |
| ATO Frontier 0.1.0, le nouveau robot qui peut recevoir n'importe quelle stratégie | compile sans erreur ; ses protections passent 26 tests d'incidents en simulation ; **pas encore lancé dans MetaTrader** |
| Moteur de protection du capital | écrit et testé : taille calculée depuis le stop, jamais de renfort d'une position perdante, limite de perte par jour, arrêt à −10 %, arrêt d'urgence |
| Compte Vantage | pas encore connecté ; nous ne connaissons pas ses frais réels |

## 10. Que manque-t-il avant le réel ?
1. **Une stratégie qui gagne de façon prouvée :** c'est le vrai blocage, et il ne se règle pas avec du code.
2. **Les conditions réelles de Vantage :** écart d'achat-vente aux heures où nous tradons, commissions, frais de nuit, tailles minimales. La liste est prête (`mt5/BROKER_CHECKLIST.md`).
3. **Faire tourner le nouveau robot dans le testeur MetaTrader,** puis sur un compte démo pendant plusieurs semaines, incidents compris.
4. **Valider la stratégie sur des années jamais regardées,** puis en démo, en conditions réelles.
5. **Seulement ensuite,** décider d'un petit montant réel, avec un accord écrit.

**Aujourd'hui, la réponse honnête est : rien n'est prêt pour de l'argent réel.** Ce qui est prêt : un laboratoire qui évite de se tromper, un robot qui sait se protéger, et une liste claire de ce qui reste à prouver.

## Où trouver les courbes
Les graphiques sont dans `graphiques/` :
- `gold_grid_v370_2025_2026.svg` : la montée et la liquidation de Gold Grid V3.70 ;
- `ato_gold_pilot.svg` : ATO Gold de 2023 à 2026 ;
- `crypto_meilleures.svg`, `or_et_portefeuille.svg` : les meilleures pistes.
