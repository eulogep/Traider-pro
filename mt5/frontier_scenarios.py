#!/usr/bin/env python3
"""Runs the protection, restart and failure scenarios of ATO_Frontier_EA in the isolated Strategy Tester and checks them.

    ATO_FRONTIER_ONLINE=1 ATO_FRONTIER_LOGIN_FILE=<file outside the repo> quant/.venv/bin/python mt5/frontier_scenarios.py [names…]

Each scenario is run by frontier_tester.py (custom symbol XAUUSD.F, read-only login), then checked from what the
tester wrote: the report's deals, the robot's journal (ATO\\frontier_journal.csv) and its saved state. When the
scenario trades, it is also compared trade by trade with the Python replay (frontier_compare.py). Every check is
written as it came out, pass or fail, to quant/frontier/verification_2026-11-19/mt5/scenarios.json.
"""
from __future__ import annotations

import csv
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "quant" / "src"))
import frontier_compare as fc
import frontier_tester as ft
from ai_trader_optimizer.external_lab.mt5_report import read_members

DEST = HERE.parent / "quant" / "frontier" / "verification_2026-11-19" / "mt5"
ORDER = ["reference", "smoke", "drawdown", "daily", "lots_cap", "orders_day", "bad_limits", "bad_currency", "halt_file", "bad_state",
         "continuous", "restart_a", "restart_b"]


def journal(name: str) -> list[dict]:
    f = ft.RESULTS / name / "frontier_journal.csv"
    if not f.exists():
        return []
    with open(f, encoding="latin-1") as h:
        return list(csv.DictReader(h, delimiter=";"))


def deals(name: str) -> list:
    rep = ft.RESULTS / name / f"frontier_{name}.htm"
    if not rep.exists():
        return []
    reps, _ = read_members(rep.name, rep.read_bytes())
    return [d for r in reps for d in r.deals if d.symbol]


def tester_log(name: str) -> str:
    return "".join(p.read_text(encoding="utf-16", errors="replace") for p in (ft.RESULTS / name).glob("*Tester*.log"))


def check(name: str) -> dict:
    j, d = journal(name), deals(name)
    entries = [x for x in d if x.direction == "in"]
    filled = [x for x in j if x["event"] == "signal" and x["detail"].startswith(("filled", "partial"))]
    out: dict = {"scenario": name, "deals": len(d), "entrees": len(entries)}
    checks: dict[str, bool] = {}
    if name in ("reference", "smoke", "drawdown", "daily", "lots_cap", "orders_day", "continuous"):
        fc.main(name)
        cmp = json.loads((ft.RESULTS / name / "comparaison.json").read_text(encoding="utf-8"))
        out["comparaison"] = {k: cmp[k] for k in ("trades_mt5", "trades_python", "apparies_sur_l_heure_d_ouverture", "volumes_identiques",
                                                  "prix_ouverture_identiques", "prix_cloture_identiques", "resultats_identiques_au_centime",
                                                  "resultat_mt5", "resultat_python")}
        checks["identique_a_la_specification_python"] = (cmp["trades_mt5"] == cmp["trades_python"] == cmp["apparies_sur_l_heure_d_ouverture"]
                                                          == cmp["resultats_identiques_au_centime"])
    if name == "drawdown":
        # two layers: the entry budget (drawdown + open risk + the new trade's risk) stops entries BEFORE the limit;
        # the hard halt at the limit is the last resort (gap, slippage)
        import numpy as np
        bal = np.array([10_000.0] + [x.balance for x in d if x.balance])
        peak = np.maximum.accumulate(bal)
        out["drawdown_solde_max_pct"] = round(float(((peak - bal) / peak).max()) * 100, 2)
        out["entrees_refusees_par_le_budget"] = sum("budget de drawdown" in x["detail"] for x in j)
        checks["limite_de_3_pct_jamais_franchie"] = out["drawdown_solde_max_pct"] < 3.0
        checks["entrees_bloquees_par_le_budget_avant_la_limite"] = out["entrees_refusees_par_le_budget"] > 0
        halts = [x for x in j if x["event"] == "halt"]
        out["arret_definitif_declenche"] = bool(halts)
        if halts:
            t = halts[0]["time"]
            checks["aucune_entree_apres_l_arret"] = not [x for x in filled if x["time"] > t]
    if name == "daily":
        flat = [x for x in j if x["event"] == "closed" and "journaliere" in x["detail"]]
        out["fermetures_limite_journaliere"] = len(flat)
        checks["fermeture_a_la_limite_journaliere"] = len(flat) > 0
        checks["jamais_d_arret_definitif"] = not [x for x in j if x["event"] == "halt"]
        days_flat = {x["time"][:10] for x in flat}
        checks["aucune_entree_le_meme_jour_apres_la_limite"] = not [x for x in filled if x["time"][:10] in days_flat and
                                                                   x["time"] > min(y["time"] for y in flat if y["time"][:10] == x["time"][:10])]
        checks["reprise_un_autre_jour"] = any(x["time"][:10] not in days_flat and x["time"] > min(days_flat) for x in filled) if days_flat else False
    if name == "lots_cap":
        checks["aucun_volume_au_dessus_de_0_03"] = all(x.volume <= 0.03 + 1e-9 for x in entries) and len(entries) > 0
    if name == "orders_day":
        per_day: dict[str, int] = {}
        for x in entries:
            k = str(x.time)[:10]
            per_day[k] = per_day.get(k, 0) + 1
        out["max_entrees_par_jour"] = max(per_day.values()) if per_day else 0
        checks["au_plus_un_ordre_par_jour"] = bool(per_day) and max(per_day.values()) <= 1
        checks["refus_motive"] = any("ordres du jour" in x["detail"] for x in j)
    if name in ("bad_limits", "bad_currency", "bad_state"):
        log = tester_log(name)
        checks["aucune_transaction"] = len(d) == 0
        checks["demarrage_refuse"] = ("initialization failed" in log or "OnInit" in log or "INIT_FAILED" in log or "init failed" in log
                                      or not [x for x in j if x["event"] in ("start", "resume")])
    if name == "bad_state":
        st = ft.RESULTS / name / "frontier_state.txt"
        checks["fichier_d_etat_conserve"] = st.exists() and st.read_text(encoding="ascii", errors="replace").startswith("ceci")
    if name == "halt_file":
        checks["aucune_transaction"] = len(d) == 0
        checks["arret_d_urgence_journalise"] = any(x["event"] == "halt" and "urgence" in x["detail"] for x in j)
    if name == "restart_b":
        resumed = [x for x in j if x["event"] == "resume"]
        checks["reprise_depuis_l_etat_sauve"] = bool(resumed) and "signaux connus : 0" not in resumed[0]["detail"]
        a_ids = {x["id"] for x in journal("restart_a") if x["event"] == "signal" and x["id"]}
        b_sent = {x["id"] for x in filled}
        checks["aucun_signal_de_la_premiere_partie_renvoye"] = not (a_ids & b_sent)
        cont = mt5_trades("continuous")
        split = mt5_trades("restart_a") + mt5_trades("restart_b")
        same = [t for t in split if t in cont]
        out["trades_continu"], out["trades_en_deux_parties"], out["trades_identiques"] = len(cont), len(split), len(same)
        out["note"] = ("limite du testeur : chaque passe repart d'un compte virtuel neuf de 10 000 $ et ferme les positions à la fin ; "
                       "la seconde partie retrouve donc un budget de drawdown que le passage continu avait épuisé. Ce scénario vérifie "
                       "la reprise de l'état et l'absence de renvoi ; le redémarrage sur un MÊME compte est vérifié par la "
                       "spécification Python (test_restart_resumes_from_the_saved_state_without_a_duplicate)")
        checks["parties_communes_identiques_au_continu"] = all(t in split for t in cont[:len([x for x in cont if x[0] < "2023-04-01"])])
    out["controles"] = checks
    out["tous_reussis"] = all(checks.values()) if checks else None
    return out


def mt5_trades(name: str) -> list[tuple]:
    return [(str(t["open_time"]), t["side"], t["lots"], t["open_price"]) for t in fc.mt5_deals_to_trades(deals(name))]


def recheck(names: list[str]) -> int:
    """Re-reads the files of runs already made, without launching the tester."""
    path = DEST / "scenarios.json"
    results = json.loads(path.read_text(encoding="utf-8"))
    for name in names:
        keep = {k: results[name][k] for k in ("duree_s", "fichiers_ecrits_dans_l_environnement_demo", "code_pilote")}
        results[name] = {**check(name), **keep}
        print(name, results[name].get("controles"))
    path.write_text(json.dumps(results, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    return 0


def main(names: list[str]) -> int:
    DEST.mkdir(parents=True, exist_ok=True)
    path = DEST / "scenarios.json"
    results = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    for name in names or ORDER:
        code = ft.run(name)
        results[name] = {**check(name), "duree_s": json.loads((ft.RESULTS / name / "run.json").read_text(encoding="utf-8"))["seconds"],
                         "fichiers_ecrits_dans_l_environnement_demo": json.loads((ft.RESULTS / name / "run.json").read_text(encoding="utf-8"))["demo_prefix_files_written"],
                         "code_pilote": code}
        path.write_text(json.dumps(results, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
        print(name, results[name].get("controles"), flush=True)
        for f in ("comparaison.json", "comparaison_trades.csv"):
            if (ft.RESULTS / name / f).exists():
                shutil.copyfile(ft.RESULTS / name / f, DEST / f"{f.split('.')[0]}_{name}.{f.split('.')[1]}")
    return 0


if __name__ == "__main__":
    sys.exit(recheck(sys.argv[2:]) if sys.argv[1:2] == ["--recheck"] else main(sys.argv[1:]))
