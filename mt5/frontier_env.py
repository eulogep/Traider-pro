#!/usr/bin/env python3
"""Isolated MetaTrader 5 environment of the Frontier mission: compile only, never the demo terminal.

    python3 mt5/frontier_env.py check       # isolation checks, nothing is launched
    python3 mt5/frontier_env.py compile     # MetaEditor in the isolated prefix: ATO_Frontier_EA + its include

The environment lives in its own Wine prefix (~/Library/Application Support/ato-frontier-mt5), created on
2026-11-12 with the owner's authorisation. It holds a copy of the three MetaTrader executables and NOTHING of the demo
terminal: no configuration, no history, no robot of the demo session.

Since 2026-11-19 the Strategy Tester runs here (mt5/frontier_tester.py) on a custom symbol made from the lab's data.
Owner decision of 2026-11-19: the terminal may be logged in to one MetaQuotes-Demo account with its INVESTOR
(read-only) password, given through a file kept outside the repository and deleted right after the start. A
read-only login cannot send any order. Without that file, every MetaTrader process is started inside sandbox-exec
with outbound IP denied.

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


def checks() -> list[tuple[str, bool, str]]:
    out = []
    inside = DEMO_PREFIX.resolve() in ROOT.resolve().parents or ROOT.resolve() == DEMO_PREFIX.resolve()
    out.append(("l'environnement Frontier est hors du préfixe de la session démo", not inside, str(ROOT)))
    out.append(("préfixe Wine et exécutables présents", (PREFIX / "drive_c").is_dir() and (MT5 / "metaeditor64.exe").is_file(), str(MT5)))
    # Since 2026-11-19 the terminal of this prefix is launched by mt5/frontier_tester.py. Owner decision of 2026-11-19:
    # it may be logged in to ONE MetaQuotes-Demo account with its INVESTOR (read-only) password, so that the Strategy
    # Tester can run; a read-only login cannot place any order. Its config/ and *.dat are never read by the agent.
    # What must hold: every connection in the logs is to MetaQuotes-Demo and in investor mode, and the only broker
    # history is MetaQuotes-Demo's.
    bad_login = []
    for log in sorted((MT5 / "logs").glob("*.log")) if MT5.is_dir() else []:
        lines = log.read_text(encoding="utf-16", errors="replace").splitlines()
        for i, ln in enumerate(lines):
            if "authorized on" in ln:
                window = " ".join(lines[i:i + 6])
                if "MetaQuotes-Demo" not in ln or "investor" not in window:
                    bad_login.append(ln.strip()[:120])
    out.append(("connexions : seulement MetaQuotes-Demo, en lecture seule (investisseur)", not bad_login, "; ".join(bad_login[:3]) or "conforme"))
    broker_history = []
    for base in (MT5 / "bases").iterdir() if (MT5 / "bases").is_dir() else []:
        if base.is_dir() and base.name not in ("Custom", "Default", "MetaQuotes-Demo"):
            broker_history += [str(p.relative_to(MT5)) for sub in ("history", "ticks", "symbols") if (base / sub).is_dir() for p in (base / sub).iterdir()]
    out.append(("aucun historique d'un autre serveur que MetaQuotes-Demo", not broker_history, ", ".join(broker_history[:5]) or "aucun"))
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
