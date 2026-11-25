#!/usr/bin/env python3
"""Strategy intake: a resource in, a specification draft, its ambiguities, questions, code skeleton and
pre-registration draft out. Nothing is decided, run or validated.

    cd quant && PYTHONPATH=src .venv/bin/python scripts/ato_intake.py <file> --title "Nom" --kind pdf|transcript|rules|config|history|hypothesis \
        [--out ../docs/strategies/<slug>] [--register --shared-by Thybor]

--register also adds the resource to the research library (fingerprint, read-only copy, 14-section fiche draft) with
the library's own tool. Without it, the command to run is printed.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from ai_trader_optimizer.platform.intake import KINDS, intake, library_add_command

REPO = Path(__file__).resolve().parents[2]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", type=Path)
    ap.add_argument("--title", required=True)
    ap.add_argument("--kind", required=True, choices=KINDS)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--register", action="store_true")
    ap.add_argument("--shared-by", default="inconnu")
    a = ap.parse_args()
    rep = intake(a.file, title=a.title, kind=a.kind)
    out = a.out or REPO / "docs" / "strategies" / rep.slug()
    for p in rep.write(out):
        print("écrit :", p)
    text_copy = out / "source.txt"
    if rep.text:
        text_copy.write_text(rep.text, encoding="utf-8")
    print(f"{len(rep.rules)} règles candidates, {len(rep.parameters)} paramètres, {len(rep.ambiguities)} ambiguïtés, {len(rep.risk_flags)} signaux d'alerte")
    print(f"validation financière : {rep.financial_validation}")
    cmd = library_add_command(rep, text_copy if rep.text else a.file.resolve(), a.file.resolve(), a.shared_by)
    if a.register:
        return subprocess.run(cmd, cwd=REPO, check=False).returncode
    print("pour l'ajouter à la bibliothèque :", " ".join(f'"{c}"' if " " in c else c for c in cmd))
    return 0


if __name__ == "__main__":
    sys.exit(main())
