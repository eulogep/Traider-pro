# Compatibilité MT5 / Vantage Markets et étude du capital 50 € — ATO Armand V5.2

**Date :** 2026-11-24  
**Module de calcul :** `quant/src/ai_trader_optimizer/armand/vantage.py`  
**Référence de vérification courtier :** `mt5/BROKER_CHECKLIST.md`  
**Principe d'honnêteté — correction du 2026-11-24 :** les spécifications CFD Vantage ci-dessous sont des **hypothèses de modélisation, AUCUNE n'est vérifiée** : taille de contrat, volume minimal, spreads, swaps, leviers par entité, liste des symboles. Le site `vantagemarkets.com` **refuse les lectures automatiques** (HTTP 403 sur la page d'accueil et sur la page crypto, le 2026-11-24). La version précédente de ce document les disait « issues des pages publiques Vantage Markets » : c'était inexact. Ce sont des conventions MT5 courantes, à confirmer dans la fenêtre *Spécification* du terminal Vantage de Thybor (procédure : section 5) avant toute décision. Les conclusions de principe restent valables, car elles tiennent à la structure (lot minimal, absence de marge isolée, symboles absents des CFD courants) ; les chiffres exacts, non. Aucun contournement des restrictions du courtier n'est proposé.

---

## 1. Verdict synthétique

1. **Un capital de 50 € est MATHÉMATIQUEMENT INCOMPATIBLE** avec le respect des règles de dimensionnement (`4 % de marge × levier 30`) et de clôture partielle (`50 %`) d'Armand V5.2 sur les CFD crypto MT5 de Vantage.
2. **Les CFD crypto Vantage NE SONT PAS équivalents aux futures perpétuels crypto (MoonX / Binance USD-M)** pour lesquels Armand V5.2 a été écrite.
3. **En conséquence (livrable 7 : « Expert Advisor si la compatibilité est démontrée ») :** la compatibilité intégrale sur Vantage MT5 n'est **pas démontrée** (4/8 symboles non confirmés ou absents, marge croisée au lieu de marge isolée, swaps overnight au lieu de funding 8 h, capital 50 € bloquant). Nous ne livrons donc **pas** d'Expert Advisor prêt à exécuter la stratégie sur Vantage en faisant croire qu'elle est compatible ; nous documentons précisément les blocages et les seuils minimaux techniques requis.

---

## 2. Différences structurelles : Crypto Futures perpétuels vs CFD Crypto Vantage MT5

| Dimension | Crypto Futures perpétuels (Armand V5.2 / MoonX) | CFD Crypto Vantage MT5 | Impact sur Armand V5.2 |
|---|---|---|---|
| **Type de marge** | **Marge isolée** par position (perte plafonnée à 4 % du solde par position) | **Marge croisée** sur tout le compte (appel de marge typ. 50 %, stop-out typ. 20 %) | Contagion directe : un gap sur un actif peut liquider l'ensemble du compte et toutes les autres positions |
| **Levier crypto** | Fixe **×30** en mode isolé | Dépend de l'entité régulée : **1:2** (détail UE/ASIC) à **1:20 / 1:50 / 1:200** (entités offshore, par paliers) | Si levier < ×30 (ex. 1:2 ou 1:20), 4 % de marge ne génèrent plus 1,2× de notionnel (ou exigent 6 % à 60 % de marge par position !) |
| **Coût de portage** | **Funding 8 h** (ou 4 h) bilatéral : peut être payé OU reçu (moyenne observée −0,90 à +0,32 bps / 8 h) | **Swap overnight quotidien** (00:00 serveur), généralement **négatif à l'achat comme à la vente** (~15 % à 40 %/an) | Dégrade fortement toute position conservée au-delà du rollover quotidien |
| **Spreads & frais** | Spreads très serrés sur majeurs (1–2,5 bps) + maker 2 bps / taker 5 bps | Spreads flottants CFD nettement plus larges (souvent 20–50+ bps sur BTC/ETH/SOL/XRP, élargis la nuit/week-end) | Sur un SL à 1,167 % (35 % ROI / 30), un spread de 30–50 bps consomme **25 % à 43 % de la distance de stop** dès l'ouverture |
| **Volume minimal & pas** | Fractionnaire très fin (ex. `0,001 BTC`, `0,001 ETH`, notionnel min 5–100 $) | Typiquement **`0,01 lot` minimal** et **pas de `0,01 lot`** (1 lot BTCUSD = 1 BTC ≈ 90 000 $) | Bloquant sur petits capitaux ; interdit la clôture partielle 50 % sur 0,01 lot (exige ≥ `0,02 lot`) |
| **Horaires de cotation** | 24/7 continu, zéro coupure | 24/7 ou coupures maintenance/week-end selon l'entité Vantage et les fournisseurs de liquidité | Gaps de réouverture et pauses de cotation incompatibles avec des SL serrés à 1,17 % |
| **Univers des 8 actifs** | 8/8 disponibles (`BTC, ETH, SOL, XRP, ZEC, INJ, PUMP, HYPE`) | `BTCUSD, ETHUSD, SOLUSD, XRPUSD` standards ; `ZEC, INJ` non confirmés ; `PUMP, HYPE` très probablement absents | Stratégie amputée de 50 % de son univers (et de 3/3 des actifs à TP étendu +150 % : `ZEC, INJ, HYPE` !) |

---

## 3. Démonstration mathématique : pourquoi 50 € ne permet pas d'exécuter Armand V5.2 sur Vantage MT5

Avec un capital de **50 €** (≈ **54,00 USD** au taux indicatif 1,08) :
- **Marge cible Armand (4 %) :** `54,00 × 4 % = 2,16 USD` (`2,00 €`).
- **Notionnel cible Armand (×30) :** `2,16 × 30 = 64,80 USD` (`60,00 €`).
- **Perte maximale prévue au SL initial (−35 % ROI = −1,1667 % prix) :** `0,756 USD` (`0,70 €` = `1,40 %` du capital).

### 3.1 Tableau de faisabilité sur 50 € (contrats indicatifs MT5, volume min 0,01 lot, pas 0,01 lot)

| Symbole Armand | Symbole Vantage | Dispo. | Prix réf. ($) | 1 lot = | Notionnel 0,01 lot ($) | Lot cible pour 50 € | Sizing Armand OK ? | Clôture partielle 50 % OK ? (≥ 0,02 lot) | Si forcé à 0,01 lot : marge requise (1:20) | Si forcé à 0,01 lot : perte au SL (−1,17 %) | Capital min. sizing (0,01) | Capital min. TP partiel (0,02) |
|---|---|---|---|---:|---:|---:|:---:|:---:|---:|---:|---:|---:|
| **BTC** | `BTCUSD` | Standard | 90 000 | 1 BTC | **900,00 $** | 0,00072 | **NON (13,9× trop grand)** | **NON** | **83,3 % du capital** | **−19,4 % du capital** | **694 €** | **1 389 €** |
| **ETH** | `ETHUSD` | Standard | 3 000 | 1 ETH | 30,00 $ | 0,0216 | Oui (0,02 lot) | Oui (0,02 lot)* | 2,8 % (1:20) / 27,8 % (1:2) | −0,65 % | 23 € | 46 € |
| **SOL** | `SOLUSD` | Standard | 180 | 1 SOL | 1,80 $ | 0,36 | Oui (0,36 lot) | Oui* | 0,17 % | −0,04 % | 2 € | 3 € |
| **XRP** | `XRPUSD` | Standard | 2,20 | 100 XRP | 2,20 $ | 29,45 | Oui (si contrat=100) | Oui* | 0,20 % | −0,05 % | 2 € | 4 € |
| **ZEC** | *Non confirmé* | À vérifier | 45 | 1 ZEC | — | — | **NON (symbole)** | **NON** | — | — | — | — |
| **INJ** | *Non confirmé* | À vérifier | 18 | 1 INJ | — | — | **NON (symbole)** | **NON** | — | — | — | — |
| **PUMP** | *Prob. absent* | Absent | 0,005 | — | — | — | **NON (symbole)** | **NON** | — | — | — | — |
| **HYPE** | *Prob. absent* | Absent | 25 | — | — | — | **NON (symbole)** | **NON** | — | — | — | — |

*\*Sous réserve que le levier autorisé sur le compte Vantage de Thybor atteigne au moins 1:30 ; sur un compte détail réglementé UE/ASIC à levier **1:2**, un notionnel de 64,80 $ exige **32,40 $ de marge = 60 % du compte de 50 € pour UNE seule position** (rendant impossible l'ouverture simultanée de 2 positions).*

### 3.2 Points bloquants absolus à 50 €
1. **BTCUSD bloqué :** `0,01 lot` vaut ~900 $, soit **13,9 fois** la taille autorisée par Armand V5.2 pour 50 €. Forcer 0,01 lot expose **19,4 % du compte** sur un seul stop-loss (contre 1,4 % prévu) et bloque 83 % de marge à 1:20 (ou est rejeté pour manque de marge à 1:2 / 1:5 / 1:10).
2. **Clôture partielle 50 % impossible sur 0,01 lot :** MT5 ne peut pas fermer `0,005 lot` si `SYMBOL_VOLUME_MIN = 0,01` et `SYMBOL_VOLUME_STEP = 0,01`. Toute position de `0,01 lot` rend la règle « TP partiel 50 % à +50 % ROI » techniquement inexécutable.
3. **Effet du levier réglementaire (UE/ASIC 1:2 ou 1:5) :** à 1:2, 50 € ne permettent d'ouvrir au maximum qu'un notionnel total de 100 € (~108 $) toutes positions confondues (soit 1 seule position sur 1 actif, jamais 8).
4. **Absence probable des 4 altcoins (`ZEC`, `INJ`, `PUMP`, `HYPE`) :** or ces actifs incluent la totalité des cibles +150 % ROI de la stratégie originale.

---

## 4. Règle de conformité courtier et décisions d'architecture

- **Aucun contournement :** si le compte Vantage de Thybor interdit les Expert Advisors, limite le levier crypto (ex. 1:2) ou ne propose pas certains symboles, le module Telegram / FX Mate **ne doit jamais** servir à contourner une restriction contractuelle ou réglementaire du courtier.
- **Décision sur l'Expert Advisor MT5 (Livrable 7) :** conformément à la consigne (*« Expert Advisor si la compatibilité est démontrée »*), aucun EA de déploiement Vantage n'est livré comme « compatible Armand V5.2 ». Si Thybor confirme ultérieurement dans son terminal Vantage MT5 (`mt5/BROKER_CHECKLIST.md`) un compte disposant :
  1. d'un capital **≥ 1 500–2 000 €** (pour dimensionner BTCUSD ≥ 0,02 lot avec clôture partielle),
  2. d'un levier crypto autorisé cohérent,
  3. d'une variante pré-enregistrée ayant démontré un avantage positif net après coûts CFD (spreads et swaps Vantage réels),
  alors un portage EA MQL5 (testeur uniquement d'abord, basé sur `ATO_Frontier_EA.mq5` et `AtoFrontierRisk.mqh`) pourra être développé pour le sous-ensemble d'actifs confirmés.

## 5. Procédure de vérification à faire dans le terminal Vantage de Thybor (lecture seule, aucun ordre)
1. Dans MT5, ouvrir la **Fenêtre de cotation**, clic droit, **Symboles** (Ctrl+U), puis rechercher `BTC`, `ETH`, `SOL`, `XRP`, `ZEC`, `INJ`, `PUMP`, `HYPE`. Noter le nom exact de chaque symbole trouvé, suffixe compris.
2. Pour chacun, cliquer sur **Spécification**, puis relever :
   - la taille du contrat ;
   - les volumes minimal, maximal et le pas ;
   - le niveau des stops ;
   - le mode et le taux de marge ;
   - les swaps acheteur et vendeur ;
   - les sessions de cotation et de trading.
3. Relever le **levier du compte**, dans l'onglet *Compte* ou l'espace client, et l'**entité Vantage** qui tient le compte.
4. Reporter ces valeurs dans `mt5/BROKER_CHECKLIST.md`. Le module `vantage.py` peut alors remplacer ses hypothèses par ces valeurs, et le calcul de faisabilité est rejoué.

