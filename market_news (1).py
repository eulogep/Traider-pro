#!/usr/bin/env python3
"""Connecteur direct d'actualités marchés — zéro clé, zéro dépendance.

Ton app interroge ce module (import Python) ou le serveur HTTP (server.py).
Sources officielles RSS : Fed, BCE, Banque d'Angleterre.
Chaque news est classée : actifs potentiellement affectés + niveau d'impact
estimé par mots-clés (heuristique transparente, pas un signal de trading).

Usage CLI :
    python3 market_news.py [--limit 20] [--asset XAUUSD] [--min-impact high]
"""
import argparse
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

FEEDS = [
    # Banques centrales (sources primaires)
    ("Federal Reserve", "https://www.federalreserve.gov/feeds/press_all.xml"),
    ("BCE", "https://www.ecb.europa.eu/rss/press.html"),
    ("Bank of England", "https://www.bankofengland.co.uk/rss/news"),
    ("Bank of Canada", "https://www.bankofcanada.ca/feed/"),
    ("Reserve Bank of Australia", "https://www.rba.gov.au/rss/rss-cb-media-releases.xml"),
    ("Banque nationale suisse", "https://www.snb.ch/public/en/rss/news"),
    ("Bank of Japan", "https://www.boj.or.jp/en/rss/whatsnew.xml"),
    # Presse marchés
    ("MarketWatch", "https://feeds.content.dowjones.io/public/rss/mw_topstories"),
]

# Mots-clés -> actifs concernés (heuristique, à affiner avec tes marchés)
ASSET_KEYWORDS = {
    "XAUUSD": ["gold", "inflation", "interest rate", "monetary policy", "fomc", "rate cut", "rate hike"],
    "EURUSD": ["euro", "ecb", "euro area", "monetary policy"],
    "GBPUSD": ["sterling", "bank of england", "mpc", "monetary policy"],
    "USD": ["dollar", "federal reserve", "fomc", "treasury", "employment", "payroll", "cpi", "inflation"],
    "indices": ["financial stability", "stress test", "banking supervision", "liquidity"],
    "obligations": ["bond", "yield", "treasury", "quantitative", "balance sheet"],
}

HIGH = ["fomc", "interest rate", "rate cut", "rate hike", "monetary policy decision",
        "inflation", "cpi", "employment situation", "payroll", "emergency", "liquidity facility"]
MEDIUM = ["speech", "minutes", "projection", "forecast", "financial stability",
          "stress test", "balance sheet", "quantitative"]


def _parse_date(raw):
    if not raw:
        return None
    try:
        dt = parsedate_to_datetime(raw)
        return dt.astimezone(timezone.utc).isoformat() if dt else None
    except Exception:
        try:
            return datetime.fromisoformat(raw.replace("Z", "+00:00")).astimezone(timezone.utc).isoformat()
        except Exception:
            return None


def _classify(text):
    low = text.lower()
    assets = [a for a, kws in ASSET_KEYWORDS.items() if any(k in low for k in kws)]
    if any(k in low for k in HIGH):
        impact = "high"
    elif any(k in low for k in MEDIUM):
        impact = "medium"
    else:
        impact = "low"
    return assets, impact


def fetch_feed(source, url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": "market-news-connector/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        root = ET.fromstring(resp.read())
    items = []
    for node in root.iter("item"):
        title = (node.findtext("title") or "").strip()
        link = (node.findtext("link") or "").strip()
        desc = re.sub(r"<[^>]+>", "", node.findtext("description") or "").strip()
        published = _parse_date(node.findtext("pubDate") or node.findtext("{http://purl.org/dc/elements/1.1/}date"))
        assets, impact = _classify(f"{title} {desc}")
        items.append({
            "source": source, "title": title, "url": link,
            "summary": desc[:300], "published_at": published,
            "assets": assets, "impact": impact,
        })
    return items


def get_news(limit=20, asset=None, min_impact=None):
    """Point d'entrée pour ton app. Retourne une liste de dicts triée par date desc."""
    order = {"low": 0, "medium": 1, "high": 2}
    all_items, errors = [], []
    for source, url in FEEDS:
        try:
            all_items.extend(fetch_feed(source, url))
        except Exception as e:  # une source morte ne bloque pas les autres
            errors.append({"source": source, "error": str(e)})
    if asset:
        all_items = [i for i in all_items if asset.upper() in i["assets"]]
    if min_impact:
        all_items = [i for i in all_items if order[i["impact"]] >= order[min_impact]]
    all_items.sort(key=lambda i: i["published_at"] or "", reverse=True)
    return {"fetched_at": datetime.now(timezone.utc).isoformat(),
            "count": min(len(all_items), limit),
            "errors": errors, "news": all_items[:limit]}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Actualités marchés (Fed, BCE, BoE)")
    p.add_argument("--limit", type=int, default=20)
    p.add_argument("--asset", help="Filtrer par actif, ex. XAUUSD, EURUSD, USD")
    p.add_argument("--min-impact", choices=["low", "medium", "high"])
    args = p.parse_args()
    print(json.dumps(get_news(args.limit, args.asset, args.min_impact),
                     ensure_ascii=False, indent=2))
