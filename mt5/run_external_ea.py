#!/usr/bin/env python3
"""Backtest the pilot trader's robots (closed .ex5) in MT5's STRATEGY TESTER. Requested by the owner on 2026-11-08.

    python3 mt5/run_external_ea.py v370 --from 2026.01.01 --to 2026.10.31 --model 0 --name control \
        --set "InpAutoLotsValue=3"

* Only the three robots below can be launched, and only in the tester: its orders are simulated, nothing reaches an
  account. `AllowLiveTrading=0`, `AllowDllImport=0`, no credential read or passed, the terminal closes itself.
* Robot parameters come from the owner's saved tester profile; --set overrides some of them.
* Reports land in mt5/results/external/ (not versioned) and are read by external_lab like any other MT5 report.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import time
from pathlib import Path

from run_tester import ENV, MT5, PREFIX, WIN_MT5, WINE, terminal_running

ROBOTS = {
    "v370": "Gold Grid Strategy V3.70 EA",
    "x41": "Gold Grid Strategy X V4.1 EA",
    "gold": "Gold EA",
}
OUT = Path(__file__).resolve().parent / "results" / "external"


def run(robot: str, from_date: str, to_date: str, model: int, period: str, name: str, overrides: list[str],
        deposit: int, leverage: int, timeout: int) -> Path:
    if terminal_running():
        sys.exit("MetaTrader 5 est ouvert : fermez-le d'abord.")
    expert = ROBOTS[robot]
    profile = MT5 / "MQL5/Profiles/Tester"
    base = profile / f"{expert}.set"
    values: dict[str, str] = {}
    if base.exists():  # the owner's own saved parameters
        for line in base.read_bytes().decode("utf-16", errors="replace").splitlines():
            if "=" in line and not line.startswith(";"):
                k, _, v = line.partition("=")
                values[k.strip()] = v.split("||")[0].strip()
    for item in overrides:
        k, _, v = item.partition("=")
        if k not in values and base.exists():
            sys.exit(f"Paramètre inconnu pour {expert} : {k}")
        values[k] = v
    set_name = f"ATO_{name}.set"
    if values:
        (profile / set_name).write_text("\n".join(f"{k}={v}" for k, v in values.items()) + "\n", encoding="utf-16")
    (MT5 / "ATO").mkdir(exist_ok=True)
    lines = ["[Experts]", "AllowLiveTrading=0", "AllowDllImport=0", "", "[Tester]", f"Expert={expert}.ex5",
             "Symbol=XAUUSD", f"Period={period}", "Optimization=0", f"Model={model}", f"FromDate={from_date}",
             f"ToDate={to_date}", "ForwardMode=0", f"Deposit={deposit}", "Currency=USD", "ProfitInPips=0",
             f"Leverage={leverage}", "ExecutionMode=0", "UseLocal=1", "UseRemote=0", "UseCloud=0", "Visual=0",
             f"Report=ATO\\{name}", "ReplaceReport=1", "ShutdownTerminal=1"]
    if values:
        lines.append(f"ExpertParameters={set_name}")
    ini_dir = PREFIX / "drive_c/users/user/Documents/ATO"
    ini_dir.mkdir(parents=True, exist_ok=True)
    (ini_dir / f"{name}.ini").write_text("\r\n".join(lines) + "\r\n", encoding="utf-16")
    t0 = time.time()
    print(f"Testeur : {expert} {period} modèle {model}, {from_date} → {to_date} ({name})…", flush=True)
    subprocess.Popen([str(WINE), f"{WIN_MT5}\\terminal64.exe", f"/config:C:\\users\\user\\Documents\\ATO\\{name}.ini"],
                     env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(10)
    while terminal_running():
        if time.time() - t0 > timeout:
            sys.exit(f"Délai dépassé ({timeout} s) : le terminal est toujours ouvert, à inspecter.")
        time.sleep(5)
    OUT.mkdir(parents=True, exist_ok=True)
    src = MT5 / "ATO" / f"{name}.htm"
    if not src.exists():
        sys.exit("Rapport absent : voir Tester/logs (licence du robot ? données ?).")
    shutil.copy2(src, OUT / src.name)
    print(f"Terminé en {time.time() - t0:.0f} s : {OUT / src.name}", flush=True)
    return OUT / src.name


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("robot", choices=sorted(ROBOTS))
    ap.add_argument("--from", dest="from_date", required=True)
    ap.add_argument("--to", dest="to_date", required=True)
    ap.add_argument("--model", type=int, default=0)
    ap.add_argument("--period", default="M15")
    ap.add_argument("--name", required=True)
    ap.add_argument("--set", dest="overrides", action="append", default=[])
    ap.add_argument("--deposit", type=int, default=10000)
    ap.add_argument("--leverage", type=int, default=100)
    ap.add_argument("--timeout", type=int, default=5400)
    a = ap.parse_args()
    run(a.robot, a.from_date, a.to_date, a.model, a.period, a.name, a.overrides, a.deposit, a.leverage, a.timeout)


if __name__ == "__main__":
    main()
