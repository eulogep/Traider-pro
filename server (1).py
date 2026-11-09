#!/usr/bin/env python3
"""Serveur HTTP du connecteur — ton app l'interroge en GET, réponse JSON.

    python3 server.py            # écoute sur http://127.0.0.1:8765
    GET /news?limit=20
    GET /news?asset=XAUUSD&min_impact=high
    GET /health
"""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs

from market_news import get_news
from economic_calendar import get_calendar


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/health":
            body, code = {"status": "ok"}, 200
        elif parsed.path == "/news":
            q = parse_qs(parsed.query)
            body = get_news(
                limit=int(q.get("limit", ["20"])[0]),
                asset=q.get("asset", [None])[0],
                min_impact=q.get("min_impact", [None])[0],
            )
            code = 200
        elif parsed.path == "/calendar":
            q = parse_qs(parsed.query)
            body = get_calendar(
                currency=q.get("currency", [None])[0],
                min_impact=q.get("min_impact", [None])[0],
                upcoming_only=q.get("upcoming", ["0"])[0] in ("1", "true"),
                include_next_week=q.get("next_week", ["0"])[0] in ("1", "true"),
            )
            code = 200
        else:
            body, code = {"error": "routes: /news, /calendar, /health"}, 404
        payload = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print("Connecteur marchés sur http://127.0.0.1:8765/news")
    HTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
