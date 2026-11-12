# Informations à obtenir du courtier (MT5 / Vantage) avant tout essai sur compte

Tant que cette liste n'est pas remplie **depuis le terminal ou les documents du courtier**, les coûts du laboratoire sont des **coûts modélisés**. La colonne « Source » doit dire d'où vient chaque valeur : *observé* (lu dans le terminal, daté), *contractuel* (document du courtier, avec son lien) ou *modélisé* (hypothèse du laboratoire).

## 1. Compte
| Information | Valeur | Source |
|---|---|---|
| Entité juridique et régulateur qui tiennent le compte | | |
| Type de compte (Standard, Raw/ECN, Pro), devise | | |
| Mode des positions : hedging ou netting | | |
| Levier maximal, par classe d'actifs | | |
| Niveaux d'appel de marge et de stop-out (%) | | |
| Protection contre le solde négatif | | |
| Dépôt minimal, frais d'inactivité | | |

## 2. Pour chaque instrument (XAUUSD, EURUSD, GBPUSD, USDJPY, indices, BTCUSD, ETHUSD…)
| Information | Où la lire dans MT5 |
|---|---|
| Nom exact du symbole et suffixe éventuel (`XAUUSD`, `XAUUSD+`, `XAUUSD.r`) | Observation du marché |
| Taille du contrat, devise de profit et de marge | Spécification du symbole |
| Chiffres après la virgule, taille du tick, valeur du tick | Spécification |
| Volume minimal, pas de volume, volume maximal | Spécification |
| Niveau des stops (`Stops level`) et niveau de gel (`Freeze level`), en points | Spécification |
| Mode d'exécution (marché, instantanée) et politique de remplissage (FOK, IOC) | Spécification |
| Spread : typique, minimal, et **aux heures qui nous concernent** (ouvertures de séance, bascule de 17:00 New York, annonces) | relevé de ticks, à dater |
| Commission par lot et par côté | conditions du compte |
| Swap à l'achat et à la vente, jour du triple swap, mode de calcul | Spécification |
| Marge requise par lot, y compris le week-end et autour des annonces | Spécification, documents |
| Horaires de cotation et de trading, pauses quotidiennes, jours fériés | Spécification |
| Nature de l'instrument : au comptant, CFD, contrat à terme avec échéance et roulement | documents |

## 3. Exécution et robots
| Information | Valeur | Source |
|---|---|---|
| Les Expert Advisors sont-ils autorisés sur ce type de compte ? Restrictions (scalping, durée minimale, fréquence d'ordres, arbitrage) | | |
| Nombre maximal d'ordres et de positions ouvertes | | |
| Glissement observé sur ordres au marché et sur stops, aux heures calmes et agitées | | |
| Requotes et refus : fréquence, codes de retour rencontrés | | |
| Stops garantis : existent-ils, à quel prix ? | | |
| Fuseau horaire du serveur et règle de changement d'heure | | |
| Hébergement : VPS proposé, latence | | |

## 4. Données et droits
| Information | Valeur | Source |
|---|---|---|
| Profondeur de l'historique disponible par instrument et par unité de temps | | |
| Ticks réels disponibles dans le Strategy Tester, depuis quelle date | | |
| Conditions d'utilisation des données du courtier pour la recherche et pour un produit tiers | | |
| Conditions d'un compte démo : durée de vie, écarts connus avec le réel | | |

## 5. Ce que le laboratoire utilise en attendant (modélisé, non observé chez le courtier cible)
| Jeu | Coût modélisé | Origine |
|---|---|---|
| XAUUSD | spread enregistré par le serveur MetaQuotes-Demo (minimum de la minute) × 2,5, plus 0,05 $ de glissement ; swap d'après trois trades | serveur de démonstration, pas Vantage |
| BTCUSDT, ETHUSDT | spread de 4 et 6 points de base × 1,5 ; financement de 0,05 % par nuit à l'achat | ordres de grandeur cités de mémoire |

Un résultat du laboratoire ne devient comparable à un compte réel qu'une fois ces valeurs remplacées par celles du courtier.
