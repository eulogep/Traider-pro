"""Frontier lab (quant/src/ai_trader_optimizer/frontier): simulators, statistics, chained registry, sealed periods,
absence of look-ahead. Synthetic data only: no test reads a real market file, the mission registry or the network."""

from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from ai_trader_optimizer.frontier import data, lab, stats
from ai_trader_optimizer.frontier.registry import Registry, RegistryError, trial_id
from ai_trader_optimizer.frontier.sim import Costs, _nights, simulate_positions, simulate_trades
from ai_trader_optimizer.frontier.strategies import FAMILIES, Ctx, grid

PARAMS = {
    "orb": {"open_min": 540, "range_min": 30, "bar_min": 5, "stop_mode": "range", "target_r": 1.0, "exit_min": 860},
    "sweep": {"ref": "ny_late_3", "trig_start": 0, "trig_end": 540, "bar_min": 15, "mode": "immediate", "stop_k": 0.25, "target_r": 0.0, "exit_min": 600},
    "imom": {"ref_min": -1, "sig_min": 960, "entry_min": 1110, "exit_min": 1170, "direction": 1, "threshold": 0.0, "stop_k": 0.5},
    "tod": {"window": [0, 540], "side": 1, "stop_k": 1.0},
    "noise": {"open_min": 930, "exit_min": 1320, "step_min": 30, "lookback": 5, "band": 1.0, "stop_k": 0.5},
    "meanrev": {"bar_min": 60, "kind": "rsi2", "level": 10.0, "trend": 0, "max_bars": 12, "stop_k": 0.5},
    "noise2": {"open_min": 930, "exit_min": 1320, "step_min": 30, "lookback": 5, "band": 1.0, "stop_k": 1.0},
}


def synthetic(days: int = 45, seed: int = 7, start: str = "2024-01-08") -> pd.DataFrame:
    """M1 bid bars on a server clock, Monday to Friday, 01:00 to 23:54, driftless random walk around 2000."""
    rng = np.random.default_rng(seed)
    stamps = [pd.date_range(d + pd.Timedelta(hours=1), d + pd.Timedelta(hours=23, minutes=54), freq="1min")
              for d in pd.bdate_range(start, periods=days)]
    idx = stamps[0].append(stamps[1:])
    close = 2000.0 + np.cumsum(rng.normal(0.0, 0.25, len(idx)))
    open_ = np.r_[2000.0, close[:-1]]
    high = np.maximum(open_, close) + rng.random(len(idx)) * 0.2
    low = np.minimum(open_, close) - rng.random(len(idx)) * 0.2
    return pd.DataFrame({"open": open_, "high": high, "low": low, "close": close, "spread": 0.08, "tickvol": 10.0}, index=pd.DatetimeIndex(idx, name="ts"))


def bars_of(rows: list[tuple], spread: float = 0.1) -> pd.DataFrame:
    idx = pd.date_range("2024-01-08 10:00", periods=len(rows), freq="1min")
    return pd.DataFrame(rows, columns=["open", "high", "low", "close"], index=idx).assign(spread=spread, tickvol=1.0)


def intent(t: str, side: int, stop: float, target: float, expiry: str) -> pd.DataFrame:
    return pd.DataFrame({"t_decision": [pd.Timestamp(t)], "side": [side], "stop": [stop], "target": [target], "t_expiry": [pd.Timestamp(expiry)]})


# ---------------------------------------------------------------- statistics
def test_normal_quantiles_and_hac_t():
    assert abs(stats.norm_ppf(0.975) - 1.959964) < 1e-5 and abs(stats.norm_ppf(0.5)) < 1e-9
    assert abs(stats.norm_cdf(stats.norm_ppf(0.123)) - 0.123) < 1e-8
    x = np.random.default_rng(1).normal(0.001, 0.01, 2000)
    plain = x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))
    assert abs(stats.nw_tstat(x, lags=0) - plain) < 0.01 * abs(plain) + 0.01
    trending = np.repeat(np.random.default_rng(2).normal(0.001, 0.01, 200), 10)  # strong autocorrelation
    assert abs(stats.nw_tstat(trending)) < abs(stats.nw_tstat(trending, lags=0))  # HAC widens the error, as it must


def test_deflated_sharpe_falls_as_trials_accumulate_and_reality_check_separates_luck_from_edge():
    rng = np.random.default_rng(3)
    x = rng.normal(0.0008, 0.01, 1250)
    few, many = stats.deflated_sharpe(x, 0.002, 2), stats.deflated_sharpe(x, 0.002, 500)
    assert 0.0 <= many < few <= 1.0
    assert stats.expected_max_sharpe(0.002, 500) > stats.expected_max_sharpe(0.002, 10) > 0 == stats.expected_max_sharpe(0.002, 1)
    noise = rng.normal(0.0, 0.01, (1000, 40))
    assert stats.reality_check(noise, n_boot=300) > 0.10           # the best of 40 lucky draws is not a discovery
    noise[:, 0] += 0.002
    assert stats.reality_check(noise, n_boot=300) < 0.05           # a real edge of that size is one
    idx = stats.stationary_bootstrap_indices(50, 20, 5.0, rng)
    assert idx.shape == (20, 50) and idx.min() >= 0 and idx.max() < 50


def test_metrics_report_losses_as_losses():
    cal = pd.bdate_range("2024-01-01", periods=10)
    trades = pd.DataFrame({"exit_ts": [cal[1] + pd.Timedelta(hours=3), cal[5]], "r": [-1.0, 0.5], "reason": ["stop", "time"]})
    daily = stats.daily_returns(trades, cal, 0.005)
    m = stats.metrics(daily, trades)
    assert m["net_pct"] == -0.25 and m["max_dd_pct"] == 0.5 and m["trades"] == 2 and m["profit_factor"] == 0.5 and m["win_rate"] == 0.5


# ---------------------------------------------------------------- registry
def test_registry_is_append_only_and_a_result_is_never_rewritten(tmp_path):
    reg = Registry(tmp_path / "trials.jsonl")
    tid = trial_id("orb", "D", "dev", {"a": 1}, "stressed", "c0de")
    assert tid == trial_id("orb", "D", "dev", {"a": 1}, "stressed", "c0de") != trial_id("orb", "D", "dev", {"a": 2}, "stressed", "c0de")
    with pytest.raises(RegistryError, match="réservé"):
        reg.append("result", {"trial": tid, "metrics": {}})
    reg.append("reserve", {"trial": tid, "family": "orb", "dataset": "D", "role": "dev", "params": {"a": 1}})
    reg.append("result", {"trial": tid, "metrics": {"net_pct": -3.2}})
    with pytest.raises(RegistryError, match="jamais réécrit"):
        reg.append("result", {"trial": tid, "metrics": {"net_pct": 9.9}})
    assert reg.result(tid)["metrics"]["net_pct"] == -3.2 and len(reg.entries()) == 2
    lines = reg.path.read_text(encoding="utf-8").splitlines()
    reg.path.write_text(lines[0] + "\n" + lines[1].replace("-3.2", "3.2") + "\n", encoding="utf-8")   # a loss turned into a gain
    with pytest.raises(RegistryError, match="chaîne"):
        reg.entries()
    reg.path.write_text(lines[1] + "\n", encoding="utf-8")                                               # a line removed
    with pytest.raises(RegistryError, match="chaîne"):
        reg.entries()


# ---------------------------------------------------------------- trade simulator
def test_long_trade_pays_the_spread_and_the_stop_wins_over_the_target_in_the_same_bar():
    bars = bars_of([(100, 100.2, 99.9, 100.1), (100.1, 100.4, 100.0, 100.3), (100.3, 102.0, 98.0, 100.0), (100, 100, 100, 100)])
    t = simulate_trades(bars, intent("2024-01-08 10:00", 1, 1.0, 1.0, "2024-01-08 10:03"), Costs())
    assert len(t) == 1 and t.iloc[0]["entry"] == pytest.approx(100.1)            # ask = bid open + spread
    assert t.iloc[0]["reason"] == "stop" and t.iloc[0]["r"] == pytest.approx(-1.0)   # bar 3 touches both: the stop is taken
    only_target = bars_of([(100, 100.2, 99.9, 100.1), (100.1, 101.2, 100.0, 101.0), (101, 101, 101, 101)])
    t = simulate_trades(only_target, intent("2024-01-08 10:00", 1, 1.0, 1.0, "2024-01-08 10:02"), Costs())
    assert t.iloc[0]["reason"] == "target" and t.iloc[0]["r"] == pytest.approx(1.0)


def test_gap_through_the_stop_fills_at_the_open_and_time_exit_is_at_the_next_open():
    bars = bars_of([(100, 100.1, 99.95, 100.0), (97.0, 97.5, 96.5, 97.2), (97, 97, 97, 97)])
    t = simulate_trades(bars, intent("2024-01-08 10:00", 1, 1.0, 5.0, "2024-01-08 10:02"), Costs())
    assert t.iloc[0]["reason"] == "stop" and t.iloc[0]["exit"] == pytest.approx(97.0) and t.iloc[0]["r"] == pytest.approx(-3.1)  # worse than -1R
    flat = bars_of([(100, 100.2, 99.9, 100.1), (100.1, 100.3, 100.0, 100.2), (100.4, 100.5, 100.3, 100.4)])
    t = simulate_trades(flat, intent("2024-01-08 10:00", 1, 2.0, 2.0, "2024-01-08 10:02"), Costs())
    assert t.iloc[0]["reason"] == "time" and t.iloc[0]["exit"] == pytest.approx(100.4) and t.iloc[0]["r"] == pytest.approx(0.15)


def test_short_trade_buys_back_at_the_ask():
    bars = bars_of([(100, 100.1, 99.9, 100.0), (100.0, 100.95, 99.5, 99.6), (99.6, 99.7, 99.5, 99.6)])
    t = simulate_trades(bars, intent("2024-01-08 10:00", -1, 1.0, 5.0, "2024-01-08 10:02"), Costs())
    assert t.iloc[0]["entry"] == pytest.approx(100.0) and t.iloc[0]["reason"] == "stop"     # bid high 100.95 + spread 0.1 reaches 101.0
    wide = simulate_trades(bars, intent("2024-01-08 10:00", -1, 1.0, 5.0, "2024-01-08 10:02"), Costs(spread_mult=0.0))
    assert wide.iloc[0]["reason"] == "time" and wide.iloc[0]["r"] == pytest.approx(0.4)   # without the spread the stop is not reached


def test_costs_only_ever_reduce_a_result_and_overlapping_or_stale_intents_are_refused():
    bars = synthetic(days=6)
    ctx = Ctx(bars, "Europe/Athens")
    intents = FAMILIES["tod"](ctx, window=[540, 860], side=1, stop_k=1.0)
    assert len(intents) == 0                                                    # no ATR yet: 14 finished days are needed
    bars = synthetic(days=40)
    intents = FAMILIES["tod"](Ctx(bars, "Europe/Athens"), window=[540, 860], side=1, stop_k=1.0)
    nominal = simulate_trades(bars, intents, Costs())["r"].sum()
    stressed = simulate_trades(bars, intents, Costs(spread_mult=2.5, slippage=0.05))["r"].sum()
    severe = simulate_trades(bars, intents, Costs(spread_mult=4.0, slippage=0.30, commission=0.02))["r"].sum()
    assert severe < stressed < nominal
    twice = pd.concat([intents, intents.assign(t_decision=intents["t_decision"] + pd.Timedelta(minutes=10))], ignore_index=True)
    assert len(simulate_trades(bars, twice, Costs())) == len(simulate_trades(bars, intents, Costs()))       # one position at a time
    saturday = intent("2024-01-13 12:00", 1, 1.0, 1.0, "2024-01-15 12:00")
    assert len(simulate_trades(bars, saturday, Costs())) == 0                                               # closed market: no entry two days later


def test_swap_counts_every_midnight_and_three_for_wednesday():
    night = lambda a, b: _nights(np.datetime64(a), np.datetime64(b))  # noqa: E731
    assert night("2024-01-08T10:00", "2024-01-08T22:00") == 0
    assert night("2024-01-08T10:00", "2024-01-09T02:00") == 1          # Monday night
    assert night("2024-01-10T10:00", "2024-01-11T02:00") == 3          # Wednesday night counts three
    assert night("2024-01-08T10:00", "2024-01-12T02:00") == 6
    bars = synthetic(days=5)
    hold = intent("2024-01-08 10:00", 1, 50.0, 0.0, "2024-01-09 10:00")
    free = simulate_trades(bars, hold, Costs())["r"].iloc[0]
    paid = simulate_trades(bars, hold, Costs(swap_long=0.0001))["r"].iloc[0]
    assert paid == pytest.approx(free - 0.0001 * simulate_trades(bars, hold, Costs())["entry"].iloc[0] / 50.0)


def test_position_simulator_applies_a_decision_to_the_next_bar_only():
    close = pd.Series([100.0, 110.0, 99.0, 99.0], index=pd.bdate_range("2024-01-01", periods=4))
    pos = pd.Series([1.0, 0.0, 0.0, 0.0], index=close.index)       # long decided at the first close, flat at the second
    r = simulate_positions(close, pos, cost_per_turn=0.001)
    assert r.iloc[0] == 0.0 and r.iloc[1] == pytest.approx(0.10 - 0.001) and r.iloc[2] == pytest.approx(-0.001) and r.iloc[3] == 0.0


# ---------------------------------------------------------------- no look-ahead
@pytest.mark.parametrize("family", sorted(FAMILIES))
def test_no_family_can_see_the_future(family):
    """Decisions taken up to a date must be identical whether or not the later bars exist."""
    full = synthetic(days=45)
    cut = full.index[int(len(full) * 0.7)]
    a = FAMILIES[family](Ctx(full, "Europe/Athens"), **PARAMS[family])
    b = FAMILIES[family](Ctx(full[full.index < cut], "Europe/Athens"), **PARAMS[family])
    assert len(a) > 5, "the synthetic sample must produce intents, or the test proves nothing"
    past = a[a["t_decision"] < cut - pd.Timedelta(days=1)].reset_index(drop=True)
    same = b[b["t_decision"] < cut - pd.Timedelta(days=1)].reset_index(drop=True)
    assert len(past) > 0
    pd.testing.assert_frame_equal(past[["t_decision", "side", "stop", "target"]], same[["t_decision", "side", "stop", "target"]])
    settled = past["t_expiry"] < cut - pd.Timedelta(days=1)
    pd.testing.assert_series_equal(past.loc[settled, "t_expiry"], same.loc[settled, "t_expiry"])


def test_an_open_ended_intent_is_a_trade_only_if_its_stop_or_target_is_hit_before_the_data_ends():
    bars = bars_of([(100, 100.2, 99.9, 100.1), (100.1, 100.3, 98.5, 98.6), (98.6, 98.7, 98.5, 98.6)])
    stopped = simulate_trades(bars, intent("2024-01-08 10:00", 1, 1.0, 5.0, "2024-01-09 10:00"), Costs())
    assert len(stopped) == 1 and stopped.iloc[0]["reason"] == "stop"
    assert len(simulate_trades(bars, intent("2024-01-08 10:00", 1, 9.0, 9.0, "2024-01-09 10:00"), Costs())) == 0   # unresolved: not a trade


def test_a_round_the_clock_market_has_no_look_ahead_on_the_day_new_york_changes_its_clock():
    """On 2021-11-07 New York repeats an hour: session minutes must keep increasing, and decisions must not move."""
    rng = np.random.default_rng(11)
    idx = pd.date_range("2021-10-10", "2021-11-20", freq="5min", inclusive="left")
    close = 60_000.0 + np.cumsum(rng.normal(0.0, 40.0, len(idx)))
    open_ = np.r_[60_000.0, close[:-1]]
    full = pd.DataFrame({"open": open_, "high": np.maximum(open_, close) + 20.0, "low": np.minimum(open_, close) - 20.0, "close": close,
                         "spread": 6.0, "tickvol": 1.0}, index=pd.DatetimeIndex(idx, name="ts"))
    ctx = Ctx(full, "UTC", base_minutes=5)
    lengths = pd.Series(ctx.day_end - ctx.day_start, index=pd.DatetimeIndex(ctx.days))
    assert lengths[pd.Timestamp("2021-11-07")] == 300 and lengths[pd.Timestamp("2021-11-04")] == 288   # a 25-hour session, counted as such
    cut = pd.Timestamp("2021-11-07 12:00")
    for family in ("imom", "noise", "noise2", "sweep", "orb"):
        a = FAMILIES[family](ctx, **PARAMS[family])
        b = FAMILIES[family](Ctx(full[full.index < cut], "UTC", base_minutes=5), **PARAMS[family])
        past, same = (x[x["t_decision"] < cut - pd.Timedelta(hours=2)].reset_index(drop=True) for x in (a, b))
        assert len(past) > 3, family
        pd.testing.assert_frame_equal(past[["t_decision", "side", "stop", "target"]], same[["t_decision", "side", "stop", "target"]])
    for family in ("orb", "sweep"):   # a decision is stamped at the close of the 5-minute bar it used, never before
        t = FAMILIES[family](ctx, **PARAMS[family])["t_decision"]
        assert (t.dt.minute % 5 == 0).all() and (t.dt.second == 0).all()


def test_the_faithful_noise_band_holds_a_run_of_signals_as_one_trade_and_leaves_when_the_signal_changes():
    bars = synthetic(days=40)
    intents = FAMILIES["noise2"](Ctx(bars, "Europe/Athens"), **PARAMS["noise2"])
    assert len(intents) > 10 and set(intents["side"]) <= {1, -1}
    held = intents["t_expiry"] - intents["t_decision"]
    assert (held >= pd.Timedelta(minutes=30)).all() and (held <= pd.Timedelta(minutes=360)).all()   # between one step and the whole window
    assert ((held / pd.Timedelta(minutes=30)) % 1 == 0).all()                                       # entries and exits only on the 30-minute marks
    same_day = intents.assign(day=intents["t_decision"].dt.normalize()).sort_values("t_decision")
    for _, g in same_day.groupby("day"):                                                            # trades of a day never overlap
        assert (g["t_decision"].iloc[1:].to_numpy() >= g["t_expiry"].iloc[:-1].to_numpy()).all()


def test_sessions_follow_new_york_time_across_a_clock_change_mismatch():
    """In the weeks when the US has changed clocks and Europe has not, the 18:00 New York reopening is 00:00 on the server."""
    idx = pd.DatetimeIndex(["2024-03-08 01:00", "2024-03-12 00:00", "2024-04-02 01:00"])
    bars = pd.DataFrame({"open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0, "spread": 0.0, "tickvol": 1.0}, index=idx)
    assert list(Ctx(bars, "Europe/Athens").sess_min) == [0, 0, 0]


# ---------------------------------------------------------------- data, sealed periods, end to end
def _export(path: Path, bars: pd.DataFrame) -> None:
    out = pd.DataFrame({"<DATE>": bars.index.strftime("%Y.%m.%d"), "<TIME>": bars.index.strftime("%H:%M:%S"), "<OPEN>": bars["open"].round(2),
                        "<HIGH>": bars["high"].round(2) + 0.01, "<LOW>": bars["low"].round(2) - 0.01, "<CLOSE>": bars["close"].round(2),
                        "<TICKVOL>": 10, "<VOL>": 0, "<SPREAD>": 8})
    out.to_csv(path, sep="\t", index=False)


@pytest.fixture()
def lab_env(tmp_path, monkeypatch):
    spec = {"T": {"symbol": "T", "format": "mt5_export", "timezone": "Europe/Athens", "point": 0.01,
                  "splits": {"dev": ["2024-01-01", "2024-12-31"], "sel": ["2023-01-01", "2023-12-31"]}, "sealed": ["sel"],
                  "costs": {s: {"spread_mult": m, "slippage": 0.0, "commission": 0.0} for s, m in (("nominal", 1.0), ("stressed", 2.5), ("severe", 4.0))}}}
    (tmp_path / "datasets.json").write_text(json.dumps(spec), encoding="utf-8")
    monkeypatch.setattr(data, "SPEC_PATH", tmp_path / "datasets.json")
    monkeypatch.setenv("ATO_FRONTIER_DIR", str(tmp_path / "lab"))
    _export(tmp_path / "y2024.csv", synthetic(days=60, start="2024-01-08"))
    _export(tmp_path / "y2023.csv", synthetic(days=30, seed=9, start="2023-03-06"))
    data.ingest("T", [tmp_path / "y2024.csv", tmp_path / "y2023.csv"])
    return tmp_path


def test_ingest_validates_and_a_sealed_period_needs_a_frozen_candidate(lab_env):
    reg = Registry(lab_env / "trials.jsonl")
    manifest = json.loads((lab_env / "lab" / "clean" / "T" / "manifest.json").read_text(encoding="utf-8"))
    assert set(manifest["years"]) == {"2023", "2024"} and manifest["years"]["2024"]["rows"] > 80_000
    dev = data.load("T", "dev", registry=reg)
    assert dev.frame.index.min().year == 2024 and dev.frame["spread"].iloc[0] == pytest.approx(0.08)
    with pytest.raises(data.DataError, match="scellée"):
        data.load("T", "sel", registry=reg)
    with pytest.raises(RegistryError, match="gelé AVANT"):
        reg.append("unseal", {"dataset": "T", "role": "sel", "candidate": "C1"})         # nothing opens before a freeze
    with pytest.raises(RegistryError, match="gel incomplet"):
        reg.append("freeze", {"candidate": "C1", "family": "tod", "params": {}})          # a freeze that fixes nothing is refused
    frozen = {"dataset": "T", "family": "tod", "fn": "tod", "params": {"window": [0, 540], "side": 1, "stop_k": 1.0}, "code": "c0de", "source_trial": "t"}
    reg.append("freeze", {"candidate": "C1", **frozen})
    with pytest.raises(data.DataError, match="scellée"):
        data.load("T", "sel", candidate="C1", registry=reg)                              # frozen, not opened yet
    reg.append("unseal", {"dataset": "T", "role": "sel", "candidate": "C1"})
    assert len(data.load("T", "sel", candidate="C1", registry=reg).frame) > 30_000
    with pytest.raises(data.DataError, match="scellée"):
        data.load("T", "sel", candidate="C2", registry=reg)                              # opened for C1 only
    with pytest.raises(RegistryError, match="un seul passage"):
        reg.append("unseal", {"dataset": "T", "role": "sel", "candidate": "C1"})
    with pytest.raises(RegistryError, match="déjà gelé"):
        reg.append("freeze", {"candidate": "C1", **frozen})
    for c in ("C2", "C3", "C4"):
        reg.append("freeze", {"candidate": c, **frozen})
    with pytest.raises(RegistryError, match="pas été gelé pour ce jeu"):
        reg.append("unseal", {"dataset": "U", "role": "sel", "candidate": "C2"})
    reg.append("unseal", {"dataset": "T", "role": "sel", "candidate": "C2"})
    reg.append("unseal", {"dataset": "T", "role": "sel", "candidate": "C3"})
    with pytest.raises(RegistryError, match="au plus 3"):
        reg.append("unseal", {"dataset": "T", "role": "sel", "candidate": "C4"})         # the fourth candidate of the mission is refused
    _export(lab_env / "other.csv", synthetic(days=60, seed=99, start="2024-01-08"))
    with pytest.raises(data.DataError, match="ne se remplace pas"):
        data.ingest("T", [lab_env / "other.csv"])
    stray = pd.concat([synthetic(days=1, start="2022-12-30").tail(1), synthetic(days=30, seed=5, start="2022-01-10").iloc[:0]])
    _export(lab_env / "edge.csv", pd.concat([stray, synthetic(days=2, seed=4, start="2025-01-06")]))
    data.ingest("T", [lab_env / "edge.csv"])
    years = json.loads((lab_env / "lab" / "clean" / "T" / "manifest.json").read_text(encoding="utf-8"))["years"]
    assert "2022" not in years and "2025" in years      # one stray bar of another year is dropped: it would be a one-bar "day"
    broken = synthetic(days=3)
    broken.iloc[5, broken.columns.get_loc("high")] = broken["low"].iloc[5] - 1.0
    with pytest.raises(data.DataError, match="incohérentes"):
        data.validate(broken)


def test_a_hypothesis_must_be_committed_and_the_whole_chain_runs_on_a_driftless_walk(lab_env):
    hyp_dir = lab_env / "hypotheses"
    hyp_dir.mkdir()
    hyp = {"id": "FH-T", "family": "tod", "dataset": "T", "label": "tod_test", "grid": {"window": [[0, 540], [540, 860]], "side": [1, -1], "stop_k": [1.0]}}
    path = hyp_dir / "FH-T.json"
    path.write_text(json.dumps(hyp), encoding="utf-8")
    reg = Registry(lab_env / "trials.jsonl")
    with pytest.raises(lab.LabError, match="commité"):
        lab.run_hypothesis(path, registry=reg)
    git = lambda *a: subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", *a], cwd=hyp_dir, check=True, capture_output=True)  # noqa: E731
    git("init", "-q")
    git("add", "FH-T.json")
    git("commit", "-q", "-m", "hypothèse")
    done = lab.run_hypothesis(path, registry=reg)
    assert len(done) == 4 and len(reg.entries()) == 8                       # four reservations, four results
    again = lab.run_hypothesis(path, registry=reg)
    assert len(again) == 4 and len(reg.entries()) == 8                      # nothing is measured twice
    assert all(len(t["result"]["daily_sha256"]) == 64 for t in again)
    with pytest.raises(RegistryError, match="déjà réservé"):
        reg.append("reserve", {"trial": "another-id", "family": "tod_test", "dataset": "T", "role": "dev", "params": again[0]["params"]})   # N cannot be inflated
    with pytest.raises(lab.LabError, match="que sur DEV"):
        lab.run_hypothesis(path, role="sel", registry=reg)                   # a grid never runs on a sealed period
    with pytest.raises(lab.LabError, match="ne passe pas"):
        lab.freeze_candidate(again[0]["trial"], "C9", registry=reg, hypotheses_dir=lab_env / "none")   # only a candidate can be frozen
    with pytest.raises(lab.LabError, match="non gelé"):
        lab.run_candidate("C9", "sel", registry=reg)
    path.write_text(json.dumps({**hyp, "grid": {**hyp["grid"], "stop_k": [9.0]}}), encoding="utf-8")
    with pytest.raises(lab.LabError, match="commité"):
        lab.run_hypothesis(path, registry=reg)                              # edited after the fact: refused
    ev = lab.evaluate("T", registry=reg, hypotheses_dir=lab_env / "none")
    assert ev["trials"] == 4 and ev["candidates"] == []                     # a driftless random walk has no candidate
    assert all(not x["candidate"] and x["severe_pct"] <= x["net_pct"] <= x["nominal_pct"] for x in ev["rows"])
    assert "Aucun de ces chiffres" in lab.report_markdown(ev)
    git("add", "FH-T.json")
    git("commit", "-q", "-m", "grille modifiée après coup")
    with pytest.raises(lab.LabError, match="a changé depuis ses premiers essais"):
        lab.run_hypothesis(path, registry=reg)                              # even committed, an edited grid needs a new label
    stored = lab.results_dir("T", "dev") / f"{again[0]['trial']}.parquet"
    (pd.read_parquet(stored) + 0.001).to_parquet(stored)                    # a stored series nudged upwards
    with pytest.raises(lab.LabError, match="modifiée depuis sa mesure"):
        lab.evaluate("T", registry=reg, hypotheses_dir=lab_env / "none")


def test_a_portfolio_applies_one_setting_to_every_asset_and_averages_the_assets_that_trade(lab_env):
    from ai_trader_optimizer.frontier import portfolio
    reg = Registry(lab_env / "trials.jsonl")
    bars = data.load("T", "dev", registry=reg)
    ctx = Ctx(bars.frame, "Europe/Athens")
    one = {**lab.measure_detail(ctx, bars, "tod", {"window": [540, 860], "side": 1, "stop_k": 1.0}, seed=1), "dataset": "T"}
    half = {**one, "dataset": "U", "daily": {s: d.iloc[: len(d) // 2] for s, d in one["daily"].items()}}   # a second asset with a shorter history
    body, daily = portfolio.combine([one, half])
    first = one["daily"]["stressed"]
    assert daily.iloc[0] == pytest.approx(first.iloc[0]) and daily.iloc[-1] == pytest.approx(first.iloc[-1])   # mean of identical series, then the only one left
    assert body["total_r"] == pytest.approx(2 * one["body"]["total_r"], abs=1e-3) and set(body["components"]) == {"T", "U"}
    assert body["severe"]["net_pct"] <= body["metrics"]["net_pct"] <= body["nominal"]["net_pct"]


def test_grid_is_the_full_product_and_the_lab_reaches_no_broker():
    assert len(grid({"a": [1, 2, 3], "b": ["x", "y"]})) == 6
    src = "".join(p.read_text(encoding="utf-8") for p in Path(lab.__file__).parent.glob("*.py"))
    for forbidden in ("order_send", "MetaTrader5", "OrderSend", "requests", "urllib", "socket", "http"):
        assert forbidden not in src, forbidden


# ---------------------------------------------------------------- daily panels and position families
def fx_panel(days: int = 1500, drift: float = 0.0, seed: int = 21) -> pd.DataFrame:
    from ai_trader_optimizer.frontier.daily import PAIRS
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2005-01-03", periods=days)
    return pd.DataFrame({p: np.exp(np.cumsum(rng.normal(drift * (1 if n % 2 else -1), 0.006, days))) for n, p in enumerate(PAIRS)}, index=idx)


def test_a_position_family_decides_at_a_fixing_and_is_paid_from_the_next_one_only():
    from ai_trader_optimizer.frontier import daily
    panel = fx_panel()
    w = daily.tsmom(panel, lookback=63, vol_window=60, rebalance=5)
    cut = panel.index[1000]
    pd.testing.assert_frame_equal(w[w.index < cut], daily.tsmom(panel[panel.index < cut], lookback=63, vol_window=60, rebalance=5))   # no look-ahead
    assert (w.iloc[:60] == 0).all().all() and w.abs().max().max() <= 3.0 + 1e-9                       # warm-up is flat, leverage is capped
    assert (w.diff().abs().sum(axis=1) > 0).sum() <= len(w) // 5 + 1                                    # the book only changes on rebalancing fixings
    two = pd.DataFrame({"A": [1.0, 1.1, 1.21, 1.21]}, index=pd.bdate_range("2024-01-01", periods=4))
    r = daily.book_returns(two, pd.DataFrame({"A": [1.0, 1.0, 0.0, 0.0]}, index=two.index), turn_cost=0.001, hold_cost_year=0.0)
    assert r.iloc[0] == 0.0 and r.iloc[1] == pytest.approx(0.10 - 0.001) and r.iloc[2] == pytest.approx(0.10) and r.iloc[3] == pytest.approx(-0.001)
    free = daily.book_returns(panel, w, 0.0, 0.0).sum()
    assert daily.book_returns(panel, w, 0.0003, 0.03).sum() < daily.book_returns(panel, w, 0.0001, 0.01).sum() < free


def test_a_trending_panel_is_found_and_a_driftless_one_is_not(tmp_path):
    from ai_trader_optimizer.frontier import daily
    spec = {"costs": {s: {"turn_bps": m, "hold_pct_year": m} for s, m in (("nominal", 1.0), ("stressed", 1.5), ("severe", 3.0))}}
    params = {"lookback": 126, "vol_window": 60, "rebalance": 21}
    trend, start = fx_panel(drift=0.0006), pd.Timestamp("2006-01-02")
    body, d = daily.measure_positions(trend, start, spec, "tsmom", params, seed=1)
    assert body["metrics"]["t_nw"] > 3 and body["placebo_pct"] >= 99 and body["severe"]["net_pct"] < body["metrics"]["net_pct"] < body["nominal"]["net_pct"]
    assert d.index.min() >= start and body["position_changes"] > 0
    assert body["total_r"] > body["drift_r"] > -50       # half the pairs fall: holding them all long earns little, following each trend does
    flat, _ = daily.measure_positions(fx_panel(seed=5), start, spec, "tsmom", params, seed=1)
    assert flat["metrics"]["t_nw"] < 2.5 and flat["severe"]["net_pct"] < flat["metrics"]["net_pct"]


def test_the_ecb_panel_is_read_into_dollar_pairs_and_its_sealed_periods_are_guarded(tmp_path, monkeypatch):
    import zipfile

    from ai_trader_optimizer.frontier import daily
    idx = pd.bdate_range("2010-01-04", periods=40)
    raw = pd.DataFrame({"Date": idx.strftime("%Y-%m-%d"), "USD": 1.25, "JPY": 150.0, "GBP": 0.80, "AUD": 1.60, "CAD": 1.50, "CHF": 1.00, "NZD": 2.00})
    raw.loc[3, "NZD"] = "N/A"
    with zipfile.ZipFile(tmp_path / "ecb.zip", "w") as z:
        z.writestr("eurofxref-hist.csv", raw.iloc[::-1].to_csv(index=False))     # the real file is newest first
    spec = {"P": {"kind": "panel", "format": "ecb_eurofxref", "splits": {"dev": ["2010-01-04", "2010-01-29"], "sel": ["2010-02-01", "2010-03-31"]}, "sealed": ["sel"]}}
    (tmp_path / "datasets.json").write_text(json.dumps(spec), encoding="utf-8")
    monkeypatch.setattr(data, "SPEC_PATH", tmp_path / "datasets.json")
    monkeypatch.setenv("ATO_FRONTIER_DIR", str(tmp_path / "lab"))
    m = daily.ingest_panel("P", tmp_path / "ecb.zip")
    assert m["rows"] == 39 and m["instruments"][0] == "EURUSD"                    # the incomplete fixing is dropped
    reg = Registry(tmp_path / "trials.jsonl")
    panel, start = daily.load_panel("P", "dev", registry=reg)
    assert panel.index.is_monotonic_increasing and panel.index.max() <= pd.Timestamp("2010-01-29") and start == pd.Timestamp("2010-01-04")
    row = panel.iloc[0]
    assert row["EURUSD"] == 1.25 and row["USDJPY"] == pytest.approx(120.0) and row["GBPUSD"] == pytest.approx(1.5625) and row["USDCHF"] == pytest.approx(0.8)
    with pytest.raises(data.DataError, match="scellée"):
        daily.load_panel("P", "sel", registry=reg)
