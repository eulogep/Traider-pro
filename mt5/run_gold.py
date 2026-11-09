#!/usr/bin/env python3
"""ATO Gold EA in the STRATEGY TESTER: compile, unit tests, protection scenarios, checks of every run. Simulation only.

    python3 mt5/run_gold.py compile                 # MetaEditor only: no terminal, safe while another test runs
    python3 mt5/run_gold.py core                    # unit tests of AtoGoldCore.mqh, inside the tester
    python3 mt5/run_gold.py run base --year 2024    # one scenario on one development year
    python3 mt5/run_gold.py protections             # every protection scenario: each one must be SEEN firing
    python3 mt5/run_gold.py check gold_base_2024    # re-checks a finished run from its files
    python3 mt5/run_gold.py compare --year 2024     # ATO Gold EA against the three commercial robots (from trial files)

Refuses to start a tester while MetaTrader 5 or the selection grid is running (safe pause: mt5/grid_pause.py). 2025 and 2026 are not
offered: they stay untouched until a version is frozen (mt5/ATO_GOLD_EA.md, section 6).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

from grid_pause import CHECKPOINT, grid_state
from run_tester import COMMON, HERE, MT5, compile_experts, run_test

EXPERT = "ATO_Gold_EA"
CORE_TESTS = "ATO_GoldCore_Tests"
OUT = HERE / "results" / "gold"
EXTERNAL = HERE / "results" / "external" / "grid_selection.jsonl"
PY = HERE.parent / "quant" / ".venv" / "bin" / "python"
EMERGENCY_FILE = COMMON / "EMERGENCY_STOP"
DEV_YEARS = ("2023", "2024")
COLUMNS = ["time_server", "event", "direction", "reason", "lots", "price", "sl", "tp", "spread_pts", "risk_usd", "equity",
           "balance", "atr", "trend", "detail"]
VERDICTS = {
    "AUCUN_TRADE": "aucun trade : le robot n'a rien fait sur cette période, ce n'est pas un succès",
    "AUCUN_TRADE_ATTENDU": "aucun trade, comme l'exige ce scénario de protection",
    "RAPPORT_ILLISIBLE": "des positions dans le journal, mais un rapport MT5 illisible : résultat non établi",
    "FONCTIONNEL_NON_RENTABLE": "techniquement fonctionnel, non rentable sur la période évaluée",
    "FONCTIONNEL_RESULTAT_POSITIF": "techniquement fonctionnel, résultat simulé positif sur cette période (ni validation, ni promesse)",
}


@dataclass(frozen=True)
class Scenario:
    purpose: str
    sets: dict = field(default_factory=dict)
    must: tuple = ()             # (event, text in reason): a protection that never fires proves nothing
    zero_trades: bool = False    # this scenario must end without any position
    no_stop_fault: bool = False  # this scenario opens a position without stop on purpose
    deposit: int = 10000


SCENARIOS = {
    "base": Scenario("réglages par défaut"),
    "emergency_time": Scenario("arrêt d'urgence programmé pendant une position ouverte", must=(("HALT", "EMERGENCY_STOP"), ("EXIT_REQUEST", "EMERGENCY_STOP"))),
    "emergency_file": Scenario("arrêt d'urgence par fichier présent dès le départ", must=(("HALT", "EMERGENCY_STOP"),), zero_trades=True),
    "daily_loss": Scenario("limite journalière atteinte par la perte latente (budget neutralisé)", {"InpDiagFault": 1, "InpMaxDailyLossPct": 0.10},
                           must=(("PROTECTION", "DAILY_LOSS_LIMIT"), ("EXIT_REQUEST", "DAILY_LOSS_LIMIT"))),
    "daily_budget": Scenario("risque prévu supérieur à la limite journalière : aucune entrée", {"InpMaxDailyLossPct": 0.20},
                             must=(("REJECTED", "DAILY_LOSS_BUDGET"),), zero_trades=True),
    "drawdown": Scenario("drawdown maximal atteint (budget neutralisé) : arrêt définitif", {"InpDiagFault": 1, "InpMaxDrawdownPct": 0.30},
                         must=(("HALT", "MAX_DRAWDOWN"), ("EXIT_REQUEST", "MAX_DRAWDOWN"))),
    "loss_streak": Scenario("pause après une perte", {"InpMaxConsecLosses": 1, "InpLossPauseHours": 48}, must=(("PROTECTION", "LOSS_STREAK_PAUSE"),)),
    "time_exit": Scenario("sortie sur durée après 2 heures, y compris pendant l'heure sans exécution", {"InpMaxHoldHours": 2},
                          must=(("EXIT_REQUEST", "TIME_EXIT"), ("EXEC_ERROR", "CLOSE_FAILED"))),
    # far stops keep a position open until Friday; the higher risk keeps the size above the minimum lot despite them
    "weekend_exit": Scenario("stops lointains : clôture du vendredi et limite de positions",
                             {"InpMaxHoldHours": 100000, "InpSlAtr": 10.0, "InpTpAtr": 20.0, "InpRiskPct": 2.0, "InpMaxDailyLossPct": 5.0},
                             must=(("EXIT_REQUEST", "WEEKEND_EXIT"), ("REJECTED", "MAX_POSITIONS"))),
    "max_trades_day": Scenario("une seule entrée par jour", {"InpMaxTradesPerDay": 1, "InpMaxHoldHours": 1}, must=(("REJECTED", "MAX_TRADES_PER_DAY"),)),
    "spread": Scenario("spread maximal à zéro : aucune entrée", {"InpMaxSpreadPoints": 0}, must=(("REJECTED", "SPREAD_TOO_WIDE"),), zero_trades=True),
    "min_lot": Scenario("dépôt de 100 USD : taille sous le lot minimal, refusée et non arrondie", must=(("REJECTED", "SIZE_BELOW_MIN_LOT"),), zero_trades=True, deposit=100),
    "exec_error": Scenario("panne injectée : stops invalides, refus puis arrêt", {"InpDiagFault": 2}, must=(("EXEC_ERROR", "10016"), ("HALT", "EXEC_ERRORS")), zero_trades=True),
    "missing_stop": Scenario("panne injectée : position sans stop, clôturée aussitôt", {"InpDiagFault": 3}, must=(("EXIT_REQUEST", "SL_MISSING"),), no_stop_fault=True),
}


def read_journal(path: Path) -> list[dict]:
    with path.open(encoding="latin-1", newline="") as f:
        return list(csv.DictReader(f))


def _when(text: str) -> datetime:
    return datetime.strptime(text, "%Y.%m.%d %H:%M:%S")


def check_journal(rows: list[dict], sc: Scenario) -> list[tuple[str, bool, str]]:
    """Rules every run must respect, whatever its settings, plus what this scenario must have triggered."""
    out: list[tuple[str, bool, str]] = []

    def add(name: str, ok: object, info: str = "") -> None:
        out.append((name, bool(ok), info))

    complete = bool(rows) and rows[0]["event"] == "START" and rows[-1]["event"] == "END"
    add("journal complet (START puis END)", complete)
    if not complete:
        return out
    params = dict(kv.split("=", 1) for kv in rows[0]["detail"].split(";"))
    entered = [r for r in rows if r["event"] == "ENTERED"]
    closed = [r for r in rows if r["event"] == "CLOSED"]
    if sc.zero_trades:
        add("aucune position ouverte (exigé par ce scénario)", not entered, f"{len(entered)} entrées")
    else:
        add("des positions ouvertes et clôturées", entered and closed, f"{len(entered)} entrées, {len(closed)} clôtures")
    if not sc.no_stop_fault:
        add("chaque position a un stop et un objectif", all(float(r["sl"]) > 0 and float(r["tp"]) > 0 for r in entered))
    add("taille sous le plafond de lots", all(float(r["lots"]) <= float(params["max_total_lots"]) + 1e-9 for r in entered))
    pct = float(params["risk_pct"]) / 100.0
    add("risque prévu dans la limite du pourcentage d'équité", all(float(r["risk_usd"]) <= float(r["equity"]) * pct * 1.02 for r in entered))

    # A close asked for on the tick of a new entry is written after that entry (OnTradeTransaction runs once OnTick returns):
    # such a position is not counted as open. The deals of the MT5 report settle the real order, in check_report.
    open_now = peak = 0
    leaving: dict[str, int] = {}
    per_day: dict[str, int] = {}
    for r in rows:
        at = r["time_server"]
        if r["event"] == "EXIT_REQUEST":
            leaving[at] = leaving.get(at, 0) + 1
        elif r["event"] == "EXEC_ERROR" and r["reason"] == "CLOSE_FAILED" and leaving.get(at):
            leaving[at] -= 1
        elif r["event"] == "ENTERED":
            peak = max(peak, open_now - leaving.get(at, 0) + 1)
            open_now += 1
            day = at[:10]
            per_day[day] = per_day.get(day, 0) + 1
        elif r["event"] == "CLOSED":
            open_now -= 1
            if leaving.get(at):
                leaving[at] -= 1
    add("positions simultanées dans la limite", peak <= int(params["max_positions"]), f"maximum {peak}")
    add("entrées par jour dans la limite", max(per_day.values(), default=0) <= int(params["max_trades_day"]))
    per_minute: dict[str, int] = {}
    for r in rows:
        if r["event"] == "EXEC_ERROR" and r["reason"] == "CLOSE_FAILED" and r["detail"] == "retcode=10018":
            per_minute[r["time_server"][:16]] = per_minute.get(r["time_server"][:16], 0) + 1
    add("marché fermé : au plus une tentative de clôture par minute", max(per_minute.values(), default=0) <= 1, f"maximum {max(per_minute.values(), default=0)}")

    halts = [i for i, r in enumerate(rows) if r["event"] == "HALT"]
    if halts:
        add("aucune entrée après un arrêt", not any(r["event"] == "ENTERED" for r in rows[halts[0]:]), rows[halts[0]]["reason"])
        add("aucune position ouverte à la fin après un arrêt", open_now == 0, f"{open_now} ouverte(s)")
    for i, r in enumerate(rows):
        if r["event"] != "PROTECTION":
            continue
        if r["reason"] == "DAILY_LOSS_LIMIT":
            later = [x for x in rows[i + 1:] if x["event"] == "ENTERED" and x["time_server"][:10] == r["time_server"][:10]]
            add(f"pas d'entrée après la limite journalière du {r['time_server'][:10]}", not later)
        if r["reason"] == "LOSS_STREAK_PAUSE":
            until = datetime.strptime(r["detail"].split("=", 1)[1], "%Y.%m.%d %H:%M")
            later = [x for x in rows[i + 1:] if x["event"] == "ENTERED" and _when(x["time_server"]) < until]
            add(f"pas d'entrée pendant la pause du {r['time_server'][:16]}", not later)
    for event, text in sc.must:
        hits = sum(r["event"] == event and text in r["reason"] for r in rows)
        add(f"protection observée : {event} {text}", hits > 0, f"{hits} fois")
    return out


def verdict(entered: int, trades: int | None, net: float | None, zero_expected: bool) -> str:
    if entered == 0 and not trades:
        return "AUCUN_TRADE_ATTENDU" if zero_expected else "AUCUN_TRADE"
    if net is None:
        return "RAPPORT_ILLISIBLE"
    return "FONCTIONNEL_RESULTAT_POSITIF" if net > 0 else "FONCTIONNEL_NON_RENTABLE"


def emergency_time(rows: list[dict]) -> str:
    """One hour into the first position of the base run that lasted at least two hours: a position is open at that time."""
    for i, r in enumerate(rows):
        if r["event"] != "ENTERED":
            continue
        close = next((x for x in rows[i + 1:] if x["event"] == "CLOSED"), None)
        if close and _when(close["time_server"]) - _when(r["time_server"]) >= timedelta(hours=2):
            return (_when(r["time_server"]) + timedelta(hours=1)).strftime("%Y.%m.%d %H:%M")
    sys.exit("Aucune position d'au moins deux heures dans le run de base : scénario impossible.")


def require_free_tester() -> None:
    """The grid leaves the tester free for a few seconds between two trials: checking the terminal alone is not enough."""
    state = grid_state()
    if state == "running":
        sys.exit("La grille de sélection tourne : aucun second testeur. Pause sûre : python3 mt5/grid_pause.py pause.")
    if state == "paused" and not CHECKPOINT.exists():
        sys.exit("Grille gelée sans point de reprise : situation à inspecter, aucun testeur lancé.")


def check_report(rows: list[dict], proof: dict, sc: Scenario) -> list[tuple[str, bool, str]]:
    """What the MT5 report proves by itself, and whether the robot's journal says the same thing."""
    out: list[tuple[str, bool, str]] = []
    trades = proof["trades"]
    entered = [r for r in rows if r["event"] == "ENTERED"]
    if sc.zero_trades:
        return out
    out.append(("rapport MT5 : au moins une transaction complète, ouverte puis clôturée", bool(trades), f"{len(trades)} transactions"))
    out.append(("rapport MT5 : chaque entrée porte le commentaire du robot", all(t["open_comment"].startswith("ATO-GOLD") for t in trades), ""))
    if not sc.no_stop_fault:
        placed = [t for t in trades if t["sl"] and t["tp"]]
        out.append(("rapport MT5 : stop et objectif posés sur chaque ordre d'entrée", len(placed) == len(trades), f"{len(placed)}/{len(trades)}"))
        wrong = [t for t in placed if (t["sl"] >= t["open_price"] or t["tp"] <= t["open_price"]) if t["side"] == "buy"]
        wrong += [t for t in placed if (t["sl"] <= t["open_price"] or t["tp"] >= t["open_price"]) if t["side"] == "sell"]
        out.append(("rapport MT5 : stop et objectif du bon côté du prix", not wrong, f"{len(wrong)} erreurs"))
    out.append(("rapport MT5 : les profits suivent la taille du contrat", proof["profit_matches_contract"], ""))
    same = len(entered) == len(trades) and all(r["time_server"].replace(".", "-").replace(" ", "T") == t["open"] and abs(float(r["lots"]) - t["lots"]) < 1e-9
                                               and abs(float(r["sl"]) - (t["sl"] or 0.0)) < 0.006 and abs(float(r["tp"]) - (t["tp"] or 0.0)) < 0.006
                                               for r, t in zip(entered, trades, strict=False))
    out.append(("journal et rapport MT5 identiques : heure, lots, stop, objectif de chaque entrée", same, f"{len(entered)} entrées, {len(trades)} transactions"))
    params = dict(kv.split("=", 1) for kv in rows[0]["detail"].split(";"))
    peak = proof.get("max_open_positions")
    out.append(("rapport MT5 : positions simultanées dans la limite, d'après l'ordre des transactions", peak is not None and peak <= int(params["max_positions"]), f"maximum {peak}"))
    if not sc.no_stop_fault and trades:
        pct = float(params["risk_pct"]) / 100.0
        contract, step = 100.0, 0.01
        over = under = 0
        for t in (x for x in trades if x["sl"]):  # a missing stop already fails above
            per_lot = abs(t["open_price"] - t["sl"]) * contract
            budget = t["balance_before"] * pct
            if t["lots"] * per_lot > budget * 1.02:  # the journal's equity moved by the spread, hence the small margin
                over += 1
            if (t["lots"] + step) * per_lot <= budget * 0.98 and t["lots"] + step <= float(params["max_total_lots"]):
                under += 1
        out.append(("lots recalculés depuis le rapport : jamais au-delà du risque prévu", over == 0, f"{over} dépassements sur {len(trades)}"))
        out.append(("lots recalculés depuis le rapport : plus grand lot permis, arrondi vers le bas", under == 0, f"{under} trop petits sur {len(trades)}"))
    return out


def source_hash() -> str:
    h = hashlib.sha256()
    for name in (f"{EXPERT}.mq5", "AtoGoldCore.mqh"):
        h.update((HERE / "experts" / name).read_bytes())
    return h.hexdigest()[:16]


def report_summary(name: str) -> tuple[dict | None, str]:
    out = subprocess.run([str(PY), "-W", "ignore", str(HERE / "summarize_gold.py"), name], capture_output=True, text=True,
                         cwd=HERE.parent / "quant", check=False)
    if out.returncode != 0:
        return None, out.stderr.strip()[-300:]
    return json.loads(out.stdout.strip().splitlines()[-1]), ""


def evaluate(name: str, scenario: str) -> bool:
    sc = SCENARIOS[scenario]
    journal = OUT / f"{name}_journal.csv"
    if not journal.exists():
        sys.exit(f"Journal absent : {journal}. Le robot n'a pas démarré ? Voir Tester/logs.")
    rows = read_journal(journal)
    checks = check_journal(rows, sc)
    entered = sum(r["event"] == "ENTERED" for r in rows)
    summary, error = report_summary(name) if (OUT / f"{name}.htm").exists() else (None, "rapport absent")
    trades = summary["trades"] if summary else None
    if summary:
        checks.append(("le rapport MT5 compte autant de trades que le journal d'entrées", trades == entered, f"rapport {trades}, journal {entered}"))
        checks.append(("aucun stop-out dans le rapport", "STOP_OUT" not in summary["flags"], ",".join(summary["flags"])))
        checks.extend(check_report(rows, summary["proof"], sc))
    elif not sc.zero_trades or entered:
        checks.append(("rapport MT5 lu", False, error))
    code = verdict(entered, trades, summary["net"] if summary else None, sc.zero_trades)
    if code == "AUCUN_TRADE":
        checks.append(("le robot a tradé", False, "aucun trade"))
    errors = sum(r["event"] == "EXEC_ERROR" for r in rows)
    failed = [c for c in checks if not c[1]]
    record = {"name": name, "scenario": scenario, "purpose": sc.purpose, "version": rows[0]["reason"] if rows else None,
              "source_sha256": source_hash(), "settings": rows[0]["detail"] if rows else None, "entered": entered,
              "exec_errors": errors, "rejected": sum(r["event"] == "REJECTED" for r in rows), "summary": summary,
              "verdict": code, "checks": [{"name": n, "ok": ok, "info": i} for n, ok, i in checks], "failed": len(failed)}
    (OUT / f"{name}.json").write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for n, ok, i in checks:
        print(f"  {'PASS' if ok else 'FAIL'}  {n}" + (f" — {i}" if i else ""))
    if summary:
        print(f"  net {summary['net']} | {summary['trades']} trades | {summary['win_pct']} % gagnants | PF {summary['pf']} | "
              f"DD équité {summary['equity_dd_pct']} % | lots max {summary['max_lots']} | concordance MT5 {summary['reconciled']}")
    print(f"  {name} : {VERDICTS[code]} ; {len(checks) - len(failed)}/{len(checks)} contrôles", flush=True)
    return not failed


def launch(expert: str, sets: dict, name: str, a: SimpleNamespace) -> None:
    require_free_tester()
    OUT.mkdir(parents=True, exist_ok=True)
    run_test(expert, sets, name, a)


def tester_args(a: argparse.Namespace, from_date: str, to_date: str, deposit: int = 10000) -> SimpleNamespace:
    # same conditions as the selection grid of the commercial robots (mt5/OPTIMIZATION_PLAN.md)
    return SimpleNamespace(symbol="XAUUSD", period="M15", model=a.model, from_date=from_date, to_date=to_date, deposit=deposit,
                           leverage=100, timeout=a.timeout)


def run_scenario(scenario: str, a: argparse.Namespace) -> bool:
    if a.year not in DEV_YEARS:
        sys.exit(f"Années de développement : {DEV_YEARS}.")
    sc = SCENARIOS[scenario]
    name = f"gold_{scenario}_{a.year}"
    journal_name = f"{name}_journal.csv"
    sets = {"InpJournal": f"ATO\\{journal_name}", **sc.sets}
    if scenario == "emergency_time":
        base = OUT / f"gold_base_{a.year}_journal.csv"
        if not base.exists():
            sys.exit("Lancez d'abord le scénario base : l'heure d'arrêt doit tomber pendant une position ouverte.")
        sets["InpEmergencyAt"] = emergency_time(read_journal(base))
    if EMERGENCY_FILE.exists() and scenario != "emergency_file":
        sys.exit(f"Fichier d'arrêt d'urgence présent : {EMERGENCY_FILE}. Retirez-le d'abord.")
    # stale outputs of an earlier run must not pass for this one
    for old in (COMMON / journal_name, MT5 / "ATO" / f"{name}.htm", OUT / journal_name, OUT / f"{name}.htm", OUT / f"{name}.json"):
        old.unlink(missing_ok=True)
    print(f"\n=== {name} : {sc.purpose}", flush=True)
    try:
        if scenario == "emergency_file":
            EMERGENCY_FILE.parent.mkdir(parents=True, exist_ok=True)
            EMERGENCY_FILE.write_text("arrêt d'urgence de test\n", encoding="utf-8")
        launch(EXPERT, sets, name, tester_args(a, f"{a.year}.01.01", f"{a.year}.12.31", sc.deposit))
    finally:
        if scenario == "emergency_file":
            EMERGENCY_FILE.unlink(missing_ok=True)
    for src in (COMMON / journal_name, MT5 / "ATO" / f"{name}.htm"):
        if src.exists():
            shutil.copy2(src, OUT / src.name)
    return evaluate(name, scenario)


def run_core(a: argparse.Namespace) -> bool:
    result = COMMON / "gold_core_tests.txt"
    result.unlink(missing_ok=True)
    args = tester_args(a, "2024.06.03", "2024.06.04")
    args.model = 2
    launch(CORE_TESTS, {}, "gold_core_tests", args)
    if not result.exists():
        print("Résultat absent : les tests n'ont pas tourné. Voir Tester/logs.")
        return False
    OUT.mkdir(parents=True, exist_ok=True)
    shutil.copy2(result, OUT / result.name)
    text = result.read_text(encoding="latin-1")
    for ln in text.splitlines():
        if ln.startswith("FAIL") or ln.startswith("RESULT"):
            print(ln)
    return re.search(r"RESULT pass=[1-9]\d* fail=0\b", text) is not None


def compare(year: str) -> None:
    """Every figure below is read from a trial file; a trial that does not exist yet is reported as such."""
    trials = {}
    if EXTERNAL.exists():
        for ln in EXTERNAL.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                rec = json.loads(ln)
                trials[rec["key"]] = rec
    # Reference report of V3.70: InpAutoLotsValue=3. Settings saved in the terminal's .set files: 6/6 for V3.70 and X V4.1, 0.1/1.5/30 for Gold EA.
    robots = [("Gold Grid V3.70, réglage du rapport de référence (3/0), modèle 0", f"grid_v370_{year}_InpAutoLotsValue3_InpDDMode0"),
              ("Gold Grid V3.70, réglage enregistré (6/6), modèle 0", f"grid_v370_{year}_InpAutoLotsValue6_InpDDMode6"),
              ("Gold Grid X V4.1, même valeur que la référence V3.70 (3/0), modèle 0", f"grid_x41_{year}_InpAutoLotsValue3_InpDDMode0"),
              ("Gold Grid X V4.1, réglage enregistré (6/6), modèle 0", f"grid_x41_{year}_InpAutoLotsValue6_InpDDMode6")]
    if year == "2024":  # the plan tests Gold EA on 2024 only, with the OHLC M1 model
        robots.append(("Gold EA, réglage enregistré (0,1/1,5/30), modèle 1", "grid_gold_2024_InitialLotSize0p1_SteppedLotMultiplier1p5_MaxFloatingLossPercent30p0"))
    own = OUT / f"gold_base_{year}.json"
    rows = [("ATO Gold EA, modèle 0", json.loads(own.read_text(encoding="utf-8")).get("summary") if own.exists() else None)]
    rows += [(label, (trials.get(key) or {}).get("summary")) for label, key in robots]
    print(f"| {year}, XAUUSD M15, 10 000 USD, 1:100 | Net | Trades | Gagnants | PF | DD équité | Lots max | Dernier trade | Comportements observés |\n|---|---|---|---|---|---|---|---|---|")
    for label, s in rows:
        if s is None:
            print(f"| {label} | essai non disponible | | | | | | | |")
        else:
            print(f"| {label} | {s['net']} | {s['trades']} | {s['win_pct']} % | {s['pf']} | {s['equity_dd_pct']} % | {s['max_lots']} | {s['last_deal']} | {', '.join(s['flags']) or 'aucun'} |")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["compile", "core", "run", "protections", "check", "compare"])
    ap.add_argument("target", nargs="?", help="run : scénario ; check : nom du run")
    ap.add_argument("--year", default="2024")
    ap.add_argument("--model", type=int, default=0)
    ap.add_argument("--timeout", type=int, default=1800)
    a = ap.parse_args()
    if a.command == "compile":
        compile_experts(only=(EXPERT, CORE_TESTS))
    elif a.command == "core":
        sys.exit(0 if run_core(a) else 1)
    elif a.command == "run":
        if a.target not in SCENARIOS:
            sys.exit(f"Scénarios : {', '.join(SCENARIOS)}")
        sys.exit(0 if run_scenario(a.target, a) else 1)
    elif a.command == "protections":
        names = [n for n in SCENARIOS if n != "base"]
        results = {n: run_scenario(n, a) for n in names}
        print("\n" + "\n".join(f"{'PASS' if ok else 'FAIL'}  {n}" for n, ok in results.items()))
        sys.exit(0 if all(results.values()) else 1)
    elif a.command == "check":
        match = re.fullmatch(r"gold_(\w+)_(\d{4})", a.target or "")
        if not match or match.group(1) not in SCENARIOS:
            sys.exit("Nom attendu : gold_<scénario>_<année>")
        sys.exit(0 if evaluate(a.target, match.group(1)) else 1)
    else:
        compare(a.year)


if __name__ == "__main__":
    main()
