#!/usr/bin/env python3
"""Assemble the delivery package of ATO Frontier: sources and documents only, no binary, no market data, no account file.

    python3 mt5/frontier_package.py     # writes mt5/results/frontier_package/ATO_Frontier_<VERSION>.zip (git-ignored)

The robot is delivered as source: it only runs in the Strategy Tester and must be compiled in the reader's own
terminal. Nothing here sends an order, reads a credential or contacts a network.
"""
from __future__ import annotations

import hashlib
import sys
import zipfile
from pathlib import Path

MT5 = Path(__file__).resolve().parent
REPO = MT5.parent
VERSION = "0.2.0"
FILES = {
    "LISEZ-MOI.md": MT5 / "FRONTIER_PACKAGE_LISEZMOI.md",
    "ATO_Frontier_EA.mq5": MT5 / "experts" / "ATO_Frontier_EA.mq5",
    "AtoFrontierRisk.mqh": MT5 / "experts" / "AtoFrontierRisk.mqh",
    "FRONTIER_ROBOT.md": MT5 / "FRONTIER_ROBOT.md",
    "BROKER_CHECKLIST.md": MT5 / "BROKER_CHECKLIST.md",
    "CLASSEMENT_ET_ELIGIBILITE.md": REPO / "quant" / "frontier" / "reports" / "2026-11-13_CLASSEMENT_ET_ELIGIBILITE.md",
    "VERIFICATION_2026-11-19.md": REPO / "quant" / "frontier" / "verification_2026-11-19" / "RAPPORT_VERIFICATION.md",
    "AUDIT_PERFORMANCES_2026-11-19.md": REPO / "quant" / "frontier" / "audit_2026-11-19" / "RAPPORT_THYBOR.md",
    "PROCEDURES_TEST_ET_ARRET.md": MT5 / "FRONTIER_PROCEDURES.md",
    "resultats_testeur/comparaison_reference.json": REPO / "quant" / "frontier" / "verification_2026-11-19" / "mt5" / "comparaison_reference.json",
    "resultats_testeur/scenarios.json": REPO / "quant" / "frontier" / "verification_2026-11-19" / "mt5" / "scenarios.json",
}
OUT = MT5 / "results" / "frontier_package" / f"ATO_Frontier_{VERSION}.zip"


def build(out: Path = OUT) -> list[str]:
    out.parent.mkdir(parents=True, exist_ok=True)
    sums = [f"{hashlib.sha256(src.read_bytes()).hexdigest()}  {name}" for name, src in FILES.items()]
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, src in FILES.items():
            z.write(src, f"ATO_Frontier_{VERSION}/{name}")
        z.writestr(f"ATO_Frontier_{VERSION}/SHA256SUMS", "\n".join(sums) + "\n")
    return sums


if __name__ == "__main__":
    for line in build():
        print(line[:16], line[66:])
    print(f"paquet écrit : {OUT}")
    sys.exit(0)
