#!/usr/bin/env python3
"""Pre-flight control of a demo session of ATO Gold Pilot: what is the exact robot, is the evidence about THIS code, what remains to do.

    python3 mt5/preflight_demo.py            # prints the control and writes results/gold/preflight_<version>.json

It reads files only. It starts no terminal, sends no order, applies nothing, and it can NOT authorise a session: only the owner's
written authorisation does, and it is never deduced from a green result here. It prints no identifier (mt5/secret_scan.py).
Exit code: 0 when no technical check fails, even though the human points stay open.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import run_pilot as p
import secret_scan
from run_tester import COMMON, MT5, terminal_running

ROOT = p.HERE.parent
SOURCES = ("ATO_Gold_Pilot.mq5", "AtoGoldCore.mqh", "AtoPilotCore.mqh")
INSTALLED = MT5 / "MQL5/Experts/ATO"
BALANCES = (10_000, 50_000, 100_000)
CONTRACT_OZ = 100
LOT_STEP = 0.01


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=False).stdout.strip()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def defaults(source: str) -> dict[str, str]:
    """Default value of every input, as written in the source: what a session runs if nobody changes anything."""
    return {m.group(1): m.group(2).strip().strip('"') for m in re.finditer(r"^input\s+\S+\s+(Inp\w+)\s*=\s*([^;]+);", source, re.M)}


def version_of(source: str) -> str:
    return re.search(r'#define ATO_VERSION "([^"]+)"', source).group(1)


def loss_table(balances: tuple[int, ...], stop_per_oz: float, risk_pct: float, max_lots: float, daily_pct: float, dd_pct: float) -> list[dict]:
    """What the limits mean in dollars for one stop distance. Lots are rounded down, as the robot does; below the minimum lot it refuses the trade."""
    rows = []
    for balance in balances:
        risk = balance * risk_pct / 100.0
        lots = min(math.floor(risk / (stop_per_oz * CONTRACT_OZ) / LOT_STEP + 1e-9) * LOT_STEP, max_lots)
        rows.append({"solde": balance, "risque_max_par_trade": round(risk, 2), "lots": round(lots, 2), "perte_au_stop": round(lots * stop_per_oz * CONTRACT_OZ, 2) if lots >= LOT_STEP else None,
                     "trade_refuse_taille": lots < LOT_STEP, "limite_jour": round(balance * daily_pct / 100.0, 2), "arret_drawdown": round(balance * dd_pct / 100.0, 2)})
    return rows


def session_figures() -> dict:
    """Stops and order frequency measured in the rehearsals: a simulation of past periods, used to size what a session may show, not a forecast."""
    out = {}
    for name in ("pilot_rehearsal_2025", "pilot_rehearsal_2026"):
        path = p.OUT / f"{name}_journal.csv"
        if not path.exists():
            continue
        rows = p.read_journal(path)
        entries = [r for r in rows if r["event"] == "ENTERED"]
        stops = sorted(abs(float(r["price"]) - float(r["sl"])) for r in entries)
        out[name] = {"entrees": len(entries), "stop_median_usd_oz": round(statistics.median(stops), 2), "stop_max_usd_oz": round(stops[-1], 2)} if stops else {"entrees": 0}
    return out


def demo_source_hash() -> tuple[bool, str]:
    """Applies the patch to a temporary copy, never to mt5/experts."""
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copy2(p.HERE / "experts" / SOURCES[0], Path(tmp) / SOURCES[0])
        out = subprocess.run(["patch", "-s", SOURCES[0], str(p.DEMO_PATCH)], cwd=tmp, capture_output=True, text=True, check=False)
        if out.returncode != 0:
            return False, ""
        return True, hashlib.sha256((Path(tmp) / SOURCES[0]).read_bytes()).hexdigest()[:16]


def evidence(path: Path) -> dict | None:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def technical_checks(version: str, source_hash: str) -> list[tuple[str, bool, str]]:
    c: list[tuple[str, bool, str]] = []
    tag = f"ato-gold-pilot-{version}"
    files = [f"mt5/experts/{n}" for n in SOURCES] + ["mt5/demo/ATO_Gold_Pilot_demo.patch"]
    c.append((f"étiquette {tag} présente", bool(git("rev-parse", "-q", "--verify", f"refs/tags/{tag}")), git("rev-parse", "--short", f"{tag}^{{commit}}")))
    changed = git("diff", "--name-only", tag, "--", *files) if c[-1][1] else "étiquette absente"
    c.append(("sources et correctif identiques à l'étiquette", not changed, changed.replace("\n", ", ")))

    source = (p.HERE / "experts" / SOURCES[0]).read_text(encoding="utf-8")
    c.append(("le robot du dépôt reste réservé au testeur", "InpHumanApproval" not in source and "ACCOUNT_TRADE_MODE" not in source and "if(!MQLInfoInteger(MQL_TESTER))" in source, ""))
    same = all((INSTALLED / n).exists() and (INSTALLED / n).read_bytes() == (p.HERE / "experts" / n).read_bytes() for n in SOURCES)
    c.append(("le terminal a compilé ces sources", same and (INSTALLED / f"{p.EXPERT}.ex5").exists(), ""))
    binary = INSTALLED / f"{p.EXPERT}.ex5"
    c.append(("binaire plus récent que ses sources", binary.exists() and all(binary.stat().st_mtime >= (INSTALLED / n).stat().st_mtime for n in SOURCES if (INSTALLED / n).exists()), ""))
    c.append(("aucune copie de la variante démo dans le terminal", not list(INSTALLED.glob(f"{p.DEMO_REPLAY}*")), ""))
    applies, demo_hash = demo_source_hash()
    c.append(("le correctif démo s'applique, sur une copie temporaire", applies, demo_hash))

    expected = [n for n in p.SCENARIOS if n not in ("base", "rehearsal")]
    results = {n: evidence(p.OUT / f"pilot_{n}_2024.json") for n in expected}
    ok = [n for n, r in results.items() if r and r["source_sha256"] == source_hash and r["failed"] == 0]
    c.append(("protections vues en action, sur ce code", len(ok) == len(expected), f"{len(ok)}/{len(expected)}" + (f" ; manquent : {sorted(set(expected) - set(ok))}" if len(ok) != len(expected) else "")))
    restart = evidence(p.OUT / "pilot_restart.json") or []
    fresh = (p.OUT / "pilot_restart.json").exists() and binary.exists() and (p.OUT / "pilot_restart.json").stat().st_mtime >= binary.stat().st_mtime
    c.append(("redémarrages contrôlés, après la dernière compilation", bool(restart) and all(r["ok"] for r in restart) and fresh, f"{sum(r['ok'] for r in restart)}/{len(restart)}"))
    for year in ("2023", "2024"):
        base, frozen = evidence(p.OUT / f"pilot_base_{year}.json"), evidence(p.FROZEN_030 / f"pilot_base_{year}.json")
        gaps = p.same_trades(base["summary"]["proof"]["trades"], frozen["summary"]["proof"]["trades"]) if base and frozen else ["absent"]
        c.append((f"{year} : mêmes trades que 0.3.0, code testé", bool(base) and base["source_sha256"] == source_hash and not gaps, f"{len(base['summary']['proof']['trades']) if base else 0} trades, {len(gaps)} écarts"))
    replay, base = evidence(p.OUT / "pilot_demo_replay_2024.json"), evidence(p.OUT / "pilot_base_2024.json")
    gaps = p.same_trades(replay["summary"]["proof"]["trades"], base["summary"]["proof"]["trades"]) if replay and base else ["absent"]
    c.append(("variante démo rejouée dans le testeur : mêmes trades", bool(replay) and replay["source_sha256"] == demo_hash and not gaps, f"{len(gaps)} écarts"))
    rehearsal = [evidence(p.OUT / f"pilot_rehearsal_{y}.json") for y in p.REHEARSALS]
    c.append(("répétitions en ticks réels sans erreur d'exécution (faites sur 0.3.0)", all(r and r["exec_errors"] == 0 for r in rehearsal), ", ".join(str(r["source_sha256"]) for r in rehearsal if r)))

    demo_file = p.HERE / "experts" / f"{p.DEMO_EXPERT}.mq5"
    c.append(("robot démo autorisé : exactement la source figée plus le correctif", demo_file.exists() and p.demo_source() == demo_file.read_text(encoding="utf-8"), demo_file.name))
    record = evidence(p.DEMO_RECORD) or {}
    installed = INSTALLED / f"{p.DEMO_EXPERT}.ex5"
    same_binary = bool(record) and installed.exists() and sha256(installed) == record.get("binary_sha256")
    c.append(("binaire démo installé = binaire rejoué et enregistré (aucune recompilation depuis)", same_binary, (record.get("binary_sha256") or "")[:16]))
    demo_run = evidence(p.OUT / "pilot_demo_2024.json")
    gaps = p.same_trades(demo_run["summary"]["proof"]["trades"], base["summary"]["proof"]["trades"]) if demo_run and base else ["absent"]
    c.append(("robot démo rejoué dans le testeur : mêmes trades", bool(record.get("replay_ok")) and not gaps and demo_run["failed"] == 0, f"{len(gaps)} écarts"))
    c.append(("aucun testeur ni terminal ouvert pendant ce contrôle", not terminal_running(), ""))
    c.append(("pas de fichier d'arrêt d'urgence restant", not (COMMON / "EMERGENCY_STOP").exists(), ""))
    for name in ("gold_pilot_state.txt", "gold_pilot_journal.csv"):
        c.append((f"pas de {name} d'une session antérieure", not (COMMON / name).exists(), ""))
    c.append((".env non suivi par git", not git("ls-files", "--", ".env"), ""))
    c.append(("aucun .env dans cette branche", subprocess.run(["git", "cat-file", "-e", "HEAD:.env"], cwd=ROOT, capture_output=True, check=False).returncode != 0, ""))
    return c


def security_status() -> dict:
    """Counts and places only, never a value."""
    values = secret_scan.known_values()
    pats = secret_scan.patterns(values)
    env = ROOT / ".env"
    sensitive = ("login", "password", "investor")
    current = sorted({k for k, _ in secret_scan.candidates(env.read_text(encoding="utf-8", errors="replace")) if k in sensitive}) if env.exists() else []
    history = secret_scan.scan_history(pats)
    places = [r for r in history["objects_with_match"] if set(r["hits"]) & set(sensitive)]
    passwords = sorted({ref for r in places if {"password", "investor"} & set(r["hits"]) for ref in r["refs"]})
    logins = sorted({path for r in places if "login" in r["hits"] for path in r["paths"]})
    remote = git("ls-remote", "origin").splitlines()
    exposed = [ln.split()[1] for ln in remote if ln.endswith("refs/heads/mt5-strategy-tester") or ln.endswith("refs/pull/9/head")]
    return {"lignes_sensibles_dans_env": current, "refs_avec_mot_de_passe": passwords, "fichiers_historiques_avec_login": logins, "refs_distantes_exposees": exposed}


def human_points(sec: dict) -> list[str]:
    out = ["Le jour même : vérifier l'empreinte du binaire démo avec shasum, contre binaire_demo ci-dessus (DEMO_ACCOUNT_SETUP.md, section G)."]
    if sec["lignes_sensibles_dans_env"]:
        out.append(f".env contient encore : {', '.join(sec['lignes_sensibles_dans_env'])}. Le code n'en a pas besoin : à retirer, sans y écrire le nouveau compte.")
    if sec["refs_distantes_exposees"]:
        out.append(f"Références publiques à purger : {', '.join(sec['refs_distantes_exposees'])} (docs/project/ASSAINISSEMENT_DEPOT.md).")
    out += ["Vérifier à l'écran, dans MT5 : contrôles C1 à C9 de DEMO_ACCOUNT_SETUP.md (démo, MetaQuotes-Demo, USD, hedging, 10 000, 1:100, XAUUSD, aucun robot, Algo Trading coupé).",
            "Autorisation écrite : donnée le 2026-11-09 pour ATO_Gold_Pilot_Demo 0.3.1, du 2026-11-16 au 2026-11-20 (AGENTS.md). Hors de cette période, aucun ordre."]
    return out


def main() -> None:
    source = (p.HERE / "experts" / SOURCES[0]).read_text(encoding="utf-8")
    version, source_hash = version_of(source), p.source_hash()
    inputs = defaults(source)
    figures = session_figures()
    risk, lots, daily, dd = (float(inputs[k]) for k in ("InpRiskPct", "InpMaxTotalLots", "InpMaxDailyLossPct", "InpMaxDrawdownPct"))
    latest = figures.get("pilot_rehearsal_2026", {})
    limits = {"risque_par_trade_pct": risk, "lots_max": lots, "positions_max": int(inputs["InpMaxPositions"]), "entrees_par_jour_max": int(inputs["InpMaxTradesPerDay"]),
              "perte_jour_pct": daily, "drawdown_arret_pct": dd, "pertes_consecutives_pause": int(inputs["InpMaxConsecLosses"]), "pause_heures": int(inputs["InpLossPauseHours"]),
              "sortie_duree_heures": int(inputs["InpMaxHoldHours"]), "cloture_vendredi_heure_serveur": int(inputs["InpFridayCloseHour"]), "spread_max_points": int(inputs["InpMaxSpreadPoints"])}
    tables = {f"stop_{label}": loss_table(BALANCES, latest[key], risk, lots, daily, dd) for label, key in (("median", "stop_median_usd_oz"), ("max", "stop_max_usd_oz")) if key in latest}
    checks = technical_checks(version, source_hash)
    sec = security_status()
    binary = INSTALLED / f"{p.EXPERT}.ex5"
    _, demo_hash = demo_source_hash()
    identity = {"robot": p.EXPERT, "version": version, "commit": git("rev-parse", "--short", f"ato-gold-pilot-{version}^{{commit}}"), "etiquette": f"ato-gold-pilot-{version}", "empreinte_sources_testeur": source_hash,
                "empreinte_binaire_testeur": sha256(binary)[:16] if binary.exists() else None, "sha256_correctif_demo": sha256(p.DEMO_PATCH)[:16], "empreinte_sources_demo": demo_hash, "magic": int(inputs["InpMagic"]),
                "commentaire_des_ordres": f"ATO-GOLD {version}", "binaire_demo": (evidence(p.DEMO_RECORD) or {}).get("binary_sha256", "absent"), "robot_a_attacher": f"{p.DEMO_EXPERT}.ex5"}
    failed = [c for c in checks if not c[1]]
    humans = human_points(sec)
    verdict = "TECHNIQUE_INCOMPLET" if failed else "TECHNIQUE_PRET"
    record = {"quand": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "identite": identity, "compte_prevu": {"serveur": "MetaQuotes-Demo", "type": "démo", "numero": "vérifié à l'écran par le propriétaire, jamais stocké ici"},
              "plafonds": limits, "plafonds_en_dollars": tables, "mesures_repetition": figures, "controles": [{"nom": n, "ok": ok, "info": i} for n, ok, i in checks], "securite": sec, "points_humains": humans, "verdict": verdict, "ordres_autorises": False}
    out = p.OUT / f"preflight_{version}.json"
    out.write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    print(f"\nATO Gold Pilot {version} : contrôle préalable de la session démo. Cet outil n'autorise rien ; autorisation du propriétaire : AGENTS.md (2026-11-16 → 2026-11-20).")
    for k, v in identity.items():
        print(f"  {k} : {v}")
    print("\nPlafonds :", ", ".join(f"{k}={v}" for k, v in limits.items()))
    print("\nContrôles techniques :")
    for n, ok, i in checks:
        print(f"  {'PASS' if ok else 'FAIL'}  {n}" + (f" — {i}" if i else ""))
    print(f"\nSécurité : {json.dumps(sec, ensure_ascii=False)}")
    print("\nReste à faire, par vous :")
    for h in humans:
        print(f"  [ ] {h}")
    print(f"\nVerdict : {verdict} ({len(checks) - len(failed)}/{len(checks)} contrôles). Résumé : {out}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
