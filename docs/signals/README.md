# Signaux Telegram et FX Mate : module générique, capacités, tests hors réseau

## 1. Ce que fait le module, pour n'importe quelle stratégie
```python
from ai_trader_optimizer.platform.signals import TradeSignal, SignalEvent, dry_run
sig = TradeSignal("MA-STRATEGIE", "BTC", +1, "MARKET", entry=100.0, stop=99.0,
                  targets=((101.5, 0.5), (103.0, 0.5)), created_at=now, risk_pct=0.005)
res = dry_run([sig], now)                        # canal SIMULÉ ; adaptateur générique par défaut
res = dry_run([sig], now, adapter=FXMateAdapter(...))   # rendu FX Mate, capacités confirmées seulement
```
- **Une enveloppe canonique** (`TelegramSignalEnvelope`), avec identifiant unique et déterministe, horodatage UTC, expiration, statut et clé d'idempotence.
- **Le publieur existant** fait le reste :
  - il bloque les doublons et les signaux périmés ;
  - il bloque les messages incomplets ou incohérents (stop, entrée, objectifs dans le mauvais ordre) ;
  - il écrit avant d'envoyer, pour survivre à un redémarrage ;
  - il rattache chaque suite à son signal (réponse au message d'origine) ;
  - il tient un journal chaîné.
- **Trois catégories séparées** :
  - le signal théorique, qui exprime l'intention de la stratégie ;
  - la confirmation d'exécution, qui rapporte ce qui a été observé ;
  - l'alerte de sécurité.

  La confirmation d'ouverture n'est **jamais** envoyée sur un canal de commande FX Mate, sinon elle ouvrirait un second ordre.
- **Sécurité, héritée et non réimplémentée :**
  - `TELEGRAM_LIVE_BRIDGE_ENABLED = False` ;
  - le canal refuse d'être créé s'il est déclaré relié à l'exécution ;
  - le publieur refuse tout canal relié à l'exécution ;
  - `dry_run` n'utilise que le canal simulé (mémoire ou fichier JSONL local) ;
  - **aucun code réseau n'existe dans ces modules.**

## 2. Capacités FX Mate
Source : pages publiques de fxmate.io (`/`, `/start`, `/go`, `/pro`) lues le 2026-11-24. **FX Mate ne publie ni syntaxe, ni documentation technique, ni API.** Le format d'un canal est configuré par leur équipe.

| Fonction | Statut | Comportement de l'adaptateur | Question au support FX Mate |
|---|---|---|---|
| Exécution sur MT5 | **confirmé** (seule plateforme citée) | — | MT4, cTrader ? |
| Signal structuré : sens, instrument, entrée, SL, TP | **confirmé dans le principe** (« signaux structurés (entrée, SL, TP) ») ; **le gabarit texte exact n'est pas publié** | publié avec un gabarit **marqué « non encore validé »** | quel gabarit exact pour notre canal ? |
| Ordre au marché | confirmé (« au prix du marché » dans la démonstration) | publié | — |
| Ordre limite ou en attente | **non documenté** | **bloqué** | syntaxe d'un BUY LIMIT / SELL LIMIT ? |
| Plusieurs TP | non documenté (un seul TP dans la démonstration) | TP unique = premier objectif, **avec un avertissement** | TP1 / TP2 et répartition du volume ? |
| Break-even, modification du SL | non documenté | **bloqué** | message de suivi, ou réponse au signal ? |
| Clôture partielle, clôture totale | non documenté | **bloqué** | idem |
| Annulation d'un ordre en attente | non documenté | **bloqué** | idem |
| Arrêt d'urgence | non documenté | **alerte opérateur seulement**, jamais un ordre | existe-t-il une commande ? |
| Taille des positions | réglée dans le tableau de bord de l'utilisateur (« ton niveau de risque et tes limites ») | **signal refusé tant que le mode de taille n'est pas déclaré** ; refus aussi si l'écart avec le risque voulu dépasse 20 % | lot fixe, % de risque ou % de marge ? le signal peut-il imposer une taille ? |
| Suffixes de symboles chez le courtier | non documenté | correspondance faite par nous, refus des symboles non confirmés | comment FX Mate gère-t-il `BTCUSD.r`, `BTCUSD+` ? |
| Cryptos | non mentionnées | — | sont-elles prises en charge ? |
| Doublons, retards, spread maximal | non documentés | protections de notre côté | FX Mate en a-t-il ? |
| Retour des exécutions (API, journal, webhook) | non documenté | réconciliation hors ligne, par export MT5 en lecture | un export existe-t-il ? |

**Règle :** une fonction passe de « bloqué » à « autorisé » seulement par un `FXMateChannelProfile(verified_with_fxmate_support=True)`. Ce profil porte le gabarit confirmé **par écrit** par FX Mate. Aucune syntaxe n'est jamais inventée.

**Courtier :** si les conditions de Vantage interdisent une automatisation, on ne la contourne pas par Telegram.

## 3. Tests hors réseau
```bash
cd quant
PYTHONPATH=src .venv/bin/python -m pytest -q tests/test_platform.py tests/test_armand.py
PYTHONPATH=src .venv/bin/python scripts/ato_signals_dryrun.py      # écrit EXEMPLES_SIGNAUX_FICTIFS.md
```
`EXEMPLES_SIGNAUX_FICTIFS.md` montre, pour une stratégie fictive, des prix fictifs et une date fictive (2030), ce que produisent le formateur générique et l'adaptateur FX Mate. Il couvre les onze cas suivants :
- nouveau signal ;
- doublon bloqué ;
- modification d'entrée ;
- annulation ;
- ouverture confirmée ;
- break-even ;
- TP partiel ;
- TP final ;
- arrêt d'urgence ;
- signal périmé bloqué ;
- commandes non documentées refusées.

## 4. Canal Telegram de test, plus tard
Il n'existe aucun canal réel aujourd'hui. Si le propriétaire l'autorise un jour :
- le canal est privé et n'est relié à aucun compte de trading ni à FX Mate ;
- le jeton du bot reste hors de git, dans une variable d'environnement locale ;
- l'identifiant du canal figure dans une liste autorisée ;
- l'envoi réseau est ajouté comme un transport séparé, revu et testé, qui garde les mêmes verrous.

Rien de tout cela n'est fait.
