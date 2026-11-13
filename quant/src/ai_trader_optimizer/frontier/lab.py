"""Frontier lab — running pre-registered hypotheses and judging them with the criteria of quant/frontier/PROTOCOL.md.

    python -m ai_trader_optimizer.frontier ingest XAUUSD_M1_mqdemo <export.csv> [...]
    python -m ai_trader_optimizer.frontier run quant/frontier/hypotheses/FH-01_orb.json [--workers 6]
    python -m ai_trader_optimizer.frontier evaluate XAUUSD_M1_mqdemo
    python -m ai_trader_optimizer.frontier verify

A hypothesis file (mechanism, sources, rule, parameter grid) must be COMMITTED before its first trial: the runner
refuses a file that git does not know or that differs from HEAD. Every configuration is reserved in the chained
registry before it runs; a recorded result is returned as it is and never computed again.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from . import stats
from .data import REGISTRY_PATH, Bars, ingest, lab_dir, load, specs
from .registry import Registry, canonical, trial_id
from .sim import Costs, simulate_trades
from .strategies import FAMILIES, Ctx, grid

RISK_FRAC = 0.005          # capital risked per trade at the stop: the normalised size of the protocol
SCREEN_BUDGET = 300        # configurations per family and dataset (protocol, section 6)
PLACEBO_DRAWS = 1000
# D2 is the ORIGINAL criterion of the protocol (t and deflated Sharpe on the observed variance of the trials).
# `max_rc_p` only feeds the exploratory reading: deviation 1 was refused by the owner on 2026-11-12.
CRITERIA = {"min_trades": 150, "min_changes": 60, "min_t": 2.5, "min_dsr": 0.90, "max_rc_p": 0.10,
             "min_years_frac": 0.60, "min_placebo_pct": 95.0, "min_plateau": 0.70,
            "plateau_t": 1.0, "wf_t": 1.5, "max_dd_pct": 12.0, "worst_day_pct": -3.0}
_STATE: dict = {}


class LabError(RuntimeError):
    pass


def code_hash() -> str:
    h = hashlib.sha256()
    for path in sorted(Path(__file__).resolve().parent.glob("*.py")):
        h.update(path.name.encode() + b"\0" + path.read_bytes() + b"\0")
    return h.hexdigest()[:16]


def _git(args: list[str], cwd: Path) -> tuple[int, str]:
    out = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=False)
    return out.returncode, out.stdout.strip()


def committed_hypothesis(path: Path) -> dict:
    """The hypothesis, only if git holds exactly this file: it was written before its first trial."""
    path = Path(path).resolve()
    known, _ = _git(["ls-files", "--error-unmatch", path.name], path.parent)
    same, _ = _git(["diff", "--quiet", "HEAD", "--", path.name], path.parent)
    if known != 0 or same != 0:
        raise LabError(f"{path.name} doit être commité tel quel avant tout essai (pré-enregistrement)")
    hyp = json.loads(path.read_text(encoding="utf-8"))
    hyp["_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
    hyp["_commit"] = _git(["rev-parse", "--short", "HEAD"], path.parent)[1]
    return hyp


def series_hash(daily: pd.Series) -> str:
    """Fingerprint of a daily return series: recorded with the result, verified every time the series is read."""
    return hashlib.sha256(daily.index.asi8.tobytes() + daily.to_numpy(dtype="float64").tobytes()).hexdigest()


def check_same_hypothesis(reg: Registry, family: str, dataset: str, hyp: dict) -> None:
    """A hypothesis file that changed after its first trial is another hypothesis: it needs another label."""
    earlier = {t.get("hypothesis_sha256") for t in reg.trials(dataset=dataset, family=family)} - {None}
    if earlier and earlier != {hyp["_sha256"]}:
        raise LabError(f"la fiche {hyp['id']} a changé depuis ses premiers essais : une grille modifiée exige une nouvelle étiquette")


def results_dir(dataset: str, role: str) -> Path:
    path = lab_dir() / "results" / dataset / role
    path.mkdir(parents=True, exist_ok=True)
    return path


def measure_detail(ctx: Ctx, bars: Bars, family: str, params: dict, seed: int) -> dict:
    """One configuration under the three cost scenarios, with its placebo and its drift benchmark, pieces kept apart."""
    intents = FAMILIES[family](ctx, **params)
    frame, calendar = bars.frame, bars.calendar
    by_scenario = {s: simulate_trades(frame, intents, Costs.from_spec(bars.spec, s)) for s in ("stressed", "nominal", "severe")}
    trades = by_scenario["stressed"]
    daily = {s: stats.daily_returns(t, calendar, RISK_FRAC) for s, t in by_scenario.items()}
    body = {"intents": int(len(intents)), "metrics": stats.metrics(daily["stressed"], trades)}
    for s in ("nominal", "severe"):
        body[s] = {"net_pct": round(float(daily[s].sum()) * 100.0, 4), "t_nw": round(stats.nw_tstat(daily[s].to_numpy()), 3), "trades": int(len(by_scenario[s]))}
    draws, actual = np.zeros(PLACEBO_DRAWS), 0.0
    if len(trades):
        taken = intents.loc[trades["intent"]]
        costs = Costs.from_spec(bars.spec, "stressed")
        as_long = simulate_trades(frame, taken.assign(side=1), costs, one_at_a_time=False).set_index("intent")["r"]
        as_short = simulate_trades(frame, taken.assign(side=-1), costs, one_at_a_time=False).set_index("intent")["r"]
        both = as_long.index.intersection(as_short.index)
        actual = float(trades.set_index("intent")["r"].reindex(both).sum())
        coin = np.random.default_rng(seed).random((PLACEBO_DRAWS, len(both))) < 0.5
        draws = np.where(coin, as_long.reindex(both).to_numpy(), as_short.reindex(both).to_numpy()).sum(axis=1)
        close = frame["close"].to_numpy()
        drift_per_bar = (close[-1] - close[0]) / max(len(close) - 1, 1)
        body.update({"total_r": round(float(trades["r"].sum()), 4), "placebo_pct": round(float((draws < actual).mean()) * 100.0, 2),
                     "all_long_r": round(float(as_long.sum()), 4), "all_short_r": round(float(as_short.sum()), 4),
                     "drift_r": round(float((trades["side"] * drift_per_bar * trades["bars"] / trades["stop"]).sum()), 4)})
    else:
        body.update({"total_r": 0.0, "placebo_pct": 0.0, "all_long_r": 0.0, "all_short_r": 0.0, "drift_r": 0.0})
    return {"body": body, "daily": daily, "trades": trades, "draws": draws, "actual_r": actual}


def measure(ctx: Ctx, bars: Bars, family: str, params: dict, seed: int) -> tuple[dict, pd.Series]:
    """One configuration: the recorded body and its daily returns at stressed costs."""
    d = measure_detail(ctx, bars, family, params, seed)
    return d["body"], d["daily"]["stressed"]


def _work(job: tuple[str, str, dict]) -> tuple[str, dict]:
    tid, family, params = job
    body, daily = measure(_STATE["ctx"], _STATE["bars"], family, params, seed=int(tid[:8], 16))
    daily.to_frame("ret").to_parquet(results_dir(_STATE["bars"].dataset, _STATE["bars"].role) / f"{tid}.parquet")
    return tid, {**body, "daily_sha256": series_hash(daily)}


def run_hypothesis(path: Path, *, role: str = "dev", workers: int = 1, registry: Registry | None = None) -> list[dict]:
    """Every configuration of a committed hypothesis on DEV. Any other period goes through `run_candidate`, one frozen
    configuration at a time: a grid is never run on a sealed or stress period."""
    if role != "dev":
        raise LabError("une grille ne se mesure que sur DEV : les périodes scellées et de stress passent par un candidat gelé")
    hyp = committed_hypothesis(path)
    reg = registry or Registry(REGISTRY_PATH)
    fn, dataset, code = hyp["family"], hyp["dataset"], code_hash()
    family = hyp.get("label", fn)  # one registry family per hypothesis file: its grid defines the neighbours
    check_same_hypothesis(reg, family, dataset, hyp)
    configs = grid(hyp["grid"])
    # A question already asked is never asked again, even after the code has changed: its recorded answer stands.
    done = {canonical(t["params"]): t for t in reg.trials(dataset=dataset, role=role, family=family)}
    jobs = []
    for params in configs:
        known = done.get(canonical(params))
        if known is not None and known["result"] is not None:
            continue
        jobs.append((known["trial"] if known else trial_id(family, dataset, role, params, "stressed", code), fn, params))
    new = [j for j in jobs if canonical(j[2]) not in done]
    if role == "dev" and len(done) + len(new) > SCREEN_BUDGET:
        raise LabError(f"budget dépassé pour {family} sur {dataset} : {len(done)} essais faits, {len(new)} demandés, plafond {SCREEN_BUDGET}")
    for tid, _, params in new:
        reg.append("reserve", {"trial": tid, "family": family, "fn": fn, "dataset": dataset, "role": role, "params": params, "scenario": "stressed",
                               "code": code, "hypothesis": hyp["id"], "hypothesis_sha256": hyp["_sha256"], "commit": hyp["_commit"]})
    if jobs:
        bars = load(dataset, role, registry=reg)
        _STATE.update(bars=bars, ctx=Ctx(bars.frame, bars.spec["timezone"], base_minutes=bars.spec.get("base_minutes", 1)))
        if workers > 1:
            import multiprocessing
            with ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context("fork")) as pool:
                outputs = list(pool.map(_work, jobs, chunksize=2))
        else:
            outputs = [_work(j) for j in jobs]
        for tid, body in outputs:
            reg.append("result", {"trial": tid, **body})
    return [t for t in reg.trials(dataset=dataset, role=role, family=family) if t["result"] is not None]


# ---------------------------------------------------------------- frozen candidates and guarded periods
def freeze_candidate(trial: str, candidate: str, *, registry: Registry | None = None, hypotheses_dir: Path | None = None) -> dict:
    """Freeze ONE configuration that passed every DEV criterion of the protocol: rule, parameters and code are fixed."""
    reg = registry or Registry(REGISTRY_PATH)
    source = next((t for t in reg.trials(role="dev") if t["trial"] == trial and t["result"] is not None), None)
    if source is None:
        raise LabError(f"essai DEV inconnu ou sans résultat : {trial}")
    if "components" in source:
        raise LabError("un portefeuille ne se gèle pas ici : sa mesure est à refaire (audit indépendant, constat 5)")
    if trial not in evaluate(source["dataset"], registry=reg, hypotheses_dir=hypotheses_dir)["candidates"]:
        raise LabError(f"{trial} ne passe pas les critères D1 à D8 du protocole : seul un candidat peut être gelé")
    body = {"candidate": candidate, "source_trial": trial, "dataset": source["dataset"], "family": source["family"], "fn": source["fn"],
            "params": source["params"], "code": code_hash()}
    reg.append("freeze", body)
    return body


def run_candidate(candidate: str, role: str, *, registry: Registry | None = None) -> dict:
    """The frozen configuration, once, on a sealed or stress period. The opening is written BEFORE the bars are read and
    cannot be repeated: a crash after it has consumed the period for this candidate."""
    reg = registry or Registry(REGISTRY_PATH)
    frozen = reg.frozen(candidate)
    if frozen is None:
        raise LabError(f"candidat non gelé : {candidate}")
    if role == "dev":
        raise LabError("un candidat gelé ne se remesure pas sur DEV")
    if frozen["code"] != code_hash():
        raise LabError("le code a changé depuis le gel : la mesure ne serait plus celle du candidat gelé")
    dataset, family, fn, params = frozen["dataset"], frozen["family"], frozen["fn"], frozen["params"]
    reg.append("unseal", {"dataset": dataset, "role": role, "candidate": candidate})
    tid = trial_id(family, dataset, role, params, "stressed", frozen["code"])
    reg.append("reserve", {"trial": tid, "family": family, "fn": fn, "dataset": dataset, "role": role, "params": params, "scenario": "stressed",
                           "code": frozen["code"], "candidate": candidate})
    bars = load(dataset, role, candidate=candidate, registry=reg)
    body, daily = measure(Ctx(bars.frame, bars.spec["timezone"], base_minutes=bars.spec.get("base_minutes", 1)), bars, fn, params, seed=int(tid[:8], 16))
    daily.to_frame("ret").to_parquet(results_dir(dataset, role) / f"{tid}.parquet")
    reg.append("result", {"trial": tid, **body, "daily_sha256": series_hash(daily)})
    return {"trial": tid, **body}


# ---------------------------------------------------------------- judgement
def _daily(dataset: str, role: str, tid: str, expected: str | None = None) -> pd.Series:
    """A stored daily series, refused if it no longer matches the fingerprint recorded with its result."""
    daily = pd.read_parquet(results_dir(dataset, role) / f"{tid}.parquet")["ret"]
    if expected is None:
        manifest = REGISTRY_PATH.parent / "daily_hashes_2026-11-12.json"   # trials measured before fingerprints were recorded
        expected = json.loads(manifest.read_text(encoding="utf-8")).get(tid) if manifest.exists() else None
    if expected is not None and series_hash(daily) != expected:
        raise LabError(f"série journalière de l'essai {tid} modifiée depuis sa mesure : jugement refusé")
    return daily


def _neighbours(params: dict, others: list[dict], spec: dict) -> list[int]:
    """Indices of the configurations that differ from `params` by one step on exactly one parameter of the grid."""
    out = []
    for n, q in enumerate(others):
        diff = [k for k in spec if q[k] != params[k]]
        if len(diff) == 1 and abs(spec[diff[0]].index(q[diff[0]]) - spec[diff[0]].index(params[diff[0]])) == 1:
            out.append(n)
    return out


def walk_forward(dailies: list[pd.Series]) -> dict:
    """Anchored walk-forward inside a family: each year trades the configuration with the best t-statistic so far."""
    if not dailies:
        return {"net_pct": 0.0, "t_nw": 0.0, "years": []}
    years = sorted(set(dailies[0].index.year))
    parts = []
    for y in years[1:]:
        past = [stats.nw_tstat(d[d.index.year < y].to_numpy()) for d in dailies]
        parts.append(dailies[int(np.argmax(past))].loc[lambda s, y=y: s.index.year == y])
    if not parts:
        return {"net_pct": 0.0, "t_nw": 0.0, "years": []}
    oos = pd.concat(parts)
    return {"net_pct": round(float(oos.sum()) * 100.0, 4), "t_nw": round(stats.nw_tstat(oos.to_numpy()), 3), "years": years[1:]}


def evaluate(dataset: str, role: str = "dev", registry: Registry | None = None, hypotheses_dir: Path | None = None) -> dict:
    """Protocol criteria D1-D8 for every recorded trial of a dataset role. N counts EVERY trial of the dataset."""
    reg = registry or Registry(REGISTRY_PATH)
    trials = [t for t in reg.trials(dataset=dataset, role=role) if t["result"] is not None]
    if not trials:
        return {"dataset": dataset, "role": role, "trials": 0, "families": {}, "rows": []}
    dailies = {t["trial"]: _daily(dataset, role, t["trial"], t["result"].get("daily_sha256")) for t in trials}
    sharpes = np.array([stats.sharpe(dailies[t["trial"]].to_numpy()) for t in trials])
    n_trials, var_sr = len(trials), float(sharpes.var(ddof=1)) if len(trials) > 1 else 0.0
    null_var = 1.0 / len(next(iter(dailies.values())))  # variance of a Sharpe estimate under the null (deviation 1)
    grids = {}
    for path in sorted(Path(hypotheses_dir or REGISTRY_PATH.parents[1] / "hypotheses").glob("*.json")):
        h = json.loads(path.read_text(encoding="utf-8"))
        if h["dataset"] == dataset:
            grids[h.get("label", h["family"])] = h["grid"]
    families, rows = {}, []
    for family in sorted({t["family"] for t in trials}):
        members = [t for t in trials if t["family"] == family]
        series = [dailies[t["trial"]] for t in members]
        wf = walk_forward(series)
        rc = stats.reality_check(np.column_stack([s.to_numpy() for s in series]))
        families[family] = {"trials": len(members), "walk_forward": wf, "reality_check_p": round(rc, 4),
                            "positive": int(sum(t["result"]["metrics"]["net_pct"] > 0 for t in members))}
        spec = grids.get(family, {})
        plist = [t["params"] for t in members]
        for t in members:
            r, m = t["result"], t["result"]["metrics"]
            near = _neighbours(t["params"], plist, spec) if spec else []
            good = [k for k in near if members[k]["result"]["metrics"]["net_pct"] > 0 and members[k]["result"]["metrics"]["t_nw"] >= CRITERIA["plateau_t"]]
            plateau = len(good) / len(near) if near else None
            dsr = stats.deflated_sharpe(dailies[t["trial"]].to_numpy(), var_sr, n_trials)             # protocol
            dsr_null = stats.deflated_sharpe(dailies[t["trial"]].to_numpy(), null_var, n_trials)      # exploratory
            checks = {
                # a slow, position-based strategy is counted in changes of position (protocol, D1)
                "D1": r["position_changes"] >= CRITERIA["min_changes"] if "position_changes" in r else m.get("trades", 0) >= CRITERIA["min_trades"],
                "D2": m["t_nw"] >= CRITERIA["min_t"] and dsr >= CRITERIA["min_dsr"],
                "D3": m["years"] > 0 and m["years_positive"] / m["years"] >= CRITERIA["min_years_frac"] and m["first_half_pct"] > 0 and m["second_half_pct"] > 0,
                "D4": r["placebo_pct"] >= CRITERIA["min_placebo_pct"] and r["total_r"] > r["drift_r"],
                "D5": plateau is not None and plateau >= CRITERIA["min_plateau"],
                "D6": wf["net_pct"] > 0 and wf["t_nw"] >= CRITERIA["wf_t"],
                "D7": r["severe"]["net_pct"] > 0,
                "D8": m["max_dd_pct"] <= CRITERIA["max_dd_pct"] and m["worst_day_pct"] >= CRITERIA["worst_day_pct"],
            }
            rows.append({"trial": t["trial"], "family": family, "params": t["params"], "trades": m.get("trades", 0), "net_pct": m["net_pct"],
                         "nominal_pct": r["nominal"]["net_pct"], "severe_pct": r["severe"]["net_pct"], "t_nw": m["t_nw"], "sharpe_ann": m["sharpe_ann"],
                         "dsr": round(dsr, 4), "dsr_null_variance": round(dsr_null, 4), "max_dd_pct": m["max_dd_pct"], "placebo_pct": r["placebo_pct"], "plateau": None if plateau is None else round(plateau, 3),
                         "years_positive": f"{m['years_positive']}/{m['years']}", "checks": checks, "passed": sum(checks.values()),
                         "candidate": all(checks.values()),
                         # EXPLORATORY, never a verdict: D2 replaced by "t and family Reality Check" (refused deviation 1)
                         "exploratory_d2": m["t_nw"] >= CRITERIA["min_t"] and rc <= CRITERIA["max_rc_p"],
                         "exploratory_candidate": all(v for k, v in checks.items() if k != "D2") and m["t_nw"] >= CRITERIA["min_t"] and rc <= CRITERIA["max_rc_p"]})
    rows.sort(key=lambda x: (-x["passed"], -x["dsr"], -x["t_nw"]))
    return {"dataset": dataset, "role": role, "trials": n_trials, "var_sharpe": var_sr,
            "expected_max_sharpe_ann": round(stats.expected_max_sharpe(var_sr, n_trials) * math.sqrt(stats.TRADING_DAYS), 3),
            "exploratory": {"note": "analyse exploratoire, hors protocole : écart n° 1 refusé par le propriétaire le 2026-11-12",
                            "expected_max_sharpe_ann_null_variance": round(stats.expected_max_sharpe(null_var, n_trials) * math.sqrt(stats.TRADING_DAYS), 3),
                            "candidates": [x["trial"] for x in rows if x["exploratory_candidate"]]},
            "families": families, "rows": rows, "candidates": [x["trial"] for x in rows if x["candidate"]]}


def report_markdown(ev: dict, top: int = 15) -> str:
    lines = [f"# Frontier — jugement de {ev['dataset']} / {ev['role']}", "",
             "**Simulations, coûts stressés.** Aucun de ces chiffres n'est une performance réalisable ; un résultat sur DEV n'est jamais une preuve.", "",
             f"- Essais comptés : **{ev['trials']}**. Sharpe annualisé maximal attendu par chance, selon le protocole (variance observée des essais) : **{ev.get('expected_max_sharpe_ann', 0)}**.",
             f"- **Candidats selon le protocole d'origine (D1 à D8) : {len(ev.get('candidates', []))}.**",
             f"- *Analyse exploratoire, hors protocole (écart n° 1 refusé le 2026-11-12) :* avec la variance théorique, le maximum attendu par chance serait {ev.get('exploratory', {}).get('expected_max_sharpe_ann_null_variance', 0)} ; avec D2 remplacé par « t ≥ 2,5 et Reality Check ≤ 0,10 », {len(ev.get('exploratory', {}).get('candidates', []))} configuration(s) passeraient. Cette lecture ne donne droit à rien.",
             "", "## Par famille",
             "| Famille | Essais | Net > 0 | Walk-forward net % | t | Reality Check p |", "|---|---|---|---|---|---|"]
    for name, f in ev["families"].items():
        lines.append(f"| {name} | {f['trials']} | {f['positive']} | {f['walk_forward']['net_pct']} | {f['walk_forward']['t_nw']} | {f['reality_check_p']} |")
    lines += ["", f"## Les {top} meilleures configurations", "| Essai | Famille | Paramètres | Trades | Net % | Sévère % | t | DSR | DD % | Placebo | Plateau | Années + | Critères échoués |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for x in ev["rows"][:top]:
        failed = ", ".join(k for k, v in x["checks"].items() if not v) or "aucun"
        params = ", ".join(f"{k}={v}" for k, v in x["params"].items())
        lines.append(f"| {x['trial'][:8]} | {x['family']} | {params} | {x['trades']} | {x['net_pct']} | {x['severe_pct']} | {x['t_nw']} | {x['dsr']} | {x['max_dd_pct']} | {x['placebo_pct']} | {x['plateau']} | {x['years_positive']} | {failed} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("ingest")
    a.add_argument("dataset")
    a.add_argument("files", nargs="+", type=Path)
    r = sub.add_parser("run")
    r.add_argument("hypothesis", type=Path)
    r.add_argument("--workers", type=int, default=1)
    e = sub.add_parser("evaluate")
    e.add_argument("dataset")
    e.add_argument("--report", type=Path)
    sub.add_parser("verify")
    args = ap.parse_args(argv)
    try:
        if args.cmd == "ingest" and specs()[args.dataset].get("kind") == "panel":
            from .daily import ingest_panel
            m = ingest_panel(args.dataset, args.files[0])
            print(f"{m['rows']} fixings du {m['first']} au {m['last']}, {len(m['instruments'])} instruments, variations > 5 % : {m['moves_over_5pct']}")
        elif args.cmd == "ingest":
            manifest = ingest(args.dataset, args.files)
            for year, info in sorted(manifest["years"].items()):
                print(f"{year}: {info['rows']} barres, {info['days']} jours, sauts > 2 % : {info['jumps_over_2pct']}, trous > 3 jours : {info['gaps_over_3_days']}")
        elif args.cmd == "run":
            from .portfolio import run_portfolio
            declared = json.loads(args.hypothesis.read_text(encoding="utf-8"))
            if declared.get("kind") == "positions":
                from .daily import run_positions
                done = run_positions(args.hypothesis)
            else:
                done = (run_portfolio if "datasets" in declared else run_hypothesis)(args.hypothesis, workers=args.workers)
            print(f"{len(done)} essais enregistrés pour {args.hypothesis.name}")
        elif args.cmd == "evaluate":
            ev = evaluate(args.dataset)
            text = report_markdown(ev)
            if args.report:
                args.report.write_text(text, encoding="utf-8")
                args.report.with_suffix(".json").write_text(canonical(ev) + "\n", encoding="utf-8")
            print(text)
        elif args.cmd == "verify":
            entries = Registry(REGISTRY_PATH).entries()
            print(f"registre intact : {len(entries)} entrées")
    except (LabError, RuntimeError) as exc:
        print(f"refusé : {exc}", file=sys.stderr)
        return 2
    return 0
