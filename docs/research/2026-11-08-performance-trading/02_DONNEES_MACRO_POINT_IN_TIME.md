# Données macro : apprendre ce qui était réellement connaissable

## Conclusion

**Une donnée officielle de qualité peut quand même rendre un backtest faux si elle y apparaît trop tôt.** Ce dossier propose un contrat de données ; aucune collecte automatisée ni intégration dans le bot n'est activée.

## Sources officielles lues et usage adapté

| Donnée | Fait documenté | Usage recommandé | Limite |
|---|---|---|---|
| FOMC | La Fed distingue réunions, communiqués et minutes ; les minutes des réunions régulières paraissent trois semaines après la décision. [1] | Calendrier d'événements et variables séparées « décision », « conférence », « minutes ». | Une minute publiée plus tard ne peut pas expliquer une décision antérieure du bot. |
| CPI | Le BLS publie un calendrier, propose un flux ICS et annonce sa mise à jour selon les besoins. [2] | Source de référence pour l'heure programmée, puis archivage des révisions. | Un calendrier récupéré aujourd'hui ne reconstitue pas automatiquement ce qui était prévu historiquement. |
| Macro historique | FRED explique que son mode par défaut représente ce qu'on connaît aujourd'hui du passé ; ALFRED permet de demander ce qui était connu à une époque passée. [3] | Millésimes de données disponibles à la date de décision. | La date de millésime ne remplace pas une preuve d'heure de disponibilité intrajournalière. |
| Disponibilité FRED | Les dates de publication de la source ne sont pas nécessairement celles de disponibilité sur FRED/ALFRED. [4] | Journaliser séparément publication et réception. | Ne pas simuler un flux ultra-rapide à partir d'une API macro sans garantie de latence. |
| Positions COT | Le document CFTC décrit les positions du mardi et la publication hebdomadaire le vendredi à 15 h 30 Eastern. [5] | Éventuelle variable de contexte lente, avec publication réellement disponible. | Ni carnet d'ordres spot, ni positions de tous les intervenants, ni signal directionnel prouvé. Vérifier reports et jours fériés au calendrier effectif. |

## Contrat proposé (spécification, non implémentée)

Chaque enregistrement devrait conserver :

- `source_url`, `source_provider`, `source_version`, droits d'usage et empreinte du contenu ;
- `event_id`, `instrument_scope`, `event_type` ;
- `reference_period` : période mesurée, distincte de la publication ;
- `scheduled_at_utc` : heure prévue telle qu'elle était connue ;
- `published_at_utc` : heure réelle de publication, ou statut inconnu ;
- `received_at_utc` : heure de réception par notre système ;
- `available_at_utc` : heure conservatrice à partir de laquelle le bot peut utiliser la donnée ;
- `vintage_date`, `is_revision`, `supersedes_id` ;
- valeur, unité, normalisation apprise uniquement sur l'entraînement ;
- `actual`, `consensus`, `previous_as_known` **seulement si chaque champ a une provenance historique**.

Invariant proposé : `feature.available_at_utc <= decision_at_utc`. Une correction publiée le lendemain ne modifie jamais rétroactivement le record utilisé hier. Un champ inconnu reste inconnu ; on n'invente pas un consensus ni une heure d'arrivée.

**Important :** les producteurs officiels ci-dessus ne fournissent pas automatiquement un historique du consensus de marché. Ne pas calculer « surprise = actual - consensus » sans un fournisseur et une archive point-in-time documentés. C'est une dépendance à résoudre, pas une feature prête à coder.

## Deux expériences raisonnables

### D1 — Ne pas ouvrir autour d'une annonce, sans prétendre prévoir sa direction

**Hypothèse à tester** : s'abstenir pendant une fenêtre d'annonce améliore le compromis gain net / perte extrême. Ce n'est pas une conclusion établie par les calendriers.

- Comparer la stratégie figée à elle-même avec un seul filtre temporel.
- Fixer avant les résultats les événements couverts, le traitement des positions déjà ouvertes, la fenêtre et le nombre de variantes.
- Exemple de fenêtre de recherche : 15 minutes avant / 30 minutes après ; valeurs **illustratives, non optimales**, à remplacer ou figer avant l'expérience.
- Comparer net de coûts, drawdown, pires exécutions, nombre de trades, gains manqués et exposition.
- Contrôle placebo : fenêtres comparables décalées, définies avant le test, pour distinguer l'effet annonce d'une simple baisse d'activité.
- Si trop peu d'annonces indépendantes : « inconclusif », pas « filtre validé ».
- Calendrier indisponible : politique explicite (par défaut proposé, pas de nouvelle entrée pour une stratégie qui dépend du filtre), sans prétendre qu'elle protège des événements non programmés.

### D2 — Contexte macro lent

**Hypothèse exploratoire** : des variables lentes (taux réels, dollar, positions COT) peuvent aider à caractériser un régime. **Aucune relation mécanique ni stabilité de signe n'est supposée.**

- Priorité faible tant que la stratégie brute n'a pas une validation crédible.
- Jointures temporelles uniquement après disponibilité ; observation du mardi COT inutilisable avant publication.
- Comparer au modèle prix/volatilité seul, puis faire une ablation d'une famille de variables.
- Mesurer le gain hors échantillon et les coûts de maintenance ; rejeter si la complexité ne produit pas d'amélioration robuste.
- Les sources citées documentent la donnée, **pas la rentabilité** de cette expérience.

## Tests de non-régression à exiger

1. Une révision macro future ne change aucun signal passé.
2. Un enregistrement daté du mardi mais reçu le vendredi ne fuit pas dans mardi–jeudi.
3. Un changement d'heure américain différent du changement européen ne décale pas l'événement.
4. Une annonce reportée est traitée selon ce qui était connu à chaque instant, pas selon le calendrier final.
5. Un fournisseur indisponible ou en retard déclenche un état lisible, jamais une valeur silencieusement reconduite sans limite d'âge.
6. Les données d'un marché futures ne sont pas assimilées au flux spot/CFD du courtier.

## Méthode et limites de consultation

Recherche et lecture des passages pertinents le 8 novembre 2026. `evidence/data_sources_extract.json` et `evidence/data_*.txt` conservent les textes effectivement reçus. Certains extracteurs tronquent les pages : ce sont des **extraits consultés**, pas des copies certifiées intégrales. Les propositions sont nos déductions d'ingénierie et restent à tester. Le moteur de recherche principal indisponible a été remplacé par les moteurs de secours fournis par l'outil ; aucun paquet installé pour cela.

## Sources

[1] https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm — The Fed - Meeting calendars and information
[2] https://www.bls.gov/schedule/news_release/cpi.htm — Schedule of Releases for the Consumer Price Index
[3] https://fred.stlouisfed.org/docs/api/fred/realtime_period.html — St. Louis Fed Web Services: FRED® API Real-Time Periods
[4] https://fred.stlouisfed.org/docs/api/fred/release_dates.html — St. Louis Fed Web Services: fred/release/dates
[5] https://cftc.gov/MarketReports/CommitmentsofTraders/AbouttheCOTReports/cot_about.html — About the COT Reports | CFTC
