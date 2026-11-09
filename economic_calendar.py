#!/usr/bin/env python3
"""Calendrier économique — CPI, NFP, taux, avec consensus (forecast).

Source : flux JSON hebdomadaire public de ForexFactory (faireconomy.media),
sans clé. Limite : ce flux donne forecast (consensus) et previous, mais pas
l'actual (chiffre réel publié) — pour l'actual en direct il faut une API
dédiée avec clé (ex. Financial Modeling Prep, Trading Economics).

Usage CLI :
    python3 economic_calendar.py [--currency USD] [--min-impact high] [--upcoming]
"""
import argparse
import json
import urllib.request
from datetime import datetime, timezone

URL = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"
NEXT_URL = "https://nfs.faireconomy.media/ff_calendar_nextweek.json"

# Devise -> actifs de ton app potentiellement affectés
CURRENCY_ASSETS = {
    "USD": ["XAUUSD", "EURUSD", "GBPUSD", "USD", "indices"],
    "EUR": ["EURUSD", "XAUUSD"],
    "GBP": ["GBPUSD"],
    "JPY": ["USDJPY", "XAUUSD"],
    "CHF": ["USDCHF", "XAUUSD"],
    "CAD": ["USDCAD"],
    "AUD": ["AUDUSD"],
    "NZD": ["NZDUSD"],
    "CNY": ["XAUUSD", "indices"],
}


def _fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "market-news-connector/1.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8", "replace"))


def get_calendar(currency=None, min_impact=None, upcoming_only=False, include_next_week=False):
    """Point d'entrée pour ton app : événements triés par date croissante."""
    order = {"low": 0, "medium": 1, "high": 2}
    raw, errors = [], []
    urls = [URL] + ([NEXT_URL] if include_next_week else [])
    for url in urls:
        try:
            raw.extend(_fetch(url))
        except Exception as e:
            errors.append({"url": url, "error": str(e)})
    now = datetime.now(timezone.utc)
    events = []
    for e in raw:
        try:
            when = datetime.fromisoformat(e["date"]).astimezone(timezone.utc)
        except Exception:
            continue
        impact = (e.get("impact") or "low").lower()
        if currency and e.get("country") != currency.upper():
            continue
        if min_impact and order.get(impact, 0) < order[min_impact]:
            continue
        if upcoming_only and when < now:
            continue
        events.append({
            "title": e.get("title"), "currency": e.get("country"),
            "datetime_utc": when.isoformat(),
            "impact": impact,
            "forecast": e.get("forecast") or None,   # consensus
            "previous": e.get("previous") or None,
            "actual": e.get("actual") or None,       # absent de ce flux gratuit
            "assets": CURRENCY_ASSETS.get(e.get("country"), []),
        })
    events.sort(key=lambda x: x["datetime_utc"])
    return {"fetched_at": now.isoformat(), "count": len(events),
            "errors": errors, "events": events}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Calendrier économique de la semaine")
    p.add_argument("--currency", help="USD, EUR, GBP, JPY...")
    p.add_argument("--min-impact", choices=["low", "medium", "high"])
    p.add_argument("--upcoming", action="store_true", help="Seulement les événements à venir")
    p.add_argument("--next-week", action="store_true", help="Inclure la semaine prochaine")
    args = p.parse_args()
    print(json.dumps(get_calendar(args.currency, args.min_impact,
                                  args.upcoming, args.next_week),
                     ensure_ascii=False, indent=2))
