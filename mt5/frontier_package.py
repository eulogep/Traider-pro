#!/usr/bin/env python3
"""Assemble the presentation package of ATO Frontier 0.1.0: sources and documents only, no binary, no data.

    python3 mt5/frontier_package.py     # writes mt5/results/frontier_package/ATO_Frontier_0.1.0.zip (git-ignored)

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
FILES = {
    "LISEZ-MOI.md": MT5 / "FRONTIER_PACKAGE_LISEZMOI.md",
    "ATO_Frontier_EA.mq5": MT5 / "experts" / "ATO_Frontier_EA.mq5",
    "AtoFrontierRisk.mqh": MT5 / "experts" / "AtoFrontierRisk.mqh",
    "FRONTIER_ROBOT.md": MT5 / "FRONTIER_ROBOT.md",
    "BROKER_CHECKLIST.md": MT5 / "BROKER_CHECKLIST.md",
    "CLASSEMENT_ET_ELIGIBILITE.md": REPO / "quant" / "frontier" / "reports" / "2026-11-13_CLASSEMENT_ET_ELIGIBILITE.md",
}
OUT = MT5 / "results" / "frontier_package" / "ATO_Frontier_0.1.0.zip"


def build(out: Path = OUT) -> list[str]:
    out.parent.mkdir(parents=True, exist_ok=True)
    sums = [f"{hashlib.sha256(src.read_bytes()).hexdigest()}  {name}" for name, src in FILES.items()]
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, src in FILES.items():
            z.write(src, f"ATO_Frontier_0.1.0/{name}")
        z.writestr("ATO_Frontier_0.1.0/SHA256SUMS", "\n".join(sums) + "\n")
    return sums


if __name__ == "__main__":
    for line in build():
        print(line[:16], line[66:])
    print(f"paquet écrit : {OUT}")
    sys.exit(0)
