"""ORB Lab runner and judge (EXP-0017). Official verdicts follow the ORIGINAL Frontier criteria D1–D8: correction 2a was
refused by the counter-audit of 2026-12-16 and only appears as an exploratory column. Two vetoes are added by the
owner's decision of 2026-12-16: D9 (a stop on every trade, never an addition to a loser) and D10 (extreme-risk auditor).

    ATO_FRONTIER_DIR=<frontier data, read only> python -m ai_trader_optimizer.orb_lab run quant/orb_lab/hypotheses/OL-01.json
    ATO_FRONTIER_DIR=...                          python -m ai_trader_optimizer.orb_lab judge XAUUSD_M1_mqdemo
"""

from __future__ import annotations

import json
import math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from ..evaluator_v2.extreme_risk import audit
from ..frontier import lab as frontier
from ..frontier import stats
from ..frontier.data import REGISTRY_PATH as FRONTIER_REGISTRY
from ..frontier.data import Bars, load
from ..frontier.registry import Registry, canonical, trial_id
from ..frontier.sim import Costs, simulate_trades
from ..frontier.strategies import Ctx
from ..paths import PROJECT_ROOT
from .strategy import exposed_to_release, orb, releases

HOME = PROJECT_ROOT / "orb_lab"
REGISTRY_PATH = HOME / "registry" / "trials.jsonl"
RESULTS = PROJECT_ROOT / "data" / "orb_lab"
CALENDAR = HOME / "calendar" / "us_scheduled_releases_2020_2024.json"
GROUPS = {"XAUUSD_M1_mqdemo": "gold", "BTCUSDT_5m_binance": "crypto", "ETHUSDT_5m_binance": "crypto",
          "EURUSD_M1_mqdemo": "forex", "USDJPY_M1_mqdemo": "forex"}
PLACEBO_SHIFT = 7          # days: the same weekday, one week later
BUDGET = 100               # configurations per dataset for the whole ORB campaign
_STATE: dict = {}


def orb_news(ctx: Ctx, *, news: str, **params) -> pd.DataFrame:
    """ORB with a calendar rule: `exclude` drops trades exposed to a scheduled release, `only` keeps nothing else,
    `placebo_exclude` / `placebo_only` apply the same rule to the calendar shifted by one week."""
    intents = orb(ctx, **params)
    if news == "off" or not len(intents):
        return intents
    calendar = json.loads(CALENDAR.read_text(encoding="utf-8"))
    when = releases(calendar, _STATE["tz"], PLACEBO_SHIFT if news.startswith("placebo") else 0)
    hit = exposed_to_release(intents, when)
    return intents[hit if news.endswith("only") else ~hit]


def configurations(hyp: dict) -> list[dict]:
    """Star design: the reference, then one factor changed at a time, for each session; plus the listed fixed rules."""
    out = []
    for session in hyp["sessions"]:
        for base in hyp["references"]:
            ref = {"session": session, **base}
            out.append(ref)
            if base is hyp["references"][0]:
                out += [{**ref, k: v} for k, values in hyp["factors"].items() for v in values if v != ref[k]]
        out += [{"session": session, **extra} for extra in hyp.get("fixed", [])]
    unique = {canonical(c): c for c in out}
    return list(unique.values())


def spec_of(hyp: dict) -> dict:
    """Ordered values per parameter, used to find the one-step neighbours (D5). Sessions are not neighbours of each other."""
    spec: dict[str, list] = {}
    for c in configurations(hyp):
        for k, v in c.items():
            if v not in spec.setdefault(k, []):
                spec[k].append(v)
    return {k: v if k in ("entry", "direction", "stop", "session", "news") else sorted(v) for k, v in spec.items()}


def neighbours(params: dict, others: list[dict], spec: dict) -> list[int]:
    out = []
    for n, q in enumerate(others):
        diff = [k for k in spec if q[k] != params[k]]
        if len(diff) == 1 and diff[0] != "session":
            axis = spec[diff[0]]
            if isinstance(axis[0], str) or abs(axis.index(q[diff[0]]) - axis.index(params[diff[0]])) == 1:
                out.append(n)
    return out


def positions(bars: Bars, trades: pd.DataFrame, risk: float = frontier.RISK_FRAC) -> pd.DataFrame:
    """Position register for the extreme-risk auditor: exposure at constant risk per trade, worst unrealised loss on the bars."""
    f = bars.frame
    start = np.searchsorted(f.index.to_numpy(), trades["entry_ts"].to_numpy("datetime64[ns]"))
    high, low, spread = f["high"].to_numpy(), f["low"].to_numpy(), f["spread"].to_numpy()
    side, entry, stop = (trades[c].to_numpy(float) for c in ("side", "entry", "stop"))
    size, net = risk * entry / stop, trades["r"].to_numpy(float) * risk
    gross = side * size * (trades["exit"].to_numpy(float) / entry - 1.0)
    worst = np.empty(len(trades))
    for k, (i, n) in enumerate(zip(start, trades["bars"].to_numpy(int), strict=True)):
        j = i + max(n, 1)
        adverse = entry[k] - low[i:j].min() if side[k] > 0 else (high[i:j] + spread[i:j]).max() - entry[k]
        if trades["reason"].iloc[k] == "stop":                                # the rest of the exit bar happened without us
            adverse = -side[k] * (trades["exit"].iloc[k] - entry[k])
        worst[k] = max(0.0, float(adverse)) / stop[k] * risk
    group = GROUPS[bars.dataset]
    return pd.DataFrame({"symbol": bars.spec["symbol"], "group": group, "side": side.astype(int), "entry_ts": trades["entry_ts"].to_numpy(),
                         "exit_ts": trades["exit_ts"].to_numpy(), "entry": entry, "exit": trades["exit"].to_numpy(float), "exposure": size,
                         "stop": entry - side * stop, "net": net, "worst": worst, "costs": gross - net})


def ambiguous_share(bars: Bars, trades: pd.DataFrame, target_r: float) -> float:
    """Share of trades whose exit bar touches both the stop and the target: the simulator always counts the stop."""
    if not len(trades) or target_r <= 0:
        return 0.0
    f = bars.frame
    k = np.searchsorted(f.index.to_numpy(), trades["exit_ts"].to_numpy("datetime64[ns]"))
    side, entry, stop = (trades[c].to_numpy(float) for c in ("side", "entry", "stop"))
    hi, lo, sp = f["high"].to_numpy()[k], f["low"].to_numpy()[k], f["spread"].to_numpy()[k]
    best = np.where(side > 0, hi - entry, entry - lo - sp)
    worst = np.where(side > 0, entry - lo, hi + sp - entry)
    return float(((best >= target_r * stop) & (worst >= stop)).mean())


def measure(ctx: Ctx, bars: Bars, params: dict, seed: int) -> tuple[dict, pd.Series, pd.DataFrame]:
    frontier.FAMILIES["orb_news"] = orb_news                                   # runtime registration: no Frontier file changes
    d = frontier.measure_detail(ctx, bars, "orb_news", params, seed)
    body, trades = d["body"], d["trades"]
    r = trades["r"].to_numpy(float)
    body["trade_stats"] = {"avg_win_r": round(float(r[r > 0].mean()), 4) if (r > 0).any() else 0.0, "avg_loss_r": round(float(r[r < 0].mean()), 4) if (r < 0).any() else 0.0,
                           "ambiguous_exit_share": round(ambiguous_share(bars, trades, params["target_r"]), 4)}
    a = audit(positions(bars, trades), bars.calendar) if len(trades) else {"verdict": "INSUFFISANT", "vetoes": [], "reason": "aucun trade", "measures": {}}
    body["extreme_risk"] = a
    return body, d["daily"]["stressed"], trades


def _work(job: tuple[str, dict]) -> tuple[str, dict]:
    tid, params = job
    bars = _STATE["bars"]
    body, daily, trades = measure(_STATE["ctx"], bars, params, int(tid[:8], 16))
    target = RESULTS / bars.dataset
    target.mkdir(parents=True, exist_ok=True)
    daily.to_frame("ret").to_parquet(target / f"{tid}.daily.parquet")
    trades.to_parquet(target / f"{tid}.trades.parquet")
    return tid, {**body, "daily_sha256": frontier.series_hash(daily)}


def prepare(dataset: str) -> tuple[Ctx, Bars]:
    bars = load(dataset, "dev")
    ctx = Ctx(bars.frame, bars.spec["timezone"], base_minutes=bars.spec.get("base_minutes", 1))
    _STATE.update(bars=bars, ctx=ctx, tz=bars.spec["timezone"])
    return ctx, bars


def code_hash() -> str:
    import hashlib
    h = hashlib.sha256(frontier.code_hash().encode())
    for path in (*sorted(Path(__file__).resolve().parent.glob("*.py")), Path(audit.__code__.co_filename), CALENDAR):
        h.update(path.name.encode() + b"\0" + path.read_bytes() + b"\0")
    return h.hexdigest()[:16]


def run(path: Path, workers: int = 4, registry: Registry | None = None) -> int:
    """Every configuration of a COMMITTED hypothesis file, on DEV only, once each."""
    hyp = frontier.committed_hypothesis(path)
    reg, dataset, label, code = registry or Registry(REGISTRY_PATH), hyp["dataset"], hyp["label"], code_hash()
    frontier.check_same_hypothesis(reg, label, dataset, hyp)
    known = {canonical(t["params"]): t for t in reg.trials(dataset=dataset)}
    configs = configurations(hyp)
    fresh = [c for c in configs if canonical(c) not in known]
    if len(known) + len(fresh) > BUDGET:
        raise frontier.LabError(f"budget ORB dépassé sur {dataset} : {len(known)} faits, {len(fresh)} demandés, plafond {BUDGET}")
    jobs = [(t["trial"], t["params"]) for t in known.values() if t["result"] is None]
    for params in fresh:
        tid = trial_id(label, dataset, "dev", params, "stressed", code)
        reg.append("reserve", {"trial": tid, "family": label, "fn": "orb_news", "dataset": dataset, "role": "dev", "params": params, "scenario": "stressed",
                               "code": code, "hypothesis": hyp["id"], "hypothesis_sha256": hyp["_sha256"], "commit": hyp["_commit"]})
        jobs.append((tid, params))
    if jobs:
        prepare(dataset)
        import multiprocessing
        with ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context("fork")) as pool:
            for tid, body in pool.map(_work, jobs, chunksize=1):
                reg.append("result", {"trial": tid, **body})
    return len(jobs)


def _daily(dataset: str, t: dict) -> pd.Series:
    s = pd.read_parquet(RESULTS / dataset / f"{t['trial']}.daily.parquet")["ret"]
    if frontier.series_hash(s) != t["result"]["daily_sha256"]:
        raise frontier.LabError(f"série journalière de l'essai {t['trial']} modifiée depuis sa mesure : jugement refusé")
    return s


def judge(dataset: str, registry: Registry | None = None) -> dict:
    """Criteria D1–D10. N and the variance of the Sharpe ratios count EVERY trial ever made on this dataset, Frontier included."""
    reg = registry or Registry(REGISTRY_PATH)
    trials = [t for t in reg.trials(dataset=dataset) if t["result"] is not None]
    dailies = {t["trial"]: _daily(dataset, t) for t in trials}
    old = [t for t in Registry(FRONTIER_REGISTRY).trials(dataset=dataset, role="dev") if t["result"] is not None]
    old_sr = [stats.sharpe(frontier._daily(dataset, "dev", t["trial"], t["result"].get("daily_sha256")).to_numpy()) for t in old]
    sr = np.array(old_sr + [stats.sharpe(s.to_numpy()) for s in dailies.values()])
    n, var = len(sr), float(sr.var(ddof=1))
    hyps = {h["label"]: h for h in (json.loads(p.read_text(encoding="utf-8")) for p in sorted((HOME / "hypotheses").glob("*.json"))) if h["dataset"] == dataset}
    crit, rows, families = frontier.CRITERIA, [], {}
    for key in sorted({(t["family"], t["params"]["session"]) for t in trials}):
        members = [t for t in trials if (t["family"], t["params"]["session"]) == key]
        wf = frontier.walk_forward([dailies[t["trial"]] for t in members])
        spec, plist = spec_of(hyps[key[0]]), [t["params"] for t in members]
        families[f"{key[0]} / {key[1]}"] = {"trials": len(members), "walk_forward": wf, "positive": sum(t["result"]["metrics"]["net_pct"] > 0 for t in members)}
        for t in members:
            r, m, x = t["result"], t["result"]["metrics"], dailies[t["trial"]].to_numpy()
            near = neighbours(t["params"], plist, spec)
            good = [k for k in near if members[k]["result"]["metrics"]["net_pct"] > 0 and members[k]["result"]["metrics"]["t_nw"] >= crit["plateau_t"]]
            dsr, dsr_2a = stats.deflated_sharpe(x, var, n), stats.deflated_sharpe(x, 1.0 / len(x), n)
            risk = r["extreme_risk"]
            checks = {
                "D1": m["trades"] >= crit["min_trades"], "D2": m["t_nw"] >= crit["min_t"] and dsr >= crit["min_dsr"],
                "D3": m["years_positive"] / max(m["years"], 1) >= crit["min_years_frac"] and m["first_half_pct"] > 0 and m["second_half_pct"] > 0,
                "D4": r["placebo_pct"] >= crit["min_placebo_pct"] and r["total_r"] > r["drift_r"],
                "D5": bool(near) and len(good) / len(near) >= crit["min_plateau"], "D6": wf["net_pct"] > 0 and wf["t_nw"] >= crit["wf_t"],
                "D7": r["severe"]["net_pct"] > 0, "D8": m["max_dd_pct"] <= crit["max_dd_pct"] and m["worst_day_pct"] >= crit["worst_day_pct"],
                "D9": risk["verdict"] != "INSUFFISANT" and not {"X1", "X2"} & set(risk["vetoes"]), "D10": risk["verdict"] == "SANS VETO"}
            rows.append({"trial": t["trial"], "family": t["family"], "params": t["params"], "checks": checks, "candidate": all(checks.values()), "dsr": round(dsr, 4),
                         "dsr_2a_exploratory": round(dsr_2a, 4), "plateau": f"{len(good)}/{len(near)}", "metrics": m, "nominal": r["nominal"], "severe": r["severe"],
                         "placebo_pct": r["placebo_pct"], "trade_stats": r["trade_stats"], "extreme_risk": {"verdict": risk["verdict"], "vetoes": risk["vetoes"]}})
    rows.sort(key=lambda x: -x["metrics"]["t_nw"])
    return {"dataset": dataset, "role": "dev", "n_trials_counted": n, "orb_trials": len(trials), "frontier_trials": len(old),
            "expected_max_sharpe_ann": round(stats.expected_max_sharpe(var, n) * math.sqrt(stats.TRADING_DAYS), 3), "families": families,
            "candidates": [x["trial"] for x in rows if x["candidate"]], "rows": rows}


# ---------------------------------------------------------------- execution stress (protocol EXP-0018, section 3)
def execution_stress(ctx: Ctx, bars: Bars, params: dict, seed: int = 20261216) -> dict:
    """Net result and drawdown of one configuration under degraded execution, at the normalised size."""
    intents, spec = orb_news(ctx, **params), bars.spec
    base = Costs.from_spec(spec, "stressed")
    price = float(bars.frame["close"].median())
    rng = np.random.default_rng(seed)
    days = bars.calendar
    dark = days[rng.random(len(days)) < 0.10]
    cases = {
        "référence stressée": (intents, base),
        "spread × 5": (intents, Costs(base.spread_mult * 5, base.slippage, base.commission, base.swap_long, base.swap_short, base.swap_mult)),
        "glissement × 10": (intents, Costs(base.spread_mult, max(base.slippage, price * 2e-5) * 10, base.commission, base.swap_long, base.swap_short, base.swap_mult)),
        "entrée retardée de 5 min": (intents.assign(t_decision=intents["t_decision"] + pd.Timedelta(minutes=5)), base),
        "panne de données, 10 % des jours": (intents[~intents["t_decision"].dt.normalize().isin(dark)], base),
        "déconnexion : sortie 24 h plus tard": (intents.assign(t_expiry=intents["t_expiry"] + pd.Timedelta(hours=24)), base)}
    out = {}
    for name, (it, costs) in cases.items():
        daily = stats.daily_returns(simulate_trades(bars.frame, it, costs), bars.calendar, frontier.RISK_FRAC)
        out[name] = {"net_pct": round(float(daily.sum()) * 100, 2), "max_dd_pct": round(stats.max_drawdown(daily) * 100, 2)}
    daily = stats.daily_returns(_late_stops(bars, simulate_trades(bars.frame, intents, base), 60), bars.calendar, frontier.RISK_FRAC)
    out["stop exécuté 60 min trop tard"] = {"net_pct": round(float(daily.sum()) * 100, 2), "max_dd_pct": round(stats.max_drawdown(daily) * 100, 2)}
    for v in out.values():
        v["veto"] = v["max_dd_pct"] > 25.0
    return out


def _late_stops(bars: Bars, trades: pd.DataFrame, minutes: int) -> pd.DataFrame:
    """Every stopped trade closes `minutes` later, at the open found then: the stop order failed and a human closed."""
    ts, opens = bars.frame.index.to_numpy(), bars.frame["open"].to_numpy()
    out = trades.copy()
    hit = (out["reason"] == "stop").to_numpy()
    k = np.minimum(np.searchsorted(ts, out["exit_ts"].to_numpy("datetime64[ns]") + np.timedelta64(minutes, "m")), len(ts) - 1)
    late = (opens[k] - out["exit"].to_numpy(float)) * out["side"].to_numpy(float) / out["stop"].to_numpy(float)
    out["r"] = out["r"].to_numpy(float) + np.where(hit, late, 0.0)
    return out
