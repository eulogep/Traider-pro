#!/usr/bin/env python3
"""Strategy Tester of the ISOLATED Frontier environment, with no account and no network.

    quant/.venv/bin/python mt5/frontier_tester.py prepare --start 2023-01-02 --end 2024-12-30
    quant/.venv/bin/python mt5/frontier_tester.py compile
    quant/.venv/bin/python mt5/frontier_tester.py import
    quant/.venv/bin/python mt5/frontier_tester.py run <scenario>      # see SCENARIOS
    quant/.venv/bin/python mt5/frontier_tester.py status

Why it can run without an account: the tester runs on a CUSTOM symbol (`XAUUSD.F`) whose quotes are written by this
script from the lab's XAUUSD M1 data (DEV period only, never a sealed period). There is no broker behind it, the
terminal is never logged in, and every MetaTrader process is started inside `sandbox-exec` with all outbound IP
traffic denied: no server can be reached, so no order can reach any account, real or demo.

The quotes are synthetic but deterministic: each M1 bar becomes 4 quotes (open, then low/high in the order of the bar,
then close), with ask = bid + the recorded spread of that minute. The Python comparison
(quant/.../frontier/mt5_compare.py) replays exactly the same quotes, so every difference is an implementation difference.

Isolation rules, checked before every launch (`frontier_env.checks`): the environment is outside the demo prefix, has
no account, holds no Pilot file, and no MetaTrader terminal is running. Afterwards the script verifies that nothing was
written in the demo prefix. Only processes of the isolated prefix are ever stopped (`wineserver -k` with its prefix).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import frontier_env as env

QUANT = HERE.parent / "quant"
COMMON = env.PREFIX / "drive_c/users" / os.environ.get("USER", "user") / "AppData/Roaming/MetaQuotes/Terminal/Common/Files"
ATO = COMMON / "ATO"
SYMBOL = "XAUUSD.F"
WINESERVER = env.WINE.parent / "wineserver"
# outbound and inbound IP denied, except the loopback the terminal needs to talk to its own local tester agent
SANDBOX = ('(version 1)(allow default)(deny network-outbound (remote ip))(allow network-outbound (remote ip "localhost:*"))'
           '(deny network-inbound (local ip))(allow network-inbound (local ip "localhost:*"))')
RESULTS = HERE / "results" / "frontier"
SPEC = {"symbol": SYMBOL, "digits": 2, "point": 0.01, "contract_size": 100.0, "volume_min": 0.01, "volume_step": 0.01,
        "volume_max": 100.0, "stops_level": 0}

# Inputs of each scenario. Every scenario runs the SAME reference strategy (technical check only, no edge).
BASE = {"InpSymbols": SYMBOL, "InpTimeframe": 16385, "InpDonchian": 20, "InpAtrPeriod": 14, "InpStopAtr": 2.0,
        "InpRiskPerTrade": 0.005, "InpMaxDailyLoss": 0.02, "InpMaxDrawdown": 0.10, "InpMaxGrossExposure": 6.0,
        "InpMaxMarginUse": 0.5, "InpMaxPositions": 3, "InpMaxQuoteAgeSec": 10, "InpMaxConsecLosses": 4,
        "InpMaxSpreadPoints": 60.0, "InpMaxTotalLots": 1.0, "InpMaxOrdersPerDay": 6, "InpMaxSignalAgeSec": 300, "InpMagic": 26111201, "InpExpectedCurrency": "USD",
        "InpStateFile": "ATO\\frontier_state.txt", "InpJournal": "ATO\\frontier_journal.csv", "InpHaltFile": "ATO\\FRONTIER_HALT"}
SCENARIOS = {
    # reference run, compared trade by trade with the Python specification
    "reference": {"from": "2023.01.02", "to": "2024.12.30", "inputs": {}},
    # one month, to check the set-up before a long run
    "smoke": {"from": "2023.01.02", "to": "2023.01.31", "inputs": {}},
    # protections: a tight drawdown limit must halt the robot for good, positions closed
    "drawdown": {"from": "2023.01.02", "to": "2023.07.01", "inputs": {"InpMaxDrawdown": 0.03}},
    # protections: a tight daily limit must flatten and pause until the next day, never halt for good
    "daily": {"from": "2023.01.02", "to": "2023.07.01", "inputs": {"InpMaxDailyLoss": 0.006}},
    # limits added in 0.2.0: lot cap, orders per day
    "lots_cap": {"from": "2023.01.02", "to": "2023.04.01", "inputs": {"InpMaxTotalLots": 0.03}},
    "orders_day": {"from": "2023.01.02", "to": "2023.04.01", "inputs": {"InpMaxOrdersPerDay": 1}},
    # refusal: risk above the technical ceiling must refuse to start
    "bad_limits": {"from": "2023.01.02", "to": "2023.01.31", "inputs": {"InpRiskPerTrade": 0.05}},
    # refusal: unexpected account currency must refuse to start
    "bad_currency": {"from": "2023.01.02", "to": "2023.01.31", "inputs": {"InpExpectedCurrency": "EUR"}},
    # restart: one continuous run, then the same period in two runs, the second resuming from the saved state
    "continuous": {"from": "2023.01.02", "to": "2023.07.01", "inputs": {}},
    "restart_a": {"from": "2023.01.02", "to": "2023.04.01", "inputs": {}, "keep_state": False},
    "restart_b": {"from": "2023.04.01", "to": "2023.07.01", "inputs": {}, "keep_state": True},
    # emergency stop: the halt file exists before the start, the robot must never open a position
    "halt_file": {"from": "2023.01.02", "to": "2023.03.01", "inputs": {}, "halt_file": True},
    # corrupted state file: the robot must refuse to start and keep the file
    "bad_state": {"from": "2023.01.02", "to": "2023.01.31", "inputs": {}, "bad_state": True},
}


def wine_env() -> dict:
    return {**os.environ, "WINEPREFIX": str(env.PREFIX), "WINEDEBUG": "-all"}


ONLINE = os.environ.get("ATO_FRONTIER_ONLINE") == "1"   # read-only (investor) login, set by the owner's decision of 2026-11-19


def command(args: list[str]) -> list[str]:
    return [str(env.WINE), *args] if ONLINE else ["sandbox-exec", "-p", SANDBOX, str(env.WINE), *args]


def sandboxed(args: list[str], timeout: int) -> int:
    cmd = command(args)
    try:
        return subprocess.run(cmd, env=wine_env(), cwd=env.MT5, timeout=timeout, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False).returncode
    except subprocess.TimeoutExpired:
        stop_isolated()
        return -1


def stop_isolated() -> None:
    """Stops the Wine processes of the ISOLATED prefix only (wineserver is per prefix)."""
    subprocess.run([str(WINESERVER), "-k"], env=wine_env(), check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(60):                                   # never "wineserver -w": it would start a new server
        ps = subprocess.run(["ps", "ax", "-o", "command"], capture_output=True, text=True, check=True).stdout
        if not any(("terminal" + "64.exe") in ln or "metatester64" in ln for ln in ps.splitlines()):
            break
        time.sleep(1)


def guard() -> Path:
    failed = [f"{name} ({info})" for name, ok, info in env.checks() if not ok]
    if failed:
        raise SystemExit("refusé : " + " ; ".join(failed))
    marker = env.ROOT / "TEMOIN_TESTEUR"
    marker.write_text(str(time.time()), encoding="utf-8")
    return marker


def demo_untouched(marker: Path) -> list[str]:
    if not env.DEMO_PREFIX.is_dir():
        return []
    t = marker.stat().st_mtime
    return [str(p) for p in env.DEMO_PREFIX.rglob("*") if p.is_file() and p.stat().st_mtime > t]


# ---------------------------------------------------------------- data
def quotes(start: str, end: str):
    """The deterministic quote stream: 4 quotes per M1 bar. Shared with the Python comparison."""
    sys.path.insert(0, str(QUANT / "src"))
    import numpy as np
    from ai_trader_optimizer.frontier import data
    frame = data.load("XAUUSD_M1_mqdemo", "dev").frame.loc[start:end]
    o, h, lo, c = (np.round(frame[k].to_numpy(), 2) for k in ("open", "high", "low", "close"))
    spread = np.round(np.maximum(frame["spread"].to_numpy(), 0.01), 2)
    up = c >= o
    second, third = np.where(up, lo, h), np.where(up, h, lo)
    t0 = frame.index.asi8 // 1_000_000                                   # ms since epoch, naive = server time
    t = np.stack([t0, t0 + 15_000, t0 + 30_000, t0 + 45_000], axis=1).ravel()
    bid = np.stack([o, second, third, c], axis=1).ravel()
    ask = np.round(bid + np.repeat(spread, 4), 2)
    return frame, t, bid, ask


def prepare(start: str, end: str) -> None:
    import numpy as np
    frame, t, bid, ask = quotes(start, end)
    ATO.mkdir(parents=True, exist_ok=True)
    rec = np.zeros(len(t), dtype=[("t", "<i8"), ("bid", "<f8"), ("ask", "<f8")])
    rec["t"], rec["bid"], rec["ask"] = t, bid, ask
    rec.tofile(ATO / "import_ticks.bin")
    bars = np.zeros(len(frame), dtype=[("t", "<i8"), ("o", "<f8"), ("h", "<f8"), ("l", "<f8"), ("c", "<f8"), ("v", "<i8"), ("s", "<i8")])
    bars["t"] = frame.index.asi8 // 1_000_000_000
    for k, col in (("o", "open"), ("h", "high"), ("l", "low"), ("c", "close")):
        bars[k] = np.round(frame[col].to_numpy(), 2)
    bars["v"], bars["s"] = 4, np.round(np.maximum(frame["spread"].to_numpy(), 0.01) / 0.01).astype("int64")
    bars.tofile(ATO / "import_bars.bin")
    (ATO / "import_spec.txt").write_text("\n".join(f"{k}={v}" for k, v in SPEC.items()) + "\n", encoding="ascii")
    (ATO / "import_result.txt").unlink(missing_ok=True)
    meta = {"start": start, "end": end, "bars": len(frame), "quotes": len(t), "first": str(frame.index[0]), "last": str(frame.index[-1])}
    (ATO / "import_meta.json").write_text(json.dumps(meta), encoding="utf-8")
    print(json.dumps(meta))


# ---------------------------------------------------------------- MetaTrader
def compile_all() -> int:
    marker = guard()
    targets = {"MQL5/Experts/Frontier": ("ATO_Frontier_EA.mq5", "AtoFrontierRisk.mqh"), "MQL5/Scripts/Frontier": ("ATO_Frontier_ImportTicks.mq5",)}
    bad = 0
    for folder, names in targets.items():
        (env.MT5 / folder).mkdir(parents=True, exist_ok=True)
        for name in names:
            src = env.REPO_EXPERTS.parent / ("scripts" if "Scripts" in folder else "experts") / name
            shutil.copyfile(src, env.MT5 / folder / name)
        main = names[0]
        log, binary = env.MT5 / folder / main.replace(".mq5", ".log"), env.MT5 / folder / main.replace(".mq5", ".ex5")
        for old in (log, binary):
            old.unlink(missing_ok=True)
        sandboxed(["metaeditor64.exe", "/portable", f"/compile:{folder.replace('/', chr(92))}\\{main}", "/log"], timeout=300)
        text = log.read_text(encoding="utf-16", errors="replace") if log.exists() else ""
        result = next((ln.strip() for ln in reversed(text.splitlines()) if "Result:" in ln), "aucun résultat")
        print(f"{main}: {result}")
        bad += 0 if ("0 errors" in result and binary.exists()) else 1
    touched = demo_untouched(marker)
    print(f"fichiers écrits dans l'environnement de la session démo : {len(touched)}")
    return 1 if bad or touched else 0


LOGIN_FILE = os.environ.get("ATO_FRONTIER_LOGIN_FILE")   # [Common] section kept OUTSIDE the repository by the owner


def write_ini(name: str, body: str) -> str:
    """Start configuration. With a login file, its [Common] section (read-only investor login) is prepended; the
    configuration is then removed as soon as the terminal has read it (see `launch`)."""
    if LOGIN_FILE:
        body = Path(LOGIN_FILE).read_text(encoding="ascii").strip() + "\n" + body.replace("[Common]\nProxyEnable=0\nNewsEnable=0\n", "")
    path = env.MT5 / f"{name}.ini"
    path.write_text(body.replace("\n", "\r\n"), encoding="utf-16")
    return f"C:\\Frontier_MT5\\{name}.ini"


def launch(args: list[str], ini: str, timeout: int) -> int:
    """Starts the terminal, removes a configuration that holds a login once it has been read, waits for the end."""
    proc = subprocess.Popen(command(args), env=wine_env(), cwd=env.MT5, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    local = env.MT5 / ini.split("\\")[-1]
    if LOGIN_FILE:
        time.sleep(12)
        local.unlink(missing_ok=True)
    try:
        return proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        stop_isolated()
        return -1
    finally:
        if LOGIN_FILE:
            local.unlink(missing_ok=True)


def ui(online: bool) -> int:
    """Opens the isolated terminal for the OWNER. Offline by default (same sandbox). With --online the network is open
    so that the owner can log in HIMSELF to a separate demo account: the agent never sees, types or stores a credential."""
    guard()
    cmd = [str(env.WINE), "terminal64.exe", "/portable"]
    subprocess.Popen(cmd if online else ["sandbox-exec", "-p", SANDBOX, *cmd], env=wine_env(), cwd=env.MT5,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    print("terminal isolé ouvert, " + ("AVEC réseau : connexion par le propriétaire seulement." if online else "hors réseau.")
          + " Le fermer normalement (Fichier > Quitter).")
    return 0


def do_import(timeout: int = 1800) -> int:
    marker = guard()
    if not (ATO / "import_ticks.bin").exists():
        raise SystemExit("lancer d'abord : prepare")
    result = ATO / "import_result.txt"
    result.unlink(missing_ok=True)
    # the terminal with no account opens a modal "Login" window at start; a math-mode tester run closes it (WM_CLOSE)
    ini = write_ini("frontier_import", "[Common]\nProxyEnable=0\nNewsEnable=0\n[StartUp]\nScript=Frontier\\ATO_Frontier_ImportTicks\nSymbol=XAUUSD\nPeriod=H1\n")
    proc = subprocess.Popen(command(["terminal64.exe", "/portable", f"/config:{ini}"]),
                            env=wine_env(), cwd=env.MT5, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if LOGIN_FILE:
        time.sleep(12)
        (env.MT5 / "frontier_import.ini").unlink(missing_ok=True)
    t0 = time.time()
    while time.time() - t0 < timeout and not result.exists():
        time.sleep(5)
    time.sleep(3)
    stop_isolated()
    proc.wait(timeout=60)
    text = result.read_text(encoding="ascii", errors="replace").strip() if result.exists() else "aucun résultat (délai dépassé)"
    print(text)
    touched = demo_untouched(marker)
    print(f"fichiers écrits dans l'environnement de la session démo : {len(touched)}")
    return 0 if text.startswith("OK") and not touched else 1


def run(name: str, timeout: int = 3600) -> int:
    sc = SCENARIOS[name]
    marker = guard()
    for f in ("frontier_journal.csv", "FRONTIER_HALT"):
        (ATO / f).unlink(missing_ok=True)
    state = ATO / "frontier_state.txt"
    if not sc.get("keep_state"):
        state.unlink(missing_ok=True)
    if sc.get("halt_file"):
        (ATO / "FRONTIER_HALT").write_text("arret demande par le scenario de test\n", encoding="ascii")
    if sc.get("bad_state"):
        state.write_text("ceci n'est pas un etat valide\n", encoding="ascii")
    inputs = {**BASE, **sc["inputs"]}
    report = f"frontier_{name}"
    for old in env.MT5.glob(f"{report}.*"):
        old.unlink()
    set_file = env.MT5 / "MQL5/Profiles/Tester" / f"frontier_{name}.set"
    set_file.parent.mkdir(parents=True, exist_ok=True)
    set_file.write_text("".join(f"{k}={v}\n" for k, v in inputs.items()), encoding="utf-16")
    body = (f"[Experts]\nAllowLiveTrading=0\nAllowDllImport=0\n[Tester]\nExpert=Frontier\\ATO_Frontier_EA.ex5\nSymbol={SYMBOL}\nPeriod=H1\n"
            f"Model=4\nExecutionMode=0\nOptimization=0\nFromDate={sc['from']}\nToDate={sc['to']}\nForwardMode=0\nDeposit=10000\n"
            f"Currency=USD\nLeverage=100\nProfitInPips=0\nUseLocal=1\nUseRemote=0\nUseCloud=0\nVisual=0\nReport={report}\n"
            f"ReplaceReport=1\nShutdownTerminal=1\nExpertParameters=frontier_{name}.set\n")
    ini = write_ini(f"frontier_{name}", body)
    t0 = time.time()
    code = launch(["terminal64.exe", "/portable", f"/config:{ini}"], ini, timeout=timeout)
    stop_isolated()
    out = RESULTS / name
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    copied = []
    for src in [*env.MT5.glob(f"{report}.*"), ATO / "frontier_journal.csv", state]:
        if src.exists() and src.suffix != ".ini":
            shutil.copyfile(src, out / src.name)
            copied.append(src.name)
    if sc.get("bad_state"):
        copied.append("etat conservé" if state.read_text(encoding="ascii", errors="replace").startswith("ceci") else "ÉTAT ÉCRASÉ")
    logs = sorted((env.MT5 / "Tester" / "logs").glob("*.log")) if (env.MT5 / "Tester" / "logs").is_dir() else []
    agent_logs = sorted((env.MT5 / "Tester").glob("Agent-*/logs/*.log"))
    for lg in [*logs[-1:], *agent_logs[-1:]]:
        shutil.copyfile(lg, out / f"{lg.parent.parent.name}_{lg.name}")
    touched = demo_untouched(marker)
    meta = {"scenario": name, "inputs": inputs, "from": sc["from"], "to": sc["to"], "exit": code, "seconds": round(time.time() - t0, 1),
            "files": copied, "demo_prefix_files_written": len(touched), "import": json.loads((ATO / "import_meta.json").read_text(encoding="utf-8"))}
    (out / "run.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: meta[k] for k in ("scenario", "exit", "seconds", "files", "demo_prefix_files_written")}, ensure_ascii=False))
    return 0 if not touched else 1


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--start", default="2023-01-02")
    p.add_argument("--end", default="2024-12-30")
    sub.add_parser("compile")
    sub.add_parser("import")
    r = sub.add_parser("run")
    r.add_argument("scenario", choices=sorted(SCENARIOS))
    sub.add_parser("status")
    u = sub.add_parser("ui")
    u.add_argument("--online", action="store_true")
    a = ap.parse_args(argv[1:])
    if a.cmd == "prepare":
        prepare(a.start, a.end)
        return 0
    if a.cmd == "compile":
        return compile_all()
    if a.cmd == "import":
        return do_import()
    if a.cmd == "ui":
        return ui(a.online)
    if a.cmd == "run":
        return run(a.scenario)
    for name, ok, info in env.checks():
        print(f"{'PASS' if ok else 'FAIL'}  {name} — {info}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
