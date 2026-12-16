"""Extreme-risk auditor: each control fires on the defect it names, and only a complete register can be judged."""

import numpy as np
import pandas as pd
import pytest

from ai_trader_optimizer.evaluator_v2.extreme_risk import (
    COLUMNS,
    SHOCKS,
    audit,
    averaging_down,
    exposure_profile,
    hill_tail_index,
)


def book(n=240, size=1.0, seed=1):
    """A sound register on gold: stop 0.5 %, gains 1.2 R on 55 % of trades, one trade a day, flat at night."""
    rng = np.random.default_rng(seed)
    t0 = pd.bdate_range("2022-01-03", periods=n) + pd.Timedelta(hours=10)
    won = rng.random(n) < 0.55
    side = np.where(rng.random(n) < 0.5, 1, -1)
    move = np.where(won, 0.006, -0.005)
    entry = np.full(n, 2000.0)
    return pd.DataFrame({"symbol": "XAUUSD", "group": "gold", "side": side, "entry_ts": t0, "exit_ts": t0 + pd.Timedelta(hours=4), "entry": entry,
                         "exit": entry * (1 + side * move), "exposure": size, "stop": entry * (1 - side * 0.005), "net": size * move - size * 1e-4,
                         "worst": size * np.where(won, 0.002, 0.005)})[COLUMNS]


def test_a_sound_register_is_not_vetoed():
    a = audit(book())
    assert a["verdict"] == "SANS VETO", a["vetoes"]
    assert a["measures"]["without_stop"] == 0 and a["measures"]["averaging_down"] == 0


def test_missing_register_or_too_few_trades_is_never_an_acceptance():
    assert audit(book().drop(columns="exposure"))["verdict"] == "INSUFFISANT"
    assert audit(book(60))["verdict"] == "INSUFFISANT"
    assert audit(book().assign(group="martian"))["verdict"] == "INSUFFISANT"
    b = book()
    b.loc[3, "net"] = np.nan
    assert audit(b)["verdict"] == "INSUFFISANT"


@pytest.mark.parametrize("stop", [np.nan, None])
def test_one_trade_without_a_stop_is_a_veto(stop):
    b = book()
    b.loc[7, "stop"] = stop
    assert "X1" in audit(b)["vetoes"]


def test_stop_on_the_wrong_side_counts_as_no_stop():
    b = book()
    b.loc[7, "stop"] = b.loc[7, "entry"] * (1 + b.loc[7, "side"] * 0.005)
    assert "X1" in audit(b)["vetoes"]


def test_adding_to_a_loser_is_seen_and_adding_to_a_winner_is_not():
    b = book(2)
    b["side"], b["entry_ts"] = 1, [pd.Timestamp("2022-01-03 10:00"), pd.Timestamp("2022-01-03 11:00")]
    b["exit_ts"] = pd.Timestamp("2022-01-03 15:00")
    assert averaging_down(b.assign(entry=[2000.0, 1990.0])) == 1
    assert averaging_down(b.assign(entry=[2000.0, 2010.0])) == 0
    assert averaging_down(b.assign(entry=[2000.0, 1990.0], symbol=["A", "B"])) == 0
    assert averaging_down(b.assign(entry=[2000.0, 2010.0], side=-1)) == 1


def test_martingale_is_seen():
    b = book(400)
    lost_before = np.r_[False, b["net"].to_numpy()[:-1] < 0]
    k = np.where(lost_before, 2.0, 1.0)
    for c in ("exposure", "net", "worst"):
        b[c] *= k
    assert "X3" in audit(b)["vetoes"]


def test_leverage_is_judged_on_the_shock_not_on_the_past():
    a = audit(book(size=4.0))
    assert {"X5", "X6"} <= set(a["vetoes"])
    assert a["measures"]["severe_shock_loss_pct"] == pytest.approx(40.0)
    assert a["measures"]["max_size_multiplier_for_shocks"] == pytest.approx(0.625)


def test_cancelled_stop_and_misreported_exposure_are_seen():
    b = book()
    b.loc[9, "worst"] = 0.02                                      # four times the loss planned at the stop
    assert "X4" in audit(b)["vetoes"]
    b = book()
    b["net"] *= 1.5
    assert "X0" in audit(b)["vetoes"]


def test_exposures_of_a_group_add_up_and_opposite_sides_net():
    b = book(2)
    b["entry_ts"], b["exit_ts"], b["side"] = pd.Timestamp("2022-01-03 10:00"), pd.Timestamp("2022-01-03 15:00"), [1, 1]
    assert exposure_profile(b)["gold"]["max"] == pytest.approx(2.0)
    b["side"] = [1, -1]
    assert exposure_profile(b)["gold"]["max"] == pytest.approx(0.0)


def test_tail_index_needs_enough_exceedances_and_is_reproducible():
    rng = np.random.default_rng(0)
    assert hill_tail_index(rng.standard_t(3, 500)) is None
    assert 2.0 < hill_tail_index(rng.standard_t(3, 20_000)) < 4.0
    assert audit(book()) == audit(book())
    assert all(m < s for m, _, s, _ in SHOCKS.values())
