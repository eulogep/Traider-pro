# Exemples de signaux fictifs (générés hors réseau)

Stratégie fictive `DEMO-FICTIVE`, prix fictifs, date fictive (2030). Canal **simulé** : aucun message n'a quitté la machine, aucun compte n'est relié.
Généré par `quant/scripts/ato_signals_dryrun.py`.

## Formateur générique (canal de test interne)

| # | Événement | Statut | Raison ou avertissement |
|---|---|---|---|
| 1 | NEW_SIGNAL BTC | PUBLISHED | publié |
| 2 | NEW_SIGNAL ETH | PUBLISHED | publié |
| 3 | NEW_SIGNAL BTC | DUPLICATE_BLOCKED | doublon bloqué |
| 4 | MODIFY_ENTRY ETH | PUBLISHED | publié |
| 5 | CANCEL_ORDER ETH | PUBLISHED | publié |
| 6 | OPEN_CONFIRMED BTC | PUBLISHED | publié |
| 7 | MOVE_BREAK_EVEN BTC | PUBLISHED | publié |
| 8 | PARTIAL_TP BTC | PUBLISHED | publié |
| 9 | FINAL_TP_CLOSE BTC | PUBLISHED | publié |
| 10 | EMERGENCY_STOP ALL | PUBLISHED | publié |
| 11 | NEW_SIGNAL BTC | EXPIRED_BLOCKED | signal périmé |

Messages réellement « envoyés » dans le canal simulé :

```
[SIGNAL THÉORIQUE — NON EXÉCUTÉ] NEW_SIGNAL
Signal : DEMO-FICTIVE-aef593984826
BTC · ACHAT · 2030-01-07T09:00:00+00:00 (expire 2030-01-07T09:05:00+00:00)
MARKET · entrée 100.0 · stop 99.0
objectif 1 : 101.5 (50 %)
objectif 2 : 103.0 (50 %)
risque prévu au stop : 0.50 % du capital
stratégie : DEMO-FICTIVE
```
```
[SIGNAL THÉORIQUE — NON EXÉCUTÉ] NEW_SIGNAL
Signal : DEMO-FICTIVE-a8de7a9e8e53
ETH · VENTE · 2030-01-07T09:00:00+00:00 (expire 2030-01-07T09:05:00+00:00)
LIMIT · entrée 50.0 · stop 50.6
objectif 1 : 49.0 (100 %)
risque prévu au stop : 0.50 % du capital
stratégie : DEMO-FICTIVE
```
```
[SIGNAL THÉORIQUE — NON EXÉCUTÉ] MODIFY_ENTRY
Signal : DEMO-FICTIVE-a8de7a9e8e53
ETH · VENTE · 2030-01-07T09:01:00+00:00 (expire 2030-01-07T09:06:00+00:00)
new_entry : 50.2
sl : 50.8
```
```
[SIGNAL THÉORIQUE — NON EXÉCUTÉ] CANCEL_ORDER
Signal : DEMO-FICTIVE-a8de7a9e8e53
ETH · VENTE · 2030-01-07T09:02:00+00:00 (expire 2030-01-07T09:07:00+00:00)
reason : thèse invalidée
```
```
[CONFIRMATION D'EXÉCUTION] OPEN_CONFIRMED
Signal : DEMO-FICTIVE-aef593984826
BTC · ACHAT · 2030-01-07T09:01:00+00:00 (expire 2030-01-07T09:06:00+00:00)
fill_price : 100.02
qty : 0.5
```
```
[CONFIRMATION D'EXÉCUTION] MOVE_BREAK_EVEN
Signal : DEMO-FICTIVE-aef593984826
BTC · ACHAT · 2030-01-07T09:02:00+00:00 (expire 2030-01-07T09:07:00+00:00)
new_sl : 100.02
```
```
[CONFIRMATION D'EXÉCUTION] PARTIAL_TP
Signal : DEMO-FICTIVE-aef593984826
BTC · ACHAT · 2030-01-07T09:03:00+00:00 (expire 2030-01-07T09:08:00+00:00)
exit_price : 101.5
closed_fraction : 0.5
```
```
[CONFIRMATION D'EXÉCUTION] FINAL_TP_CLOSE
Signal : DEMO-FICTIVE-aef593984826
BTC · ACHAT · 2030-01-07T09:04:00+00:00 (expire 2030-01-07T09:09:00+00:00)
exit_price : 103.0
```
```
[ALERTE SÉCURITÉ] EMERGENCY_STOP
Signal : DEMO-FICTIVE-ALL
ALL · TOUS · 2030-01-07T09:04:00+00:00 (expire 2030-01-07T09:09:00+00:00)
reason : exemple d'arrêt d'urgence
```

## Adaptateur FX Mate, profil « documenté seulement », risque déclaré

| # | Événement | Statut | Raison ou avertissement |
|---|---|---|---|
| 1 | NEW_SIGNAL BTC | PUBLISHED | publié ; Multi-TP non confirmé dans le profil FX Mate : TP unique fixé à 101.5 (TP1=101.5, TP2=103.0). / Gabarit structuré standard non encore validé avec le support FX Mate (test dry-run uniquement). |
| 2 | NEW_SIGNAL ETH | UNSUPPORTED_BY_RECEIVER | ordre LIMIT non confirmé par la documentation publique FX Mate : confirmer le gabarit LIMIT lors de l'onboarding FX Mate ou utiliser le mode déclenchement marché local ATO |
| 3 | NEW_SIGNAL BTC | DUPLICATE_BLOCKED | doublon bloqué |
| 4 | MODIFY_ENTRY ETH | UNSUPPORTED_BY_RECEIVER | modification d'ordre limite non documentée publiquement par FX Mate et non vérifiée dans le profil canal (aucune syntaxe inventée) |
| 5 | CANCEL_ORDER ETH | UNSUPPORTED_BY_RECEIVER | annulation d'ordre en attente non documentée publiquement par FX Mate et non vérifiée dans le profil canal (aucune syntaxe inventée) |
| 6 | OPEN_CONFIRMED BTC | UNSUPPORTED_BY_RECEIVER | confirmation d'exécution non émise sur le canal de commande FX Mate (évite un doublon d'ordre) |
| 7 | MOVE_BREAK_EVEN BTC | UNSUPPORTED_BY_RECEIVER | commande break-even par Telegram non documentée publiquement par FX Mate et non vérifiée dans le profil canal (aucune syntaxe inventée) |
| 8 | PARTIAL_TP BTC | UNSUPPORTED_BY_RECEIVER | clôture partielle 50 % par Telegram non documentée publiquement par FX Mate et non vérifiée dans le profil canal (aucune syntaxe inventée) |
| 9 | FINAL_TP_CLOSE BTC | UNSUPPORTED_BY_RECEIVER | clôture finale par Telegram non documentée publiquement par FX Mate et non vérifiée dans le profil canal (aucune syntaxe inventée) |
| 10 | EMERGENCY_STOP ALL | PUBLISHED | publié ; FX Mate ne dispose d'aucune commande documentée d'arrêt d'urgence par Telegram : coupure manuelle requise dans le dashboard. |
| 11 | NEW_SIGNAL BTC | EXPIRED_BLOCKED | signal périmé |

Messages réellement « envoyés » dans le canal simulé :

```
BUY BTCUSD
Entry: MARKET (100.0)
SL: 99.0
TP: 101.5
Ref: DEMO-FICTIVE-aef593984826
```
```
[ALERTE OPERATEUR — NE PAS EXECUTER] ARRÊT D'URGENCE ATO ARMAND
Raison: exemple d'arrêt d'urgence
Action requise: couper la réplication dans le dashboard FX Mate.
```

## Enveloppe canonique d'un signal (ce que reçoit tout adaptateur)

```
TelegramSignalEnvelope(event_id='DEMO-FICTIVE-aef593984826-NEW', signal_id='DEMO-FICTIVE-aef593984826', event_type=<EngineEventType.NEW_SIGNAL: 'NEW_SIGNAL'>, category=<SignalCategory.THEORETICAL_SIGNAL: 'THEORETICAL_SIGNAL'>, symbol='BTC', direction=1, timestamp='2030-01-07T09:00:00+00:00', expires_at='2030-01-07T09:05:00+00:00', status=<SignalStatus.PENDING: 'PENDING'>, payload={'order_type': 'MARKET', 'entry_price': 100.0, 'sl': 99.0, 'tp1': 101.5, 'tp2': 103.0, 'targets': [[101.5, 0.5], [103.0, 0.5]], 'strategy_id': 'DEMO-FICTIVE', 'intended_risk_pct': 0.005, 'note': 'exemple fictif'}, parent_message_id=None, idempotency_key='729bf56dd5f68057')
```
