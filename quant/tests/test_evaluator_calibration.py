"""Mechanics of EXP-0016 (quant/frontier/calibration_2026-12): generator, gates, isolation. No rate is asserted here."""

from __future__ import annotations

import importlib.util
import math
import re
from itertools import combinations
from pathlib import Path

import numpy as np
import pytest

from ai_trader_optimizer.frontier import stats

PATH = Path(__file__).resolve().parents[1] / "frontier" / "calibration_2026-12" / "calibrate.py"
_spec = importlib.util.spec_from_file_location("calibrate_exp0016", PATH)
cal = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cal)


def test_it_reads_no_market_data_and_no_network():
    src = PATH.read_text(encoding="utf-8")
    assert not re.search(r"frontier import .*data|lab\b|read_csv|urllib|requests|socket|registry|MetaTrader5", src)


@pytest.mark.parametrize("scen", cal.SCENARIOS)
def test_moments_and_family_correlation(scen):
    sums = []
    for k in range(40):
        rng = np.random.default_rng([7, k])
        x, sr = cal.world(scen, 0.0, rng)
        assert x.shape == (cal.T, cal.M) and (sr <= 0).all()
        z = x - sr / math.sqrt(cal.YEAR)
        c = np.mean(z[:, :1] * z[:, 1:30])
        other = np.mean(z[:, :1] * z[:, 30:])
        sums.append((z.mean(), (z ** 2).mean(), c, other))
    mean, var, inside, outside = np.mean(sums, axis=0)
    wide = 0.25 if scen == "S6" else 0.06  # S6: the variance comes from one crash every 1,500 days
    assert abs(mean) < 0.02 and abs(var - 1) < wide
    if scen != "S6":
        assert abs(inside - (0.0 if scen == "S1" else 0.6)) < 0.08
        assert abs(outside - (0.2 if scen == "S5" else 0.0)) < 0.06


def test_the_real_strategy_has_the_announced_sharpe_and_the_rest_stays_null():
    rng = np.random.default_rng(1)
    for scen in cal.SCENARIOS[:5]:
        sr = cal.true_sharpes(scen, 2.0, rng)
        assert sr[0] == 2.0 and (sr[:30] > 0).all() and (sr[30:] <= 0).all()
    got = np.mean([cal.sharpes(cal.world("S4", 3.0, np.random.default_rng([3, k]))[0])[0] for k in range(60)])
    assert abs(got * math.sqrt(cal.YEAR) - 3.0) < 0.25


def test_vectorised_statistics_match_the_laboratory():
    x, _ = cal.world("S5", 1.5, np.random.default_rng(5))
    t, se = cal.nw_all(x)
    sr = cal.sharpes(x)
    for k in (0, 17, 200, 377):
        assert t[k] == pytest.approx(stats.nw_tstat(x[:, k]), rel=1e-9)
        assert sr[k] == pytest.approx(stats.sharpe(x[:, k]), rel=1e-9)
    assert (se > 0).all()


def test_cscv_matches_a_direct_computation(monkeypatch):
    rng = np.random.default_rng(11)
    x = rng.standard_normal((83, 12)) + np.linspace(0, 0.2, 12)
    monkeypatch.setattr(cal, "SPLITS", 8)
    combos = list(combinations(range(8), 4))
    monkeypatch.setattr(cal, "COMBOS", np.array([[float(b in c) for b in range(8)] for c in combos]))
    blocks, low = x[:80].reshape(8, 10, 12), 0
    for c in combos:
        ins = np.concatenate([blocks[b] for b in c])
        oos = np.concatenate([blocks[b] for b in range(8) if b not in c])
        best = cal.sharpes(ins).argmax()
        o = cal.sharpes(oos)
        low += math.log((r := (o <= o[best]).sum() / 13) / (1 - r)) <= 0
    assert cal.pbo(x) == pytest.approx(low / len(combos))


def test_bootstrap_pvalues_match_a_direct_resampling():
    x = np.random.default_rng(2).standard_normal((200, 5))
    t, se = cal.nw_all(x)
    p = cal.rc_pvalues(x, t, se, np.random.default_rng(9))
    idx = stats.stationary_bootstrap_indices(200, cal.N_BOOT, cal.BLOCK, np.random.default_rng(9))
    worst = np.array([((x[i].mean(axis=0) - x.mean(axis=0)) / se).max() for i in idx])
    assert p == pytest.approx([(worst >= v).mean() for v in t])


def test_gates_are_reproducible_and_all_require_the_minimum_t():
    x, _ = cal.world("S3", 3.0, np.random.default_rng(4))
    a, b = (cal.gates(x, np.random.default_rng(8)) for _ in range(2))
    t, _ = cal.nw_all(x)
    assert list(a) == cal.GATES
    for g in a:
        assert (a[g] == b[g]).all() and (t[a[g]] >= cal.MIN_T).all()


def test_the_campaign_has_the_announced_size():
    todo = cal.jobs()
    assert len(todo) == len(set(todo)) == 26_000
    assert cal.M == 378 and len(cal.COMBOS) == 12_870


@pytest.mark.parametrize("edge, k", [(0, 280), (0, 376), (1, 444)])
def test_an_extreme_cost_never_produces_an_undefined_return(edge, k):
    rng = np.random.default_rng(np.random.SeedSequence([cal.SEED, 3, edge, k]))  # worlds that were NaN in the invalid run v1
    x, sr = cal.world("S4", cal.EDGES[edge], rng)
    assert np.isfinite(x).all() and sr.min() < -12.9 and np.isfinite(cal.sharpes(x)).all()
