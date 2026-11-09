#!/usr/bin/env python3
"""Pause and resume the selection grid BETWEEN two trials, with a checkpoint. The same process continues: nothing is rerun.

    python3 mt5/grid_pause.py pause    # waits for the current trial to be recorded, freezes the grid, proves the tester is free
    python3 mt5/grid_pause.py status
    python3 mt5/grid_pause.py resume   # refuses if a tester is active or if the results changed, continues, checks the next record

Why right after a record: the trial clock keeps running while a process is frozen. Frozen in the middle of a trial, the
grid could wrongly see a timeout on resume; frozen when a record has just been written, it has nothing in progress.
If the grid process is gone (restart of the Mac), `python3 mt5/run_grid.py` continues from the results file.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import signal
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

from run_grid import RESULTS, key, plan
from run_tester import MT5, PREFIX, terminal_running

HERE = Path(__file__).resolve().parent
CHECKPOINT = RESULTS.parent / "grid_pause.json"
HISTORY = RESULTS.parent / "grid_pause_history.jsonl"
INI_DIR = PREFIX / "drive_c/users/user/Documents/ATO"
SETTLE_SECONDS = 15  # a launch that started just before the freeze needs a few seconds to appear in the process list
MAX_SAFE_PAUSE = 900  # see stale_clock below


def ps_text() -> str:
    return subprocess.run(["ps", "ax", "-o", "pid=,state=,command="], capture_output=True, text=True, check=True).stdout


def grid_processes(text: str) -> list[tuple[int, str]]:
    """(pid, state) of the grid interpreter itself; the shell and caffeinate lines around it only mention its name."""
    found = []
    for ln in text.splitlines():
        parts = ln.split(None, 2)
        if len(parts) < 3:
            continue
        words = parts[2].split()
        if Path(words[0]).name.lower().startswith("python") and len(words) > 1 and words[1].endswith("run_grid.py"):
            found.append((int(parts[0]), parts[1]))
    return found


def grid_state(text: str | None = None) -> str:
    """absent, running or paused. A wrapper without its interpreter counts as running: when unsure, the tester stays busy."""
    text = ps_text() if text is None else text
    procs = grid_processes(text)
    if procs:
        return "paused" if all(state.startswith("T") for _, state in procs) else "running"
    return "running" if any("run_grid.py" in ln and "caffeinate" in ln for ln in text.splitlines()) else "absent"


def process_state(pid: int) -> str:
    return subprocess.run(["ps", "-o", "state=", "-p", str(pid)], capture_output=True, text=True, check=False).stdout.strip()


def count_records(path: Path) -> int:
    return sum(1 for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()) if path.exists() else 0


def stop_after_next_record(pid: int, results: Path, timeout: float) -> dict | None:
    """Freezes pid as soon as a record has been appended to results. None, and no freeze at all, if none comes in time."""
    size = results.stat().st_size if results.exists() else 0
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if results.exists() and results.stat().st_size > size:
            os.kill(pid, signal.SIGSTOP)
            return json.loads(results.read_text(encoding="utf-8").splitlines()[-1])
        time.sleep(0.002)
    return None


def next_key(last: str) -> str | None:
    keys = [key(j) for j in plan()]
    i = keys.index(last)
    return keys[i + 1] if i + 1 < len(keys) else None


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pause(wait: float) -> None:
    if CHECKPOINT.exists():
        sys.exit(f"Déjà en pause : {CHECKPOINT}")
    procs = grid_processes(ps_text())
    if len(procs) != 1 or procs[0][1].startswith("T"):
        sys.exit(f"BLOCAGE : un seul processus de grille actif attendu, trouvé {procs}. Rien n'a été modifié.")
    pid = procs[0][0]
    print(f"Attente de la fin de l'essai en cours (grille {pid})…", flush=True)
    rec = stop_after_next_record(pid, RESULTS, wait)
    if rec is None:
        sys.exit(f"BLOCAGE : aucun essai terminé en {wait:.0f} s. La grille n'a pas été touchée.")
    if not process_state(pid).startswith("T"):
        sys.exit(f"BLOCAGE : signal envoyé mais processus {pid} dans l'état {process_state(pid)!r}. Inspecter avant d'agir.")
    following = next_key(rec["key"])
    stamp = RESULTS.stat().st_mtime
    print(f"Grille gelée après {rec['key']} ({'rapport valide' if rec.get('summary') else 'SANS RÉSUMÉ'}). Vérification du testeur…", flush=True)
    time.sleep(SETTLE_SECONDS)
    while terminal_running():  # a launch that slipped through runs to its end by itself, it is never killed
        print("Un testeur finit son essai, attente…", flush=True)
        time.sleep(5)
    ini = INI_DIR / f"{following}.ini" if following else None
    launched = bool(ini and ini.exists() and ini.stat().st_mtime >= stamp)
    report = MT5 / "ATO" / f"{following}.htm"
    cp = {"paused_at": datetime.now(UTC).isoformat(timespec="seconds"), "paused_epoch": time.time(), "pid": pid, "records": count_records(RESULTS),
          "results_sha256": sha(RESULTS), "last_key": rec["key"], "last_record_valid": bool(rec.get("summary")) and not rec.get("error"),
          "next_key": following, "next_already_launched": launched,
          # the grid printed nothing yet about the launch, or it did and the terminal never came: its clock started before the freeze
          "pending_report": report.name if launched and report.exists() else None}
    log = (HERE / "results" / "grid.log")
    cp["stale_clock"] = bool(following) and not launched and log.exists() and f"({following})" in log.read_text(encoding="utf-8").splitlines()[-1]
    CHECKPOINT.write_text(json.dumps(cp, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(cp, ensure_ascii=False, indent=1))
    print(f"Point de reprise écrit. Testeur libre : {not terminal_running()}. Grille : {grid_state()}.")


def resume(wait: float) -> None:
    if not CHECKPOINT.exists():
        sys.exit("Aucune pause en cours.")
    cp = json.loads(CHECKPOINT.read_text(encoding="utf-8"))
    if terminal_running():
        sys.exit("BLOCAGE : un testeur est actif. La grille reste gelée.")
    if sha(RESULTS) != cp["results_sha256"]:
        sys.exit("BLOCAGE : le fichier de résultats a changé pendant la pause. La grille reste gelée, à inspecter.")
    procs = dict(grid_processes(ps_text()))
    pid = cp["pid"]
    if pid not in procs:
        sys.exit(f"Processus {pid} disparu. Reprise depuis le fichier : python3 mt5/run_grid.py ({cp['records']} essais conservés).")
    if not procs[pid].startswith("T"):
        sys.exit(f"BLOCAGE : processus {pid} non gelé (état {procs[pid]}).")
    elapsed = time.time() - cp["paused_epoch"]
    if cp.get("stale_clock") and elapsed > MAX_SAFE_PAUSE:
        print(f"ATTENTION : pause de {elapsed:.0f} s et horloge de {cp['next_key']} déjà lancée : contrôler son enregistrement.", flush=True)
    size = RESULTS.stat().st_size
    os.kill(pid, signal.SIGCONT)
    time.sleep(0.5)
    state = process_state(pid)
    if state.startswith("T"):
        sys.exit(f"BLOCAGE : processus {pid} encore gelé après la reprise.")
    with HISTORY.open("a", encoding="utf-8") as f:
        f.write(json.dumps({**cp, "resumed_at": datetime.now(UTC).isoformat(timespec="seconds"), "pause_seconds": round(elapsed)}, ensure_ascii=False) + "\n")
    CHECKPOINT.unlink()
    print(f"Grille reprise (processus {pid}, état {state}) après {elapsed:.0f} s de pause. Attente de l'essai suivant : {cp['next_key']}…", flush=True)
    end = time.monotonic() + wait
    while time.monotonic() < end:
        if RESULTS.stat().st_size > size:
            rec = json.loads(RESULTS.read_text(encoding="utf-8").splitlines()[-1])
            ok = rec["key"] == cp["next_key"] and bool(rec.get("summary")) and not rec.get("error")
            print(f"{'OK' if ok else 'À INSPECTER'} : {rec['key']}, {count_records(RESULTS)} essais, attendu {cp['next_key']}, net {(rec.get('summary') or {}).get('net')}")
            if not ok:
                sys.exit(1)
            return
        time.sleep(1)
    print(f"Aucun nouvel enregistrement en {wait:.0f} s : la grille tourne peut-être encore sur un long essai, à vérifier.")


def status() -> None:
    print(f"Grille : {grid_state()} ; testeur actif : {terminal_running()} ; essais enregistrés : {count_records(RESULTS)}")
    if CHECKPOINT.exists():
        print(CHECKPOINT.read_text(encoding="utf-8"))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["pause", "resume", "status"])
    ap.add_argument("--wait", type=float, default=1500.0)
    a = ap.parse_args()
    if a.command == "pause":
        pause(a.wait)
    elif a.command == "resume":
        resume(a.wait)
    else:
        status()


if __name__ == "__main__":
    main()
