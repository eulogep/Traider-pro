#!/usr/bin/env python3
"""Isolated MetaTrader 5 environment of the Frontier mission: compile only, never the demo terminal.

    python3 mt5/frontier_env.py check       # isolation checks, nothing is launched
    python3 mt5/frontier_env.py compile     # MetaEditor in the isolated prefix: ATO_Frontier_EA + its include

The environment lives in its own Wine prefix (~/Library/Application Support/ato-frontier-mt5), created on
2026-11-12 with the owner's authorisation. It holds a copy of the three MetaTrader executables and of the standard
MQL5 headers, and NOTHING of the demo terminal: no account, no configuration, no history, no robot of the demo
session. It has no account, so the Strategy Tester cannot run there until the owner connects a separate demo account.

This script never touches the demo terminal's prefix: it refuses to work if its own paths resolve inside it, and it
refuses to compile while a MetaTrader terminal is running. It reads no credential and launches no terminal.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HOME = Path.home()
DEMO_PREFIX = HOME / "Library/Application Support/net.metaquotes.wine.metatrader5"   # the demo session: never written, never launched
ROOT = HOME / "Library/Application Support/ato-frontier-mt5"
PREFIX = ROOT / "prefix"
MT5 = PREFIX / "drive_c/Frontier_MT5"
EXPERTS = MT5 / "MQL5/Experts/Frontier"
WINE = Path("/Applications/MetaTrader 5.app/Contents/SharedSupport/wine/bin/wine")
REPO_EXPERTS = Path(__file__).resolve().parent / "experts"
SOURCES = ("ATO_Frontier_EA.mq5", "AtoFrontierRisk.mqh")
FORBIDDEN_IN_ENV = ("config", "Config", "Bases", "Tester", "logs", "Profiles")   # what an account-bound terminal would have


def checks() -> list[tuple[str, bool, str]]:
    out = []
    inside = DEMO_PREFIX.resolve() in ROOT.resolve().parents or ROOT.resolve() == DEMO_PREFIX.resolve()
    out.append(("l'environnement Frontier est hors du préfixe de la session démo", not inside, str(ROOT)))
    out.append(("préfixe Wine et exécutables présents", (PREFIX / "drive_c").is_dir() and (MT5 / "metaeditor64.exe").is_file(), str(MT5)))
    present = [n for n in FORBIDDEN_IN_ENV if (MT5 / n).exists() and any((MT5 / n).iterdir())] if MT5.is_dir() else []
    accounts = [str(p.relative_to(MT5)) for p in MT5.rglob("accounts.dat")] if MT5.is_dir() else []
    out.append(("aucun compte, aucune configuration ni historique dans l'environnement", not accounts and "Bases" not in present, ", ".join(present + accounts) or "rien"))
    demo_robot = [p.name for p in EXPERTS.glob("*") if "Pilot" in p.name or "Demo" in p.name] if EXPERTS.is_dir() else []
    out.append(("aucun fichier du robot ATO Gold Pilot dans l'environnement", not demo_robot, ", ".join(demo_robot) or "aucun"))
    ps = subprocess.run(["ps", "ax", "-o", "command"], capture_output=True, text=True, check=True).stdout
    running = [ln for ln in ps.splitlines() if "terminal64.exe" in ln or "MetaTrader 5.app/Contents/MacOS" in ln]
    out.append(("aucun terminal MetaTrader en cours d'exécution", not running, f"{len(running)} processus"))
    return out


def compile_sources() -> int:
    failed = [name for name, ok, _ in checks() if not ok]
    if failed:
        print("refusé :", " ; ".join(failed))
        return 2
    EXPERTS.mkdir(parents=True, exist_ok=True)
    for name in SOURCES:
        shutil.copyfile(REPO_EXPERTS / name, EXPERTS / name)
    log, binary = EXPERTS / "ATO_Frontier_EA.log", EXPERTS / "ATO_Frontier_EA.ex5"
    for old in (log, binary):
        old.unlink(missing_ok=True)
    marker = ROOT / "TEMOIN_COMPILATION"
    marker.write_text(str(time.time()), encoding="utf-8")
    env = {**os.environ, "WINEPREFIX": str(PREFIX), "WINEDEBUG": "-all"}
    subprocess.run([str(WINE), "metaeditor64.exe", "/portable", "/compile:MQL5\\Experts\\Frontier\\ATO_Frontier_EA.mq5", "/log"],
                   env=env, cwd=MT5, timeout=300, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    text = log.read_text(encoding="utf-16", errors="replace") if log.exists() else ""
    result = next((ln.strip() for ln in reversed(text.splitlines()) if "Result:" in ln), "aucun résultat du compilateur")
    for ln in text.splitlines():
        if " error " in ln or " warning " in ln:
            print(ln.strip()[:220])
    print(result)
    touched = [p for p in DEMO_PREFIX.rglob("*") if p.is_file() and p.stat().st_mtime > marker.stat().st_mtime] if DEMO_PREFIX.is_dir() else []
    print(f"fichiers écrits dans l'environnement de la session démo pendant la compilation : {len(touched)}")
    ok = "0 errors" in result and binary.exists() and not touched
    return 0 if ok else 1


def main(argv: list[str]) -> int:
    if len(argv) != 2 or argv[1] not in ("check", "compile"):
        print(__doc__)
        return 2
    if argv[1] == "check":
        results = checks()
        for name, ok, info in results:
            print(f"{'PASS' if ok else 'FAIL'}  {name} — {info}")
        return 0 if all(ok for _, ok, _ in results) else 1
    return compile_sources()


if __name__ == "__main__":
    sys.exit(main(sys.argv))
