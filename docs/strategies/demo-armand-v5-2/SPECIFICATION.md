# Armand V5.2 (démonstration de l'intégration) — spécification (brouillon généré, à compléter)

**Source :** `Strategie_Armand_V5.2_Cash_Machine.pdf` (pdf, 73081 octets, SHA-256 `ed35271d9b615098099d71ee2d2e3fbd8abd481326e275d39d93aa19d24b7ea4`).
**Statut : brouillon technique.** Aucune règle n'est tranchée par l'outil. Chaque ambiguïté ci-dessous doit recevoir une réponse de l'auteur ou une hypothèse datée et justifiée avant tout codage définitif.
**Validation financière : NON COMMENCÉE : exige un protocole pré-enregistré, des données jamais consultées et des coûts réalistes.**

## 1. Règles candidates (phrases du document qui contiennent une condition, un nombre ou une comparaison)

| # | Catégorie supposée | Texte |
|---|---|---|
| R1 | autre | Stratégie « Armand V5.2 Cash Machine |
| R2 | cadence / temps | L'agent effectue un contrôle toutes les 10 minutes, en forward-test autonome sur |
| R3 | taille / marge | 4 % du capital (solde du compte) par instrument, recalculée à chaque |
| R4 | autre | ×30, en mode isolé. |
| R5 | taille / marge | (marge × levier) / prix, soit (4 % du capital × 30) / prix. |
| R6 | autre | Si le solde est insuffisant, transférer depuis le spot ou le forex |
| R7 | cadence / temps | Les 8 instruments sont évalués à chaque run, sans |
| R8 | autre | Étape 1 — Lire l'état |
| R9 | taille / marge | Étape 2 — Gérer les positions ouvertes (levier ×30, isolé) |
| R10 | taille / marge | pour un long, levier × (prix − entrée) / entrée ; |
| R11 | taille / marge | pour un short, levier × (entrée − prix) / entrée. |
| R12 | autre | Armand V5.2 Cash Machine — page 1 |
| R13 | stop / risque | −35 % de ROI sur marge (stopLossLossPercent 35), posé dès |
| R14 | stop / risque | dès que le ROI atteint +35 %, le SL remonte au prix d'entrée. |
| R15 | sortie / objectif | à +50 % de ROI, clôture de 50 % de la position |
| R16 | sortie / objectif | (takeProfitCloseFraction 50). |
| R17 | sortie / objectif | à +100 % de ROI, clôture du reste, sauf pour INJ, HYPE et ZEC où le TP |
| R18 | autre | final est fixé à +150 % de ROI. |
| R19 | sortie / objectif | le TP partiel à +50 % clôture la moitié, le TP |
| R20 | autre | Étape 3 — Détection |
| R21 | filtre / biais | Biais H4 : |
| R22 | sortie / objectif | rapport net/range des 8 dernières clôtures 4h. |
| R23 | autre | supérieur à +0,35, baissier s'il est inférieur à −0,35, neutre sinon. |
| R24 | filtre / biais | Fenêtre M15 : |
| R25 | filtre / biais | le range (haut − bas) / prix doit être d'au moins 0,4 % sur les 16 |
| R26 | sortie / objectif | dernières clôtures 15m. |
| R27 | filtre / biais | celle du biais H4. |
| R28 | filtre / biais | Si le biais est neutre, on prend le signe du |
| R29 | filtre / biais | momentum M15 (net/range). |
| R30 | entrée | pour un long, after_hi − 0,5 × (after_hi − win_lo) ; |
| R31 | autre | + 0,5 × (win_hi − after_lo). |
| R32 | entrée | un long exige un POI inférieur au prix, un short exige un POI supérieur au |
| R33 | autre | Sinon, on saute l'instrument, sans solution de repli. |
| R34 | entrée | au marché si le prix traverse le POI (long : |
| R35 | entrée | prix ≤ POI × 1,0005 ; |
| R36 | entrée | prix ≥ POI × 0,9995). |
| R37 | entrée | Sinon, ordre limite au POI ajusté (long : |
| R38 | entrée | POI × |
| R39 | autre | 0,999 ; |
| R40 | entrée | POI × 1,001). |
| R41 | entrée | ils sont ajustés si le nouveau POI s'écarte de plus de 0,1 % du |
| R42 | autre | Sinon, ils sont conservés. |
| R43 | entrée | Pour chaque ordre au repos, l'agent revérifie le biais H4, la fenêtre M15, la |
| R44 | entrée | Si la thèse est cassée, si le POI s'est déplacé, si la direction |
| R45 | stop / risque | s'est inversée, si le prix est trop loin ou si le ratio risque/rendement s'est dégradé, |
| R46 | autre | Étape 4 — Ouverture |
| R47 | taille / marge | open_futures_limit_order (limite), avec une marge égale à 4 % du capital, un |
| R48 | taille / marge | levier de 30 et marginMode isolated. |
| R49 | autre | Armand V5.2 Cash Machine — page 2 |
| R50 | stop / risque | Dès le fill, l'agent attache le SL à −35 % (stopLossLossPercent 35), puis gère via |
| R51 | sortie / objectif | set_futures_tp_sl le break-even à +35 %, le TP partiel à +50 % (50 % de la |
| R52 | sortie / objectif | position) et le TP final à +100 % (+150 % pour INJ, HYPE et ZEC). |
| R53 | sortie / objectif | pour un long, le TP est au-dessus de |
| R54 | stop / risque | l'entrée et le SL en dessous ; |
| R55 | sortie / objectif | pour un short, le TP est en dessous et le SL |
| R56 | autre | au-dessus. |
| R57 | autre | Si une position a été |
| R58 | taille / marge | requise, soit 4 % du capital par position. |
| R59 | cadence / temps | les 8 instruments sont scannés à chaque run. |
| R60 | taille / marge | Marge fixe de 4 % du capital par trade, sans renfort ni |
| R61 | autre | Armand V5.2 Cash Machine — page 3 |

## 2. Paramètres repérés

| Valeur | Unité | Contexte |
|---|---|---|
| 5.2 | — | Stratégie « Armand V5.2 Cash Machine |
| 10 | minutes | L'agent effectue un contrôle toutes les 10 minutes, en forward-test autonome sur |
| 4 | % | 4 % du capital (solde du compte) par instrument, recalculée à chaque |
| 30 | — | ×30, en mode isolé. |
| 4 | % | (marge × levier) / prix, soit (4 % du capital × 30) / prix. |
| 30 | — | (marge × levier) / prix, soit (4 % du capital × 30) / prix. |
| 8 | — | Les 8 instruments sont évalués à chaque run, sans |
| 1 | — | Étape 1 — Lire l'état |
| 2 | — | Étape 2 — Gérer les positions ouvertes (levier ×30, isolé) |
| 30 | — | Étape 2 — Gérer les positions ouvertes (levier ×30, isolé) |
| 5.2 | — | Armand V5.2 Cash Machine — page 1 |
| 1 | — | Armand V5.2 Cash Machine — page 1 |
| -35 | % | −35 % de ROI sur marge (stopLossLossPercent 35), posé dès |
| 35 | — | −35 % de ROI sur marge (stopLossLossPercent 35), posé dès |
| +35 | % | dès que le ROI atteint +35 %, le SL remonte au prix d'entrée. |
| +50 | % | à +50 % de ROI, clôture de 50 % de la position |
| 50 | % | à +50 % de ROI, clôture de 50 % de la position |
| 50 | — | (takeProfitCloseFraction 50). |
| +100 | % | à +100 % de ROI, clôture du reste, sauf pour INJ, HYPE et ZEC où le TP |
| +150 | % | final est fixé à +150 % de ROI. |
| +50 | % | le TP partiel à +50 % clôture la moitié, le TP |
| 3 | — | Étape 3 — Détection |
| 4 | — | Biais H4 : |
| 8 | — | rapport net/range des 8 dernières clôtures 4h. |
| 4 | h | rapport net/range des 8 dernières clôtures 4h. |
| +0.35 | — | supérieur à +0,35, baissier s'il est inférieur à −0,35, neutre sinon. |
| -0.35 | — | supérieur à +0,35, baissier s'il est inférieur à −0,35, neutre sinon. |
| 15 | — | Fenêtre M15 : |
| 0.4 | % | le range (haut − bas) / prix doit être d'au moins 0,4 % sur les 16 |
| 16 | — | le range (haut − bas) / prix doit être d'au moins 0,4 % sur les 16 |
| 15 | — | dernières clôtures 15m. |
| 4 | — | celle du biais H4. |
| 15 | — | momentum M15 (net/range). |
| -0.5 | × | pour un long, after_hi − 0,5 × (after_hi − win_lo) ; |
| +0.5 | × | + 0,5 × (win_hi − after_lo). |
| 1.0005 | — | prix ≤ POI × 1,0005 ; |
| 0.9995 | — | prix ≥ POI × 0,9995). |
| 0.999 | — | 0,999 ; |
| 1.001 | — | POI × 1,001). |
| 0.1 | % | ils sont ajustés si le nouveau POI s'écarte de plus de 0,1 % du |
| 4 | — | Pour chaque ordre au repos, l'agent revérifie le biais H4, la fenêtre M15, la |
| 15 | — | Pour chaque ordre au repos, l'agent revérifie le biais H4, la fenêtre M15, la |
| 4 | — | Étape 4 — Ouverture |
| 4 | % | open_futures_limit_order (limite), avec une marge égale à 4 % du capital, un |
| 30 | — | levier de 30 et marginMode isolated. |
| 5.2 | — | Armand V5.2 Cash Machine — page 2 |
| 2 | — | Armand V5.2 Cash Machine — page 2 |
| -35 | % | Dès le fill, l'agent attache le SL à −35 % (stopLossLossPercent 35), puis gère via |
| 35 | — | Dès le fill, l'agent attache le SL à −35 % (stopLossLossPercent 35), puis gère via |
| +35 | % | set_futures_tp_sl le break-even à +35 %, le TP partiel à +50 % (50 % de la |
| +50 | % | set_futures_tp_sl le break-even à +35 %, le TP partiel à +50 % (50 % de la |
| 50 | % | set_futures_tp_sl le break-even à +35 %, le TP partiel à +50 % (50 % de la |
| +100 | % | position) et le TP final à +100 % (+150 % pour INJ, HYPE et ZEC). |
| +150 | % | position) et le TP final à +100 % (+150 % pour INJ, HYPE et ZEC). |
| 4 | % | requise, soit 4 % du capital par position. |
| 8 | — | les 8 instruments sont scannés à chaque run. |
| 4 | % | Marge fixe de 4 % du capital par trade, sans renfort ni |
| 5.2 | — | Armand V5.2 Cash Machine — page 3 |
| 3 | — | Armand V5.2 Cash Machine — page 3 |

## 3. Ambiguïtés détectées

| ID | Type | Élément | Question à poser |
|---|---|---|---|
| A1 | identifiant non défini | after_hi | Que désigne exactement « after_hi » (calcul, fenêtre, bougies prises en compte) ? |
| A2 | identifiant non défini | after_lo | Que désigne exactement « after_lo » (calcul, fenêtre, bougies prises en compte) ? |
| A3 | identifiant non défini | win_hi | Que désigne exactement « win_hi » (calcul, fenêtre, bougies prises en compte) ? |
| A4 | identifiant non défini | win_lo | Que désigne exactement « win_lo » (calcul, fenêtre, bougies prises en compte) ? |
| A5 | qualificatif sans seuil | « trop loin » : s'est inversée, si le prix est trop loin ou si le ratio risque/rendement s'est dégradé, | Quel seuil chiffré définit « trop loin » dans : « s'est inversée, si le prix est trop loin ou si le ratio risque/rendement s'est dégradé, » ? |
| A6 | qualificatif sans seuil | « dégradé » : s'est inversée, si le prix est trop loin ou si le ratio risque/rendement s'est dégradé, | Quel seuil chiffré définit « dégradé » dans : « s'est inversée, si le prix est trop loin ou si le ratio risque/rendement s'est dégradé, » ? |
| A7 | qualificatif sans seuil | « cassée » : Si la thèse est cassée, si le POI s'est déplacé, si la direction | Quel seuil chiffré définit « cassée » dans : « Si la thèse est cassée, si le POI s'est déplacé, si la direction » ? |
| A8 | qualificatif sans seuil | « structure » : structure et le POI. | Quel seuil chiffré définit « structure » dans : « structure et le POI. » ? |
| A9 | qualificatif sans seuil | « qualité » : La qualité prime sur la quantité, mais l'agent doit rester | Quel seuil chiffré définit « qualité » dans : « La qualité prime sur la quantité, mais l'agent doit rester » ? |
| A10 | qualificatif sans seuil | « décisive » : Il agit de façon décisive et autonome, sans poser de | Quel seuil chiffré définit « décisive » dans : « Il agit de façon décisive et autonome, sans poser de » ? |
| A11 | élément absent | coûts (frais, spread, glissement) | Le document ne précise pas : coûts (frais, spread, glissement). Que faut-il utiliser ? |
| A12 | élément absent | fuseau horaire | Le document ne précise pas : fuseau horaire. Que faut-il utiliser ? |
| A13 | contradiction possible | ratio rendement/risque avec stop et objectifs fixes | Comment le ratio rendement/risque peut-il varier si le stop et les objectifs sont fixés en pourcentage ? |

## 4. Signaux d'alerte

- levier élevé : un stop serré devient proche du prix de liquidation, et une suite de pertes vide le compte vite
- seuls les gains seraient signalés : biais de sélection dans tout résultat rapporté
- transferts automatiques entre portefeuilles : hors du périmètre d'une stratégie, à ne jamais automatiser
- décision confiée à un agent : à remplacer par des règles déterministes et vérifiables
- promesse de gain : aucune valeur de preuve

## 6. Étapes suivantes

1. Obtenir les réponses aux questions (fichier `QUESTIONS.md`), ou consigner une hypothèse datée par ambiguïté.
2. Coder les règles dans `strategy_stub.py`, une fonction déterministe qui renvoie des intentions, sans regard vers le futur ; tests de causalité.
3. Rédiger et commiter le protocole (`PREREGISTRATION_DRAFT.md`) **avant** tout passage sur des données.
4. Mesurer avec le simulateur existant (Frontier pour l'intrajournalier, Armand pour les futures à marge isolée), aux coûts nominal, stressé et sévère, avec un placebo.
5. Publier les signaux, si demandé, par `platform.signals` (canal simulé), jamais vers un compte.
