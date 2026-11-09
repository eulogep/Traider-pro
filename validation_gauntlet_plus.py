"""Tests 5 et 6 du protocole de validation, inspirés du reel
@rational_edge (envoyé par Thybor le 14 déc. 2026 : Monte Carlo,
walk-forward, sensibilité — la sensibilité est déjà le test 4 de
validation_gauntlet.py).

5. Monte Carlo : on mélange l'ordre des rendements journaliers
   1 000 fois. Le rendement total ne change pas (mêmes journées),
   mais le drawdown maximal, lui, dépend de l'ordre : si le pire
   ordre plausible fait beaucoup plus mal que l'ordre réel, le
   backtest a eu de la chance dans son enchaînement.
6. Stabilité temporelle (walk-forward sans ré-optimisation) :
   l'historique est découpé en 6 blocs consécutifs et la règle
   fixe est évaluée sur chacun. Un vrai edge est réparti dans le
   temps ; un edge concentré sur un seul bloc est suspect.
   Limite : notre règle n'a pas de paramètre ré-optimisé par bloc,
   donc ce n'est pas un walk-forward complet.

Appliqué à la reconstruction EMA 9 + VWAP, données SPY 5 min.
Paper / recherche uniquement. Ce n'est pas un conseil financier.

Usage : python3 validation_gauntlet_plus.py
"""
import random
from collections import defaultdict

from ema9_vwap_backtest import fetch_spy_5m
from validation_gauntlet import evaluate


def max_drawdown(daily_returns):
    equity, peak, worst = 1.0, 1.0, 0.0
    for r in daily_returns:
        equity *= 1 + r
        peak = max(peak, equity)
        worst = min(worst, equity / peak - 1)
    return worst


def main():
    bars = fetch_spy_5m()
    by_day = defaultdict(list)
    for b in bars:
        by_day[b["dt"].date()].append(b)
    days = sorted(by_day)
    daily = [evaluate(by_day, [d]) for d in days]
    print(f"SPY 5 min : {len(days)} séances, du {days[0]} au {days[-1]}\n")

    # Test 5 — Monte Carlo sur l'ordre des journées
    real_dd = max_drawdown(daily)
    rng = random.Random(42)
    dds = []
    for _ in range(1000):
        shuffled = daily[:]
        rng.shuffle(shuffled)
        dds.append(max_drawdown(shuffled))
    dds.sort()
    median_dd = dds[500]
    p5_dd = dds[50]   # 5 % des ordres font pire que ça
    print(f"5. Monte Carlo (1 000 ordres)  : drawdown réel {real_dd * 100:.2f} %, "
          f"médiane des ordres {median_dd * 100:.2f} %, "
          f"pire 5 % à partir de {p5_dd * 100:.2f} %")
    print(f"   Lecture : le rendement total est identique dans tous les ordres ; "
          f"seul le chemin change. Ratio pire-5% / réel : "
          f"{abs(p5_dd / real_dd):.1f}x" if real_dd else "")

    # Test 6 — stabilité temporelle, 6 blocs consécutifs
    n_blocks = 6
    size = len(days) // n_blocks
    blocks = []
    for i in range(n_blocks):
        chunk = days[i * size:(i + 1) * size] if i < n_blocks - 1 else days[i * size:]
        blocks.append((chunk[0], chunk[-1], evaluate(by_day, chunk)))
    positive = sum(1 for _, _, r in blocks if r > 0)
    detail = " | ".join(f"{a}→{b} : {r * 100:+.2f} %" for a, b, r in blocks)
    print(f"\n6. Stabilité temporelle        : {positive}/{n_blocks} blocs positifs")
    print(f"   {detail}")
    print("\nRappel : la stratégie avait déjà échoué aux tests 1 à 4 "
          "(0/4). Ces deux tests décrivent le risque du chemin et la "
          "répartition dans le temps, ils ne la réhabilitent pas.")


if __name__ == "__main__":
    main()
