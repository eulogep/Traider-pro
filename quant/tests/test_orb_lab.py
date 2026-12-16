"""ORB Lab: local session clocks, entries without look-ahead, mandatory stops, scheduled news, honest counting of trials."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from ai_trader_optimizer.evaluator_v2.extreme_risk import audit
from ai_trader_optimizer.frontier.data import Bars
from ai_trader_optimizer.frontier.sim import Costs, simulate_trades
from ai_trader_optimizer.frontier.strategies import Ctx
from ai_trader_optimizer.orb_lab import lab
from ai_trader_optimizer.orb_lab.strategy import (
    SESSIONS,
    exposed_to_release,
    orb,
    relative_volume,
    releases,
    session_minutes,
)

REF = {"session": "london", "range_min": 15, "entry": "touch", "direction": "both", "stop": "range", "target_r": 2.0, "rvol": 0.0, "trend": 0, "vwap": 0, "vol": 0}


def market(days: int = 120, seed: int = 3, start: str = "2024-01-08") -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    idx = pd.DatetimeIndex(np.concatenate([pd.date_range(d + pd.Timedelta(hours=1), periods=1375, freq="1min").to_numpy() for d in pd.bdate_range(start, periods=days)]), name="ts")
    close = 2000.0 + np.cumsum(rng.normal(0, 0.3, len(idx)))
    open_ = np.r_[2000.0, close[:-1]]
    return pd.DataFrame({"open": open_, "high": np.maximum(open_, close) + 0.1, "low": np.minimum(open_, close) - 0.1, "close": close, "spread": 0.1,
                         "tickvol": rng.integers(5, 50, len(idx)).astype(float)}, index=idx)


@pytest.fixture(scope="module")
def ctx() -> Ctx:
    return Ctx(market(), "Europe/Athens")


def test_sessions_open_at_their_local_hour_all_year(ctx):
    for name, (tz, hour, minute, _) in SESSIONS.items():
        opening = session_minutes(ctx, name)
        for d in range(0, ctx.n_days, 7):
            start = (pd.Timestamp(ctx.days[d]) - pd.Timedelta(hours=6)).tz_localize("America/New_York")
            local = (start + pd.Timedelta(minutes=int(opening[d]))).tz_convert(tz)
            assert (local.hour, local.minute) == (hour, minute)
            assert local.date() == pd.Timestamp(ctx.days[d]).date()
    gap = session_minutes(ctx, "london")
    assert len(set(gap.tolist())) == 2              # March: the US and the UK change clocks on different Sundays


@pytest.mark.parametrize("change", [{}, {"entry": "close5"}, {"entry": "retest"}, {"direction": "candle"}, {"stop": "0.1", "target_r": 0.0}, {"rvol": 1.0}, {"trend": 1}, {"vwap": 1}, {"vol": 1}])
def test_future_bars_never_change_a_past_decision(ctx, change):
    params = {**REF, **change}
    full = orb(ctx, **params)
    assert len(full) > 10
    assert (full["stop"] > 0).all() and (full["t_expiry"] > full["t_decision"]).all()
    cut = full["t_decision"].iloc[len(full) // 2]
    bars = ctx.bars.copy()
    later = bars.index >= cut
    bars.loc[later, ["open", "high", "low", "close"]] += 50.0
    bars.loc[later, "tickvol"] *= 9
    other = orb(Ctx(bars, "Europe/Athens"), **params)
    pd.testing.assert_frame_equal(full[full["t_decision"] <= cut].reset_index(drop=True), other[other["t_decision"] <= cut].reset_index(drop=True))


def test_entry_follows_the_break_of_the_range_and_one_trade_a_day(ctx):
    out = orb(ctx, **REF)
    f = ctx.bars
    for _, t in out.iloc[::9].iterrows():
        signal = f.loc[t["t_decision"] - pd.Timedelta(minutes=1)]
        day = pd.Timestamp(ctx.days[np.searchsorted(ctx.ts[ctx.day_start], np.datetime64(t["t_decision"]), side="right") - 1])
        opening = (day + pd.Timedelta(hours=8)).tz_localize("Europe/London").tz_convert("Europe/Athens").tz_localize(None)
        rng = f.loc[opening:opening + pd.Timedelta(minutes=14)]
        assert len(rng) == 15 and t["t_decision"] > rng.index[-1]
        assert signal["high"] > rng["high"].max() if t["side"] > 0 else signal["low"] < rng["low"].min()
        expected = signal["close"] - rng["low"].min() if t["side"] > 0 else rng["high"].max() - signal["close"]
        assert t["stop"] >= expected - 1e-9
    assert out["t_expiry"].is_unique
    assert simulate_trades(f, out, Costs(1.0))["exit_ts"].is_monotonic_increasing


def test_candle_direction_only_follows_the_first_range(ctx):
    both, candle = orb(ctx, **REF), orb(ctx, **{**REF, "direction": "candle"})
    merged = both.merge(candle, on="t_decision", suffixes=("", "_c"))
    assert len(candle) < len(both) and (merged["side"] == merged["side_c"]).all()


def test_relative_volume_uses_previous_sessions_only():
    v = np.r_[np.full(14, 10.0), 30.0, 10.0]
    r = relative_volume(v)
    assert np.isnan(r[:14]).all() and r[14] == pytest.approx(3.0) and r[15] == pytest.approx(10 / (160 / 14))


def test_scheduled_releases_are_known_in_advance_and_converted_to_the_server_clock():
    cal = json.loads(lab.CALENDAR.read_text(encoding="utf-8"))
    kinds = [e["event"] for e in cal["events"]]
    assert (kinds.count("CPI"), kinds.count("NFP"), kinds.count("FOMC")) == (60, 60, 39)
    assert set(cal["events"][0]) == {"date", "time", "event"}                        # no figure, no consensus: dates only
    when = releases(cal, "Europe/Athens")
    assert np.datetime64("2024-01-05T15:30") in when and np.datetime64("2024-03-12T14:30") in when   # 12 March: US clocks already changed
    placebo = releases(cal, "Europe/Athens", 7)
    assert not set(placebo.astype("datetime64[D]")) & set(when.astype("datetime64[D]"))
    it = pd.DataFrame({"t_decision": pd.to_datetime(["2024-01-05 14:00", "2024-01-05 16:29", "2024-01-05 16:31", "2024-01-04 14:00"]),
                       "t_expiry": pd.to_datetime(["2024-01-05 15:00", "2024-01-05 20:00", "2024-01-05 20:00", "2024-01-05 15:30"])})
    assert exposed_to_release(it, when).tolist() == [False, True, False, True]


def test_design_is_a_star_within_budget_and_sessions_are_not_neighbours():
    total = {}
    for path in sorted((lab.HOME / "hypotheses").glob("*.json")):
        hyp = json.loads(path.read_text(encoding="utf-8"))
        configs = lab.configurations(hyp)
        total[hyp["dataset"]] = total.get(hyp["dataset"], 0) + len(configs)
        spec = lab.spec_of(hyp)
        assert all(configs[k]["session"] == configs[0]["session"] for k in lab.neighbours(configs[0], configs, spec))
    assert total == {"XAUUSD_M1_mqdemo": 96, "BTCUSDT_5m_binance": 54, "ETHUSDT_5m_binance": 54,
                     "EURUSD_M1_mqdemo": 54, "USDJPY_M1_mqdemo": 54}      # EXP-0020: three sessions, COMEX is gold only
    assert max(total.values()) <= lab.BUDGET


def test_position_register_reconciles_with_the_simulator(ctx):
    spec = {"symbol": "XAUUSD", "timezone": "Europe/Athens"}
    bars = Bars("XAUUSD_M1_mqdemo", "dev", spec, ctx.bars)
    trades = simulate_trades(ctx.bars, orb(ctx, **REF), Costs(2.5, 0.05))
    pos = lab.positions(bars, trades)
    assert np.allclose(pos["net"], trades["r"] * 0.005) and (pos["worst"] >= 0).all()
    planned = pos["exposure"] * (pos["entry"] - pos["stop"]).abs() / pos["entry"]
    assert np.allclose(planned, 0.005)
    assert not {"X0", "X1", "X2", "X3"} & set(audit(pos, bars.calendar)["vetoes"])
    assert 0.0 <= lab.ambiguous_share(bars, trades, 2.0) < 0.05


def test_no_order_path_in_the_lab():
    for path in (lab.PROJECT_ROOT / "src" / "ai_trader_optimizer" / "orb_lab").glob("*.py"):
        text = path.read_text(encoding="utf-8").lower()
        assert "metatrader5" not in text and "order_send" not in text and "requests" not in text
