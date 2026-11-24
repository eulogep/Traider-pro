# Spécification algorithmique formelle — Stratégie Armand V5.2 Cash Machine

**Statut :** Formalisation algorithmique complète avec journal explicite des hypothèses et questions ouvertes à confirmer par Thybor.  
**Ressource liée :** `trading-research-library/01_STRATEGIES/RL-0012.md`  
**Expérience liée :** `EXP-0014` (`trading-research-library/06_EXPERIMENTS/EXP-0014_armand_v52_original_et_variantes.md`)  
**Document source :** `Strategie_Armand_V5.2_Cash_Machine.pdf` (3 pages, 73 081 octets, SHA-256 `ed35271d9b615098099d71ee2d2e3fbd8abd481326e275d39d93aa19d24b7ea4`), transmis par Thybor le 2026-11-24.  
**Avertissement :** Cette formalisation ne constitue en aucun cas une validation de rentabilité. Aucun ordre réel ou démo n'est autorisé.

---

## 1. Périmètre et paramètres explicites du PDF source

| Paramètre | Règle exacte du PDF | Valeur formelle |
|---|---|---|
| Cadence d'évaluation | Contrôle toutes les 10 minutes | `cadence_minutes = 10` (horloge UTC `:00, :10, :20, :30, :40, :50`) |
| Univers d'instruments | 8 cryptoactifs en crypto futures | `BTC, ETH, SOL, XRP, ZEC, INJ, PUMP, HYPE` (`*USDT` perpétuels USD-M) |
| Marge par position | 4 % du capital (solde du compte), recalculée à chaque run | `margin_fraction = 0.04` |
| Levier | ×30, en mode isolé | `leverage = 30.0`, `margin_mode = "isolated"` |
| Quantité | `(marge × levier) / prix` = `(0,04 × capital × 30) / prix` | `qty = floor_to_step((0.04 * balance * 30.0) / price, step_size)` |
| Exposition par symbole | Une seule par instrument : soit une position, soit un ordre au repos, jamais les deux | `max_positions_per_symbol = 1`, `max_orders_per_symbol = 1`, exclusion mutuelle stricte |
| Renfort / pyramide | Interdit | `allow_pyramiding = False`, `allow_averaging_down = False` |
| Filtre de série de pertes | Explicite : **aucun** ; les 8 instruments sont évalués à chaque run | `loss_streak_filter = None` (version originale) |
| Vérification de marge | Marge libre ≥ marge requise (`4 % × capital`) avant d'ouvrir | `free_margin >= required_margin` |
| Biais H4 | Rapport `net / range` des 8 dernières clôtures 4h | Haussier si `> +0,35`, baissier si `< −0,35`, neutre sinon |
| Fenêtre M15 | `(haut − bas) / prix ≥ 0,4 %` sur les 16 dernières clôtures 15m | `m15_range_pct >= 0.004` |
| Direction | Celle du biais H4 ; si neutre, signe du momentum M15 (`net / range`) | `+1` (long) / `−1` (short) / `0` (skip si tie exact) |
| Calcul du POI | Long : `after_hi − 0,5 × (after_hi − win_lo)` ; Short : `after_lo + 0,5 × (win_hi − after_lo)` | Voir § 3 (ambiguïté majeure H4) |
| Condition de côté | Long exige `POI < prix` ; Short exige `POI > prix` ; sinon skip sans repli | Contrainte dure sans fallback |
| Entrée au marché | Long : `prix ≤ POI × 1,0005` ; Short : `prix ≥ POI × 0,9995` | Bande de 5 bps autour du POI |
| Entrée par ordre limite | Sinon : Long `POI × 0,999` ; Short `POI × 1,001` | Décalage de 10 bps au-delà du POI |
| Réévaluation d'ordre au repos | Ajusté si écart `> 0,1 %`, ou annulé si thèse cassée / inversion / prix trop loin / R:R dégradé | Voir § 3 (ambiguïtés H5 et H6) |
| Formule ROI sur marge | Long : `levier × (prix − entrée) / entrée` ; Short : `levier × (entrée − prix) / entrée` | ROI brut sur prix (hors frais/funding) |
| SL initial | `−35 %` de ROI sur marge (`stopLossLossPercent = 35`), posé dès le fill | Distance prix à ×30 : `35 / 30 = 1,16667 %` |
| Break-even | Dès `ROI ≥ +35 %`, SL remonté au prix d'entrée ; le SL ne recule jamais | Déclencheur prix à ×30 : `+1,16667 %` ; monotonie stricte |
| TP partiel | À `+50 %` de ROI, clôture de `50 %` de la position (`takeProfitCloseFraction = 50`) | Distance prix à ×30 : `+1,66667 %` ; aucune autre clôture partielle |
| TP final | `+100 %` de ROI (`BTC, ETH, SOL, XRP, PUMP`) ; `+150 %` de ROI (`INJ, HYPE, ZEC`) | Distance prix à ×30 : `+3,33333 %` (std) ou `+5,00000 %` (étendu) |
| Contrôle de cohérence SL/TP | Long : `SL < entrée < TP1 < TP2` ; Short : `TP2 < TP1 < entrée < SL` | Validation fail-closed obligatoire |

---

## 2. Traduction mathématique exacte (à causalité stricte, zéro look-ahead)

À chaque horodatage de contrôle $t_k$ (toutes les 10 minutes UTC), l'algorithme ne lit **que les bougies strictement clôturées** avant ou à $t_k$ (`bar_close_time <= t_k`). Le prix courant $P_t$ est le dernier cours clôturé connu à $t_k$ (en simulation 5m : la clôture de la bougie `[t_k - 5m, t_k)`, avec exécution des ordres au marché à l'ouverture de `[t_k, t_k + 5m)` + demi-spread + slippage).

### 2.1 Biais H4 (8 dernières bougies H4 clôturées : $H_1, \dots, H_8$)
Soit $O_i, H_i, L_i, C_i$ les OHLC des 8 dernières bougies H4 clôturées ($i = 1, \dots, 8$, avec $i = 8$ la plus récente).
Sous l'hypothèse principale `H_H4_OHLC` :
$$\text{net}_{H4} = C_8 - O_1, \qquad \text{range}_{H4} = \max_{1 \le i \le 8} H_i - \min_{1 \le i \le 8} L_i$$
$$\text{ratio}_{H4} = \begin{cases} \dfrac{\text{net}_{H4}}{\text{range}_{H4}} & \text{si } \text{range}_{H4} > 0 \\ 0 & \text{sinon} \end{cases}$$
$$\text{bias}_{H4} = \begin{cases} +1 & \text{si } \text{ratio}_{H4} > +0,35 \\ -1 & \text{si } \text{ratio}_{H4} < -0,35 \\ 0 & \text{sinon} \end{cases}$$

*(Variante de sensibilité `H_H4_CLOSE_ONLY` également implémentée et testée : $\text{net} = C_8 - C_1$, $\text{range} = \max C_i - \min C_i$.)*

### 2.2 Fenêtre M15 (16 dernières bougies M15 clôturées : $M_1, \dots, M_{16}$)
$$\text{win\_hi} = \max_{1 \le j \le 16} H_j^{(15m)}, \qquad \text{win\_lo} = \min_{1 \le j \le 16} L_j^{(15m)}$$
$$\text{range\_pct}_{M15} = \frac{\text{win\_hi} - \text{win\_lo}}{P_t}$$
Condition d'activation : $\text{range\_pct}_{M15} \ge 0,004$ ($0,4\%$). Si faux : **skip** (ou annulation de l'ordre au repos existant).

Momentum M15 (utilisé uniquement si $\text{bias}_{H4} = 0$) :
$$\text{mom}_{M15} = \frac{C_{16}^{(15m)} - O_{1}^{(15m)}}{\text{win\_hi} - \text{win\_lo}}$$
Direction retenue :
$$d = \begin{cases} \text{bias}_{H4} & \text{si } \text{bias}_{H4} \neq 0 \\ +1 & \text{si } \text{bias}_{H4} = 0 \text{ et } \text{mom}_{M15} > 0 \\ -1 & \text{si } \text{bias}_{H4} = 0 \text{ et } \text{mom}_{M15} < 0 \\ 0\ (\text{skip}) & \text{sinon} \end{cases}$$

### 2.3 Calcul du POI (Point of Interest)
Soient $j_{\text{lo}} = \arg\min_{1 \le j \le 16} L_j^{(15m)}$ et $j_{\text{hi}} = \arg\max_{1 \le j \le 16} H_j^{(15m)}$ (en cas d'égalité, premier indice d'apparition ; sensibilité au dernier indice également testée).
Sous l'hypothèse structurelle principale `H_POI_INCLUSIVE` (retracement 50 % de l'impulsion post-extrême) :
- Pour un **Long** ($d = +1$) :
  $$\text{after\_hi} = \max_{j_{\text{lo}} \le j \le 16} H_j^{(15m)}, \qquad \text{POI} = \text{after\_hi} - 0,5 \times (\text{after\_hi} - \text{win\_lo}) = \frac{\text{after\_hi} + \text{win\_lo}}{2}$$
- Pour un **Short** ($d = -1$) :
  $$\text{after\_lo} = \min_{j_{\text{hi}} \le j \le 16} L_j^{(15m)}, \qquad \text{POI} = \text{after\_lo} + 0,5 \times (\text{win\_hi} - \text{after\_lo}) = \frac{\text{win\_hi} + \text{after\_lo}}{2}$$

*(Variante de sensibilité `H_POI_STRICT_AFTER` également implémentée : $\text{after\_hi} = \max_{j > j_{\text{lo}}} H_j$ ; si $j_{\text{lo}} = 16$, aucune impulsion haussière postérieure n'existe et le signal est sauté.)*

### 2.4 Condition de côté et type d'entrée
- **Long ($d = +1$)** : exige $\text{POI} < P_t$ (sinon skip, sans repli).
  - Si $P_t \le \text{POI} \times 1,0005$ : **ordre au marché**.
  - Sinon : **ordre limite** à $P_{\text{lim}} = \text{round\_tick}(\text{POI} \times 0,999)$.
- **Short ($d = -1$)** : exige $\text{POI} > P_t$ (sinon skip, sans repli).
  - Si $P_t \ge \text{POI} \times 0,9995$ : **ordre au marché**.
  - Sinon : **ordre limite** à $P_{\text{lim}} = \text{round\_tick}(\text{POI} \times 1,001)$.

### 2.5 Prix des niveaux de sortie (levier $L = 30$)
Pour un prix d'entrée exécuté $E$ et une direction $d \in \{+1, -1\}$ :
- **Stop-loss initial** ($-35\%$ ROI) :
  $$P_{\text{SL},0} = E \times \left(1 - d \cdot \frac{0,35}{L}\right)$$
- **Déclencheur Break-Even** ($+35\%$ ROI) :
  $$P_{\text{BE\_trig}} = E \times \left(1 + d \cdot \frac{0,35}{L}\right) \implies P_{\text{SL}} \leftarrow \max_d(P_{\text{SL}}, E)$$
  *(où $\max_d$ signifie $\max$ pour un long et $\min$ pour un short : le SL ne recule jamais).*
- **Take-profit partiel** ($+50\%$ ROI, clôture de 50 % de la quantité initiale) :
  $$P_{\text{TP1}} = E \times \left(1 + d \cdot \frac{0,50}{L}\right)$$
- **Take-profit final** ($r_{\text{TP2}} \in \{1,00, 1,50\}$, clôture du reste) :
  $$P_{\text{TP2}} = E \times \left(1 + d \cdot \frac{r_{\text{TP2}}}{L}\right)$$
- **Liquidation isolée** (taux de marge de maintenance $m_{\text{maint}}$) :
  $$P_{\text{liq}} \approx E \times \left(1 - d \cdot \left(\frac{1}{L} - m_{\text{maint}}\right)\right)$$
  À $L = 30$ et $m_{\text{maint}} = 0,005$ (0,5 %), la liquidation survient à $\approx 2,83\%$ contre l'entrée (et encore plus proche sur altcoins à $m_{\text{maint}} = 1\%$ : $\approx 2,33\%$).

---

## 3. Catalogue complet des ambiguïtés et hypothèses déclarées

Conformément à la discipline du laboratoire, **aucune règle ambiguë du PDF n'est présentée comme une reproduction garantie**. Chaque zone d'ombre est documentée ci-dessous avec l'hypothèse retenue pour le moteur et la question correspondante à poser à Thybor.

| ID | Zone ambiguë dans le PDF | Problème technique précis | Hypothèse formalisée (V5.2-ORIG) | Sensibilité testée ? |
|---|---|---|---|---|
| **A1** | `after_hi`, `after_lo`, `win_hi`, `win_lo` | Jamais définis dans le PDF ; seul l'usage algébrique dans le POI apparaît. | `win_hi = max(H_1..16)`, `win_lo = min(L_1..16)` sur les 16 bougies M15 clôturées ; `after_hi = max(H[idx_lo:])` ; `after_lo = min(L[idx_hi:])`. | **Oui** (`inclusive` vs `strict_after` : rejet si extrême sur la dernière bougie) |
| **A2** | Biais H4 « 8 dernières clôtures 4h » | `net = close[-1] - open[-8]` vs `close[-1] - close[-8]` ; `range = max(H) - min(L)` vs `max(C) - min(C)`. | `net = C_8 - O_1`, `range = max(H) - min(L)` sur les 8 bougies H4 clôturées. | **Oui** (`ohlc` vs `close_only`) |
| **A3** | Prix au dénominateur de la fenêtre M15 `(haut − bas) / prix` | Clôture courante $P_t$, clôture M15 $C_{16}$, ou milieu $(\text{win\_hi} + \text{win\_lo})/2$ ? | Dernier prix clôturé connu $P_t$ (écart typique < 0,02 % sur le filtre). | Non critique |
| **A4** | Momentum M15 nul quand biais H4 neutre | Aucune bande morte ni règle de tie-break si `net/range == 0`. | Si `mom_M15 == 0`, aucun trade (skip). | Déterministe |
| **A5** | **Bug / asymétrie du seuil de 0,1 % sur ordres au repos** | Le PDF écrit : « ajustés si le nouveau POI s'écarte de plus de 0,1 % du prix de l'ordre ». Or `order_price = old_POI × 0,999` (long). Même si `new_POI == old_POI`, `|new_POI - order_price| / order_price = 0,001 / 0,999 = 0,10010 % > 0,1 %`, ce qui provoquerait une **boucle infinie d'annulation/replacement toutes les 10 minutes** sur les longs (et jamais sur les shorts où `0,001 / 1,001 = 0,0999 % < 0,1 %`). | Comparer le **nouveau prix limite cible** au prix de l'ordre au repos : `|new_limit_price - order_price| / order_price > 0,001` (équivalent à un déplacement du POI > 0,1 %). | Documenté et testé en unitaire |
| **A6** | Invalidation de structure (« si la thèse est cassée ») | Aucune règle chiffrée de cassure de structure dans le PDF. | Un ordre au repos est annulé si : (1) `range_pct_M15 < 0,4 %`, OU (2) inversion de direction (`new_dir != order_dir`), OU (3) `POI` passe du mauvais côté du prix (`POI >= prix` en long / `POI <= prix` en short), OU (4) le prix casse l'extrême structurel (`prix < win_lo` en long / `prix > win_hi` en short). Si une nouvelle thèse valide existe dans l'autre sens, replacement conforme au run ; sinon annulation pure sans replacement. | Explicité dans le journal d'audit |
| **A7** | « Si le prix est trop loin » | Aucun pourcentage maximal de distance entre prix courant et ordre limite n'est indiqué. | Hypothèse paramétrable `max_limit_distance_pct = 0.03` (3,0 %, soit ~2,6× la distance SL et ~1,8× la distance TP1) ; si `|prix - order_price| / prix > 3 %`, annulation et réévaluation. | Paramètre explicite et traçable |
| **A8** | « Si le ratio risque/rendement s'est dégradé » | **Contradiction interne** : les SL (−35 % ROI) et TP (+50 % / +100 % ou +150 % ROI) sont des **pourcentages fixes**, donc le R:R nominal brut est **constant** (2,143 standard ; 2,857 étendu). Comment le R:R peut-il se dégrader ? | Deux interprétations plausibles : (a) **R:R structurel** mesurant la distance du POI à `after_hi`/`after_lo` rapportée à la distance SL (`1,167 %`), ou (b) **R:R net après spread/frais**. En V5.2-ORIG, nous vérifions que le R:R net après coûts estimés reste ≥ 1,5 (`min_net_rr = 1.5`) et journalisons le R:R structurel sans inventer de filtre cachant des signaux ; en variantes améliorées, ce filtre peut être testé séparément. | Question prioritaire pour Thybor |
| **A9** | Base du capital (`solde` vs `équité`) et transferts wallet | Le PDF parle de « solde du compte » puis vérifie « marge libre ≥ 4 % du capital » et mentionne un transfert automatique depuis spot/forex. | En simulation : `capital_base = balance` (solde réalisé), `free_margin = max(0, equity - locked_margin)`, refus si `free_margin < 0.04 * balance`. Aucun transfert fictif externe (capital initial fermé et traçable). | Conservateur |
| **A10** | Ordre intrabar (SL vs BE vs TP1 vs TP2 vs Liquidation) et ROI net vs brut | Sur une même bougie 5m, plusieurs seuils peuvent être traversés ; le ROI du PDF exclut frais et funding. | **Moteur 5.2.1 (corrigé le 2026-11-25).** Liquidation seulement si la bougie **ouvre** au-delà du prix de liquidation (écart) ; stop exécuté à l'ouverture s'il est franchi par un écart, sinon au prix du stop ; puis spread et glissement. Si le stop et un objectif (BE, TP1, TP2) sont touchés dans la même bougie, le stop est réputé touché en premier (`intrabar_policy = conservative`) ; la borne optimiste (`optimistic`) est mesurée à part, et le nombre de ces bougies ambiguës est compté. Sur la bougie où un ordre limite est exécuté, seul le stop est vérifié. *(5.2.0 vérifiait la liquidation avant le stop, sur le plus bas de la bougie : erreur corrigée, résultats conservés.)* **Prix de marque :** les liquidations des futures se font sur le prix de marque, plus lisse que le dernier prix négocié utilisé ici ; avec la règle de l'écart d'ouverture, cela ne peut que surestimer les liquidations. Les seuils suivent la formule exacte du PDF (ROI prix brut) ; les coûts réels (frais, spread, slippage, funding) sont déduits du PnL net. | Déclaré (`approximation` OHLC 5m) |

---

## 4. Questions précises à poser à Thybor avant toute utilisation hors recherche

1. **Définition exacte de `win_hi`, `win_lo`, `after_hi`, `after_lo` :** confirmez-vous que `win_hi` / `win_lo` sont le plus haut / plus bas des 16 dernières bougies M15 clôturées, et que `after_hi` (resp. `after_lo`) est le plus haut après `win_lo` (resp. le plus bas après `win_hi`), en incluant ou excluant la bougie de l'extrême ?
2. **Définition exacte du biais H4 (`net / range`) :** calculez-vous `net = close[-1] - open[-8]` et `range = max(high) - min(low)` sur les 8 dernières bougies H4 clôturées, ou uniquement sur les 8 prix de clôture ?
3. **Seuil de 0,1 % sur les ordres au repos :** confirmez-vous que la comparaison se fait entre le *nouveau prix limite ajusté* et le *prix de l'ordre existant* (car comparer le POI brut au prix limite `POI × 0,999` déclenche un écart de `0,1001 %` à chaque cycle sur les longs) ?
4. **Seuils chiffrés de ré-analyse :** quelle distance maximale définit « prix trop loin » ? Quelle formule mesure la « dégradation du ratio risque/rendement » alors que SL (−35 %) et TP (+50 % / +100–150 %) sont en pourcentage fixe de ROI ?
5. **Broker / Exécution cible :** la stratégie a été conçue pour des **crypto futures perpétuels à marge isolée ×30 sur MoonX** (dont `PUMP` et `HYPE`). Souhaitez-vous vraiment l'exécuter sur des **CFD crypto Vantage via MT5 / FX Mate** (qui n'ont ni marge isolée, ni funding 8h, ni nécessairement les 8 symboles, et qui imposent des lots minimaux incompatibles avec 50 € — voir `COMPATIBILITE_MT5_VANTAGE.md`) ?
6. **Configuration FX Mate :** quel est le gabarit exact configuré avec l'équipe FX Mate pour votre canal Telegram (support des ordres `BUY LIMIT` / `SELL LIMIT`, annulations, modifications de SL, break-even, clôtures partielles 50 %, réponses Telegram `reply_to_message_id`, et règle de dimensionnement de lot configurée dans votre dashboard FX Mate) ?
