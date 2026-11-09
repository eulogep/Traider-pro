#!/usr/bin/env python3
"""ATO Gold Pilot in the STRATEGY TESTER: unit tests, base runs, protections, restart, trade-by-trade comparison with v0.1.1. Simulation only.

    python3 mt5/run_pilot.py compile
    python3 mt5/run_pilot.py core
    python3 mt5/run_pilot.py run base --year 2024
    python3 mt5/run_pilot.py protections
    python3 mt5/run_pilot.py restart
    python3 mt5/run_pilot.py compare --year 2024     # same trades as v0.1.1?
    python3 mt5/run_pilot.py rehearsal 2025          # execution rehearsal on real ticks, once per period
    python3 mt5/run_pilot.py demo-replay --year 2024 # demo patch on a temporary copy, tester only, deleted afterwards
    python3 mt5/run_pilot.py demo-check --year 2024  # the AUTHORISED demo expert, in the tester; records the binary to attach

Results are named pilot_*: they never overwrite the runs of ATO Gold EA.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import run_gold
from run_gold import (
    COMMON,
    EMERGENCY_FILE,
    HERE,
    MT5,
    OUT,
    SCENARIOS,
    Scenario,
    evaluate,
    launch,
    read_journal,
)
from run_tester import compile_experts, wine

EXPERT = "ATO_Gold_Pilot"
CORE_TESTS = "ATO_PilotCore_Tests"
REFERENCE = OUT / "v0.1.1"
FROZEN_030 = OUT / "v0.3.0"
DEMO_PATCH = HERE / "demo" / "ATO_Gold_Pilot_demo.patch"
DEMO_REPLAY = "ATO_Gold_Pilot_DemoReplay"
DEMO_EXPERT = "ATO_Gold_Pilot_Demo"   # authorised by the owner on 2026-11-09 for 2026-11-16 → 2026-11-20 (AGENTS.md); the tag's source plus the patch, nothing else
DEMO_RECORD = HERE / "demo" / "AUTHORISED_BINARY.json"
REHEARSALS = {"2025": ("2025.05.01", "2025.12.31"), "2026": ("2026.01.01", "2026.10.31")}
SCENARIOS["rehearsal"] = Scenario("répétition d'exécution en ticks réels")
SCENARIOS["link_alert"] = Scenario("panne injectée : liaison coupée le 15 du mois, alertes au journal", {"InpDiagFault": 4},
                                   must=(("ALERT", "DISCONNECTED"), ("ALERT", "RECONNECTED")))


def source_hash() -> str:
    h = hashlib.sha256()
    for name in (f"{EXPERT}.mq5", "AtoGoldCore.mqh", "AtoPilotCore.mqh"):
        h.update((HERE / "experts" / name).read_bytes())
    return h.hexdigest()[:16]


run_gold.source_hash = source_hash


def file_sets(name: str, resume: bool = False) -> dict:
    return {"InpJournal": f"ATO\\{name}_journal.csv", "InpStateFile": f"ATO\\{name}_state.txt", "InpStatusFile": f"ATO\\{name}_status.json", "InpEquityFile": f"ATO\\{name}_equity.csv",
            "InpResumeState": "true" if resume else "false", "InpStatusSeconds": 3600, "InpTimerSeconds": 300}


def clean(name: str) -> None:
    for suffix in ("_journal.csv", "_state.txt", "_status.json", "_equity.csv", "_state.txt.tmp"):
        (COMMON / f"{name}{suffix}").unlink(missing_ok=True)
        (OUT / f"{name}{suffix}").unlink(missing_ok=True)
    for old in (MT5 / "ATO" / f"{name}.htm", OUT / f"{name}.htm", OUT / f"{name}.json"):
        old.unlink(missing_ok=True)


def collect(name: str, report: str | None = None) -> None:
    for suffix in ("_journal.csv", "_state.txt", "_status.json", "_equity.csv"):
        if (COMMON / f"{name}{suffix}").exists():
            shutil.copy2(COMMON / f"{name}{suffix}", OUT / f"{name}{suffix}")
    src = MT5 / "ATO" / f"{report or name}.htm"
    if src.exists():
        shutil.copy2(src, OUT / f"{report or name}.htm")


def args(a: argparse.Namespace, start: str, end: str, deposit: int = 10000, model: int = 0) -> SimpleNamespace:
    return SimpleNamespace(symbol="XAUUSD", period="M15", model=model, from_date=start, to_date=end, deposit=deposit, leverage=100, timeout=a.timeout)


def run_scenario(scenario: str, a: argparse.Namespace) -> bool:
    if a.year not in run_gold.DEV_YEARS:
        sys.exit(f"Années de développement : {run_gold.DEV_YEARS}.")
    sc = SCENARIOS[scenario]
    name = f"pilot_{scenario}_{a.year}"
    sets = {**file_sets(name), **sc.sets}
    if scenario == "emergency_time":
        base = OUT / f"pilot_base_{a.year}_journal.csv"
        if not base.exists():
            sys.exit("Lancez d'abord le scénario base.")
        sets["InpEmergencyAt"] = run_gold.emergency_time(read_journal(base))
    if EMERGENCY_FILE.exists() and scenario != "emergency_file":
        sys.exit(f"Fichier d'arrêt d'urgence présent : {EMERGENCY_FILE}.")
    clean(name)
    print(f"\n=== {name} : {sc.purpose}", flush=True)
    try:
        if scenario == "emergency_file":
            EMERGENCY_FILE.parent.mkdir(parents=True, exist_ok=True)
            EMERGENCY_FILE.write_text("arrêt d'urgence de test\n", encoding="utf-8")
        launch(EXPERT, sets, name, args(a, f"{a.year}.01.01", f"{a.year}.12.31", sc.deposit, a.model))
    finally:
        if scenario == "emergency_file":
            EMERGENCY_FILE.unlink(missing_ok=True)
    collect(name)
    ok = evaluate(name, scenario)
    if scenario == "link_alert":  # an alert informs, it must not change a single decision
        gaps = same_trades(trades_of(OUT / f"{name}.json"), trades_of(OUT / f"pilot_base_{a.year}.json"))
        print(f"  {'PASS' if not gaps else 'FAIL'}  mêmes trades que la version sans panne — {len(gaps)} écarts")
        ok = ok and not gaps
    return ok


def demo_replay(a: argparse.Namespace) -> bool:
    """The demo patch applied to a TEMPORARY copy, run in the tester only, then deleted: same trades as the frozen version? No demo binary survives."""
    if a.year not in run_gold.DEV_YEARS:
        sys.exit(f"Années de développement : {run_gold.DEV_YEARS}.")
    target = MT5 / "MQL5/Experts/ATO"
    source, binary, log = target / f"{DEMO_REPLAY}.mq5", target / f"{DEMO_REPLAY}.ex5", target / f"{DEMO_REPLAY}.log"
    name = f"pilot_demo_replay_{a.year}"
    clean(name)
    work = HERE / "results" / "gold" / "_demo_replay"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    try:
        shutil.copy2(HERE / "experts" / f"{EXPERT}.mq5", work / f"{EXPERT}.mq5")
        subprocess.run(["patch", "-s", f"{EXPERT}.mq5", str(DEMO_PATCH)], cwd=work, check=True)
        patched = (work / f"{EXPERT}.mq5").read_text(encoding="utf-8")
        demo_hash = hashlib.sha256(patched.encode()).hexdigest()[:16]
        for header in sorted((HERE / "experts").glob("*.mqh")):
            shutil.copy2(header, target / header.name)
        source.write_text(patched, encoding="utf-8")
        log.unlink(missing_ok=True)
        wine("metaeditor64.exe", f"/compile:MQL5\\Experts\\ATO\\{source.name}", "/log", timeout=300)
        text = log.read_bytes().decode("utf-16", errors="replace") if log.exists() else "journal absent"
        if not binary.exists() or "Result: 0 errors" not in text:
            print(text[-1500:])
            return False
        launch(DEMO_REPLAY, file_sets(name), name, args(a, f"{a.year}.01.01", f"{a.year}.12.31"))
        collect(name)
        run_gold.source_hash = lambda: demo_hash
        ok = evaluate(name, "base")
        run_gold.source_hash = source_hash
        gaps = same_trades(trades_of(OUT / f"{name}.json"), trades_of(OUT / f"pilot_base_{a.year}.json"))
        print(f"  {'PASS' if not gaps else 'FAIL'}  variante démo : mêmes trades que la version testeur — {len(gaps)} écarts ; source {demo_hash}")
        return ok and not gaps
    finally:
        for leftover in (source, binary, log):
            leftover.unlink(missing_ok=True)
        shutil.rmtree(work, ignore_errors=True)
        print(f"  copie temporaire supprimée : binaire présent = {binary.exists()}")


def demo_check(a: argparse.Namespace) -> bool:
    """The authorised demo expert, in the TESTER only: built from the frozen source and the patch, same trades as the tester version. Records the binary to attach."""
    built = demo_source()
    committed = (HERE / "experts" / f"{DEMO_EXPERT}.mq5").read_text(encoding="utf-8")
    if built != committed:
        print("FAIL  le robot démo n'est plus exactement la source figée plus le correctif : rien n'est compilé")
        return False
    target = MT5 / "MQL5/Experts/ATO"
    compile_experts(only=(DEMO_EXPERT,))
    name = f"pilot_demo_{a.year}"
    clean(name)
    launch(DEMO_EXPERT, file_sets(name), name, args(a, f"{a.year}.01.01", f"{a.year}.12.31"))
    collect(name)
    demo_hash = hashlib.sha256(committed.encode()).hexdigest()[:16]
    run_gold.source_hash = lambda: demo_hash
    ok = evaluate(name, "base")
    run_gold.source_hash = source_hash
    ok_trades = True
    for label, ref in (("Pilot 0.3.1, testeur", OUT / f"pilot_base_{a.year}.json"), ("Pilot 0.3.0", FROZEN_030 / f"pilot_base_{a.year}.json")):
        gaps = same_trades(trades_of(OUT / f"{name}.json"), trades_of(ref))
        print(f"  {'PASS' if not gaps else 'FAIL'}  robot démo : mêmes trades que {label} — {len(gaps)} écarts")
        ok_trades = ok_trades and not gaps
    binary = target / f"{DEMO_EXPERT}.ex5"
    record = {"expert": DEMO_EXPERT, "version": "0.3.1", "source_sha256_16": demo_hash, "patch_sha256_16": hashlib.sha256(DEMO_PATCH.read_bytes()).hexdigest()[:16],
              "binary_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(), "replay": name, "replay_ok": ok and ok_trades,
              "authorised_period": "2026-11-16 → 2026-11-20", "account": "nouveau compte MetaQuotes-Demo, vérifié à l'écran par le propriétaire"}
    if ok and ok_trades:
        DEMO_RECORD.write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"  binaire à attacher : {binary.name}, sha256 {record['binary_sha256']}")
    return ok and ok_trades


def demo_source() -> str:
    """The frozen tester source with the authorised patch applied, in a temporary folder."""
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copy2(HERE / "experts" / f"{EXPERT}.mq5", Path(tmp) / f"{EXPERT}.mq5")
        subprocess.run(["patch", "-s", f"{EXPERT}.mq5", str(DEMO_PATCH)], cwd=tmp, check=True)
        return (Path(tmp) / f"{EXPERT}.mq5").read_text(encoding="utf-8")


def run_core(a: argparse.Namespace) -> bool:
    ok = run_gold.run_core(a)
    result = COMMON / "gold_pilot_tests.txt"
    result.unlink(missing_ok=True)
    launch(CORE_TESTS, {}, "gold_pilot_tests", args(a, "2024.06.03", "2024.06.04", model=2))
    if not result.exists():
        print("Résultat absent : les tests n'ont pas tourné.")
        return False
    shutil.copy2(result, OUT / result.name)
    text = result.read_text(encoding="latin-1")
    print("\n".join(ln for ln in text.splitlines() if ln.startswith(("FAIL", "RESULT"))))
    return ok and re.search(r"RESULT pass=[1-9]\d* fail=0\b", text) is not None


def trades_of(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))["summary"]["proof"]["trades"]


def same_trades(a: list[dict], b: list[dict]) -> list[str]:
    """Differences between two trade lists: empty when both robots took exactly the same trades."""
    out = [] if len(a) == len(b) else [f"{len(a)} trades contre {len(b)}"]
    keys = ("open", "side", "lots", "open_price", "close", "close_price", "profit")
    for i, (x, y) in enumerate(zip(a, b, strict=False)):
        # a position still open when the test stops is closed by the tester itself: its time depends on the last simulated event, not on the robot
        forced = (x.get("close_comment") or "").startswith("end of test") and (y.get("close_comment") or "").startswith("end of test")
        out += [f"trade {i + 1} : {k} {x[k]} contre {y[k]}" for k in keys if x[k] != y[k] and not (forced and k == "close")]
    return out


def compare(a: argparse.Namespace) -> bool:
    mine = OUT / f"pilot_base_{a.year}.json"
    ok = True
    for label, ref in (("v0.1.1", REFERENCE / f"gold_base_{a.year}.json"), ("Pilot 0.3.0", FROZEN_030 / f"pilot_base_{a.year}.json")):
        if not ref.exists():
            print(f"{a.year} : référence {label} absente : {ref}")
            ok = False
            continue
        gaps = same_trades(trades_of(mine), trades_of(ref))
        print(f"{a.year} : {len(trades_of(mine))} trades, {len(trades_of(ref))} {label} ; {'IDENTIQUES' if not gaps else 'DIFFÉRENTS'}")
        print("\n".join(gaps[:10]))
        ok = ok and not gaps
    return ok


def journal(name: str) -> list[dict]:
    return read_journal(OUT / f"{name}_journal.csv")


def restart_checks(first: list[dict], second: list[dict], state_before: str) -> list[tuple[str, bool, str]]:
    """Same journal file across both runs: `second` holds everything, `first` the rows before the restart."""
    starts = [i for i, r in enumerate(second) if r["event"] == "START"]
    resume = [r for r in second if r["event"] == "RESUME"]
    out = [("le journal continue : rien d'effacé", second[: len(first)] == first, f"{len(first)} lignes conservées"),
           ("deux démarrages dans le même journal", len(starts) == 2, str(len(starts))),
           ("reprise journalisée", len(resume) == 1, resume[0]["detail"] if resume else "")]
    if resume:
        peak = re.search(r"peak=([\d.]+)", state_before)
        restored = re.search(r"peak=([\d.]+)", resume[0]["detail"])
        out.append(("pic d'équité conservé", bool(peak and restored) and float(restored.group(1)) >= float(peak.group(1)) - 0.01, f"sauvé {peak.group(1) if peak else None}, repris {restored.group(1) if restored else None}"))
    return out


def run_restart(a: argparse.Namespace) -> bool:
    results: list[tuple[str, bool, str]] = []
    # 1. a normal restart: the second run continues the journal and the state of the first
    name = "pilot_restart_normal_2024"
    clean(name)
    launch(EXPERT, file_sets(name), name, args(a, "2024.01.01", "2024.02.29"))
    collect(name)
    first = journal(name)
    state = (OUT / f"{name}_state.txt").read_text(encoding="latin-1")
    launch(EXPERT, file_sets(name, resume=True), f"{name}_b", args(a, "2024.03.01", "2024.04.30"))
    collect(name, f"{name}_b")
    second = journal(name)
    results += [(f"redémarrage normal : {n}", ok, i) for n, ok, i in restart_checks(first, second, state)]
    after = sum(r["event"] == "ENTERED" for r in second[len(first):])
    results.append(("redémarrage normal : le robot reprend ses entrées", after > 0, f"{after} entrées après la reprise"))

    # 2. a halt survives a restart, even without the fault that caused it
    name = "pilot_restart_halt_2024"
    clean(name)
    launch(EXPERT, {**file_sets(name), "InpDiagFault": 1, "InpMaxDrawdownPct": 0.30}, name, args(a, "2024.01.01", "2024.03.31"))
    collect(name)
    first = journal(name)
    halted = any(r["event"] == "HALT" for r in first)
    state = (OUT / f"{name}_state.txt").read_text(encoding="latin-1")
    results.append(("arrêt : déclenché avant le redémarrage et sauvé", halted and "halted=1" in state, state[-60:]))
    # a refused start must leave the saved halt untouched: MT5 runs OnDeinit after it, and a blank state would forget the halt
    launch(EXPERT, {**file_sets(name, resume=True), "InpRiskPct": 5.0}, f"{name}_refused", args(a, "2024.04.01", "2024.04.10"))
    after_refusal = (COMMON / f"{name}_state.txt").read_text(encoding="latin-1")
    results.append(("arrêt : un démarrage refusé ne touche pas à l'état sauvé", after_refusal == state, after_refusal[-60:]))
    launch(EXPERT, file_sets(name, resume=True), f"{name}_b", args(a, "2024.04.01", "2024.06.30"))
    collect(name, f"{name}_b")
    second = journal(name)
    results += [(f"arrêt : {n}", ok, i) for n, ok, i in restart_checks(first, second, state)]
    after = sum(r["event"] == "ENTERED" for r in second[len(first):])
    results.append(("arrêt : aucune entrée après le redémarrage", after == 0, f"{after} entrées"))

    # 3. an unreadable state: the robot refuses to start rather than forgetting what it knew
    name = "pilot_restart_corrupt_2024"
    clean(name)
    (COMMON / f"{name}_state.txt").write_text("illisible\n", encoding="ascii")
    launch(EXPERT, file_sets(name, resume=True), name, args(a, "2024.01.01", "2024.01.31"))
    results.append(("état illisible : démarrage refusé, aucun journal", not (COMMON / f"{name}_journal.csv").exists(), ""))
    kept = (COMMON / f"{name}_state.txt").read_text(encoding="latin-1")
    results.append(("état illisible : fichier conservé pour relecture, jamais remplacé par un état vierge", kept == "illisible\n", kept[:60]))
    (COMMON / f"{name}_state.txt").unlink(missing_ok=True)
    (COMMON / f"{name}_status.json").unlink(missing_ok=True)

    for n, ok, i in results:
        print(f"  {'PASS' if ok else 'FAIL'}  {n}" + (f" — {i}" if i else ""))
    (OUT / "pilot_restart.json").write_text(json.dumps([{"name": n, "ok": ok, "info": i} for n, ok, i in results], ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return all(ok for _, ok, _ in results)


def rehearsal(period: str, a: argparse.Namespace) -> bool:
    if period not in REHEARSALS:
        sys.exit(f"Périodes : {', '.join(REHEARSALS)}")
    name = f"pilot_rehearsal_{period}"
    if (OUT / f"{name}.htm").exists():
        sys.exit(f"{name} déjà exécutée : une seule fois.")
    clean(name)
    start, end = REHEARSALS[period]
    launch(EXPERT, file_sets(name), name, args(a, start, end, model=4))
    collect(name)
    return evaluate(name, "rehearsal")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["compile", "core", "run", "protections", "restart", "compare", "rehearsal", "demo-replay", "demo-check"])
    ap.add_argument("target", nargs="?")
    ap.add_argument("--year", default="2024")
    ap.add_argument("--model", type=int, default=0)
    ap.add_argument("--timeout", type=int, default=1800)
    a = ap.parse_args()
    if a.command == "compile":
        compile_experts(only=(EXPERT, CORE_TESTS))
        ok = True
    elif a.command == "core":
        ok = run_core(a)
    elif a.command == "run":
        if a.target not in SCENARIOS:
            sys.exit(f"Scénarios : {', '.join(SCENARIOS)}")
        ok = run_scenario(a.target, a)
    elif a.command == "protections":
        results = {n: run_scenario(n, a) for n in SCENARIOS if n not in ("base", "rehearsal")}
        print("\n" + "\n".join(f"{'PASS' if v else 'FAIL'}  {n}" for n, v in results.items()))
        ok = all(results.values())
    elif a.command == "restart":
        ok = run_restart(a)
    elif a.command == "compare":
        ok = compare(a)
    elif a.command == "demo-replay":
        ok = demo_replay(a)
    elif a.command == "demo-check":
        ok = demo_check(a)
    else:
        ok = rehearsal(a.target or "", a)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
