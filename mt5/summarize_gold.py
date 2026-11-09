#!/usr/bin/env python3
"""Same report summary as the external robots (mt5/summarize_external.py), plus what the MT5 report itself proves about
ATO Gold EA: orders with their stop and target, closes, sizes. Read from the report, independently from the robot's journal.

    cd quant && .venv/bin/python ../mt5/summarize_gold.py gold_base_2024
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import summarize_external

from ai_trader_optimizer.external_lab.mt5_report import read_members

OUT = Path(__file__).resolve().parent / "results" / "gold"
summarize_external.OUT = OUT
COMMENT = "ATO-GOLD"
CONTRACT = 100.0  # ounces per lot, measured on this server (mt5/README.md); checked below against the report's own profits


def proof(rep) -> dict:
    """One line per entry of the robot, paired with its close, from the Orders and Deals tables of the report."""
    deals = sorted((d for d in rep.deals if d.kind in ("buy", "sell")), key=lambda d: (d.time, d.seq))
    orders = [o for o in rep.orders if (o.comment or "").startswith(COMMENT)]
    trades = []
    pending = None
    balance = next((d.balance for d in rep.deals if d.kind == "balance"), None)
    for d in deals:
        if d.direction == "in":
            pending = d
        elif d.direction == "out" and pending is not None:
            order = orders[len(trades)] if len(trades) < len(orders) else None
            trades.append({"open": pending.time.isoformat()[:19], "side": pending.kind, "lots": pending.volume, "open_price": pending.price,
                           "sl": order.sl if order else None, "tp": order.tp if order else None, "open_comment": pending.comment,
                           "close": d.time.isoformat()[:19], "close_price": d.price, "close_comment": d.comment, "profit": d.profit,
                           "swap": d.swap, "commission": d.commission, "balance_before": balance})
            balance = d.balance
            pending = None
    contract_ok = all(abs((t["close_price"] - t["open_price"]) * (1 if t["side"] == "buy" else -1) * t["lots"] * CONTRACT - t["profit"]) <= 0.02 for t in trades)
    return {"entry_orders_with_robot_comment": len(orders), "order_states": sorted({o.state for o in orders}), "trades": trades,
            "profit_matches_contract": contract_ok, "max_open_positions": peak_open(deals)}


def peak_open(deals: list) -> int:
    """Most positions open at once, in the order of the deals. A close and an entry in the same second keep their real order."""
    now = peak = 0
    for d in deals:
        now += {"in": 1, "out": -1}.get(d.direction, 0)
        peak = max(peak, now)
    return peak


if __name__ == "__main__":
    name = sys.argv[1]
    path = OUT / f"{name}.htm"
    rep = max(read_members(path.name, path.read_bytes())[0], key=lambda r: len(r.deals))
    print(json.dumps({**summarize_external.summary(name), "proof": proof(rep)}, ensure_ascii=False))
