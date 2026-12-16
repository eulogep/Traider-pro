"""Cross-check of the auditor's decisive cells with the project's own stats.py and independent generators (seed 4242)."""
import math
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from ai_trader_optimizer.frontier import stats

T, N, M = 1260, 378, 400


def world(a):
    kind, n = a
    rng = np.random.default_rng([4242, n, len(kind)])
    e = rng.standard_normal((N, T))
    if kind == "regimes":                                   # mean +/- 0.126 sd, each state kept with probability 0.98
        flips = np.where(rng.random((N, T)) < 0.02, -1, 1)
        x = e + 2 / math.sqrt(252) * np.cumprod(flips, axis=1) * rng.choice((-1, 1), (N, 1))
    elif kind == "ar0.2":
        x = np.empty_like(e)
        x[:, 0] = e[:, 0]
        for t in range(1, T):
            x[:, t] = 0.2 * x[:, t - 1] + math.sqrt(1 - 0.04) * e[:, t]
    else:
        x = e
    return kind, any(stats.nw_tstat(r) >= 2.5 and stats.deflated_sharpe(r, 1 / T, N) >= 0.90 for r in x)


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as pool:
        rows = list(pool.map(world, [(k, n) for k in ("iid", "ar0.2", "regimes") for n in range(M)], chunksize=10))
    for k in ("iid", "ar0.2", "regimes"):
        hits = [h for kk, h in rows if kk == k]
        sys.stdout.write(f"{k}: {sum(hits)}/{len(hits)} = {np.mean(hits):.1%}\n")
