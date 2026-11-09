"""Protocole de validation en 4 tests, inspiré du reel @michael.grxc
(envoyé par Thybor le 13 déc. 2026 : « strategy factory », 110 000 variantes,
4 survivantes) — appliqué à notre reconstruction EMA 9 + VWAP.

Les 4 tests du reel, traduits sur nos données SPY 5 min (Yahoo) :
1. Données jamais vues : le test caché 25 % (aucun réglage dessus).
2. Coûts majorés : coût de base x1,5 (et x3 en stress bonus).
3. Entrées aléatoires : 500 tirages où le signe de la position est
   randomisé à chaque changement — la stratégie doit battre le hasard.
4. Paramètres perturbés : EMA 7 / 11 / 13 au lieu de 9 — si seul le 9
   « marche », c'est du sur-ajustement.

Un seul échec = stratégie rejetée, comme dans le reel.
Paper / recherche uniquement. Ce n'est pas un conseil financier.

Usage : python3 validation_gauntlet.py
"""
import random
from collections import defaultdict

from ema9_vwap_backtest import fetch_spy_5m

COST_BPS = 1.0


def positions_for_day(bs, ema_period=9):
    """Positions EMA(period) vs VWAP journalier, signal à la clôture."""
    k = 2 / (ema_period + 1)
    cum_pv = cum_v = 0.0
    ema = None
    prev_diff = None
    pos = 0
    out = []
    for b in bs:
        typical = (b["h"] + b["l"] + b["c"]) / 3
        cum_pv += typical * b["v"]
        cum_v += b["v"]
        vwap = cum_pv / cum_v
        ema = b["c"] if ema is None else b["c"] * k + ema * (1 - k)
        diff = ema - vwap
        if prev_diff is not None:
            if prev_diff <= 0 < diff:
                pos = 1
            elif prev_diff >= 0 > diff:
                pos = -1
        out.append(pos)
        prev_diff = diff
    return out


def evaluate(by_day, days, cost_bps=COST_BPS, ema_period=9, rng=None):
    """Rendement total. Si rng est fourni, le signe de chaque nouvelle
    position est tiré au hasard (même nombre de changements, même
    exposition) : c'est le test « entrées aléatoires »."""
    equity = 1.0
    for day in days:
        bs = by_day[day]
        positions = positions_for_day(bs, ema_period)
        if rng is not None:
            randomized, current = [], 0
            for p in positions:
                if p != 0 and p != current:
                    current = rng.choice([1, -1])
                randomized.append(current)
            positions = randomized
        for i in range(len(bs) - 1):
            p = positions[i]
            ret = (bs[i + 1]["c"] / bs[i]["c"] - 1) * p
            prev_p = positions[i - 1] if i > 0 else 0
            if p != prev_p:
                ret -= abs(p - prev_p) * cost_bps / 10000
            equity *= 1 + ret
    return equity - 1


def main():
    bars = fetch_spy_5m()
    by_day = defaultdict(list)
    for b in bars:
        by_day[b["dt"].date()].append(b)
    days = sorted(by_day)
    split = int(len(days) * 0.75)
    train, test = days[:split], days[split:]
    print(f"SPY 5 min : {len(days)} séances, du {days[0]} au {days[-1]}")
    print(f"Train {len(train)} séances | Test caché {len(test)} séances "
          f"(à partir du {test[0]})\n")

    verdicts = []

    # Test 1 — données jamais vues
    r_test = evaluate(by_day, test)
    ok = r_test > 0
    verdicts.append(ok)
    print(f"1. Jamais vu (test caché)      : {r_test * 100:+6.2f} %  "
          f"-> {'OK' if ok else 'ÉCHEC'}")

    # Test 2 — coûts x1,5 (sur le test caché, le plus dur)
    r_cost = evaluate(by_day, test, cost_bps=COST_BPS * 1.5)
    r_cost3 = evaluate(by_day, test, cost_bps=COST_BPS * 3)
    ok = r_cost > 0
    verdicts.append(ok)
    print(f"2. Coûts x1,5 (test caché)     : {r_cost * 100:+6.2f} %  "
          f"-> {'OK' if ok else 'ÉCHEC'}   (stress x3 : {r_cost3 * 100:+.2f} %)")

    # Test 3 — entrées aléatoires (sur tout l'historique, 500 tirages)
    r_all = evaluate(by_day, days)
    rng = random.Random(42)
    randoms = sorted(evaluate(by_day, days, rng=rng) for _ in range(500))
    beaten = sum(1 for r in randoms if r < r_all) / len(randoms) * 100
    ok = beaten >= 95
    verdicts.append(ok)
    print(f"3. Entrées aléatoires (500)    : stratégie {r_all * 100:+6.2f} %, "
          f"médiane hasard {randoms[250] * 100:+.2f} %, "
          f"bat {beaten:.0f} % des tirages -> {'OK' if ok else 'ÉCHEC'}")

    # Test 4 — paramètres perturbés (EMA 7/11/13, test caché)
    perturbed = {p: evaluate(by_day, test, ema_period=p) for p in (7, 11, 13)}
    ok = all(r > 0 for r in perturbed.values())
    verdicts.append(ok)
    detail = " | ".join(f"EMA {p} : {r * 100:+.2f} %"
                         for p, r in perturbed.items())
    print(f"4. Paramètres perturbés        : {detail}  "
          f"-> {'OK' if ok else 'ÉCHEC'}")

    print(f"\nVerdict factory : {sum(verdicts)}/4 tests passés — "
          f"{'SURVIT' if all(verdicts) else 'REJETÉE'} "
          f"(un seul échec suffit à tuer la stratégie).")


if __name__ == "__main__":
    main()
