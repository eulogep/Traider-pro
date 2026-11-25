"""Armand V5.2 (démonstration de l'intégration) — implémentation déterministe : SQUELETTE généré par ato_intake, à compléter.

Interface : celle des familles du laboratoire Frontier (`frontier.strategies`). Une fonction reçoit le contexte des
barres et renvoie des intentions (t_decision, side, stop, target, t_expiry), que le simulateur existant exécute avec
ses coûts. Aucune décision ne doit utiliser une donnée postérieure à t_decision.

Source : Strategie_Armand_V5.2_Cash_Machine.pdf (SHA-256 ed35271d9b615098…). Ambiguïtés non tranchées : A1, A2, A3, A4, A5, A6, A7, A8, A9, A10, A11, A12, A13.
"""

from __future__ import annotations

import pandas as pd

# paramètres repérés dans la source (à renommer et à justifier un par un)
PARAMS = {"p1": "5.2", "p2": "10", "p3": "4", "p4": "30", "p5": "4", "p6": "30", "p7": "8", "p8": "1", "p9": "2", "p10": "30", "p11": "5.2", "p12": "1", "p13": "-35", "p14": "35", "p15": "+35", "p16": "+50", "p17": "50", "p18": "50", "p19": "+100", "p20": "+150"}

# règles candidates de la source :
#   R1 [autre] Stratégie « Armand V5.2 Cash Machine
#   R2 [cadence / temps] L'agent effectue un contrôle toutes les 10 minutes, en forward-test autonome sur
#   R3 [taille / marge] 4 % du capital (solde du compte) par instrument, recalculée à chaque
#   R4 [autre] ×30, en mode isolé.
#   R5 [taille / marge] (marge × levier) / prix, soit (4 % du capital × 30) / prix.
#   R6 [autre] Si le solde est insuffisant, transférer depuis le spot ou le forex
#   R7 [cadence / temps] Les 8 instruments sont évalués à chaque run, sans
#   R8 [autre] Étape 1 — Lire l'état
#   R9 [taille / marge] Étape 2 — Gérer les positions ouvertes (levier ×30, isolé)
#   R10 [taille / marge] pour un long, levier × (prix − entrée) / entrée ;
#   R11 [taille / marge] pour un short, levier × (entrée − prix) / entrée.
#   R12 [autre] Armand V5.2 Cash Machine — page 1
#   R13 [stop / risque] −35 % de ROI sur marge (stopLossLossPercent 35), posé dès
#   R14 [stop / risque] dès que le ROI atteint +35 %, le SL remonte au prix d'entrée.
#   R15 [sortie / objectif] à +50 % de ROI, clôture de 50 % de la position
#   R16 [sortie / objectif] (takeProfitCloseFraction 50).
#   R17 [sortie / objectif] à +100 % de ROI, clôture du reste, sauf pour INJ, HYPE et ZEC où le TP
#   R18 [autre] final est fixé à +150 % de ROI.
#   R19 [sortie / objectif] le TP partiel à +50 % clôture la moitié, le TP
#   R20 [autre] Étape 3 — Détection
#   R21 [filtre / biais] Biais H4 :
#   R22 [sortie / objectif] rapport net/range des 8 dernières clôtures 4h.
#   R23 [autre] supérieur à +0,35, baissier s'il est inférieur à −0,35, neutre sinon.
#   R24 [filtre / biais] Fenêtre M15 :
#   R25 [filtre / biais] le range (haut − bas) / prix doit être d'au moins 0,4 % sur les 16
#   R26 [sortie / objectif] dernières clôtures 15m.
#   R27 [filtre / biais] celle du biais H4.
#   R28 [filtre / biais] Si le biais est neutre, on prend le signe du
#   R29 [filtre / biais] momentum M15 (net/range).
#   R30 [entrée] pour un long, after_hi − 0,5 × (after_hi − win_lo) ;
#   R31 [autre] + 0,5 × (win_hi − after_lo).
#   R32 [entrée] un long exige un POI inférieur au prix, un short exige un POI supérieur au
#   R33 [autre] Sinon, on saute l'instrument, sans solution de repli.
#   R34 [entrée] au marché si le prix traverse le POI (long :
#   R35 [entrée] prix ≤ POI × 1,0005 ;
#   R36 [entrée] prix ≥ POI × 0,9995).
#   R37 [entrée] Sinon, ordre limite au POI ajusté (long :
#   R38 [entrée] POI ×
#   R39 [autre] 0,999 ;
#   R40 [entrée] POI × 1,001).


def generate_intents(ctx, **params) -> pd.DataFrame:
    """Renvoie un DataFrame aux colonnes de `frontier.sim.INTENT_COLUMNS`."""
    raise NotImplementedError("règles à coder depuis la spécification ; ambiguïtés A1, A2, A3, A4, A5, A6, A7, A8, A9, A10, A11, A12, A13 à trancher d'abord")
