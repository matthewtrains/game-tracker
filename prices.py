"""Base-edition price lookup from the Steam store (PC only).

Uses Steam's public storefront search, which is unofficial but widely used and
needs no key. Console prices are not available from any free source, so
games that are not on Steam simply return no match.
"""
import difflib
import re

import requests

EDITION_WORDS = re.compile(
    r"\b(deluxe|ultimate|premium|gold|complete|collector|collectors|definitive|bundle|pack|dlc|"
    r"soundtrack|season pass|artbook|upgrade|expansion|demo|playtest|edition)\b", re.I)


def _norm(s):
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def lookup(title, cc="us"):
    try:
        r = requests.get("https://store.steampowered.com/api/storesearch/",
                         params={"term": title, "cc": cc, "l": "en"},
                         headers={"User-Agent": "Mozilla/5.0 game-tracker"}, timeout=10)
        items = r.json().get("items", []) if r.status_code == 200 else []
    except Exception:
        return None
    want = _norm(title)
    best, best_score = None, 0.0
    for it in items:
        if it.get("type") not in (None, "app"):
            continue
        name = _norm(it.get("name", ""))
        score = difflib.SequenceMatcher(None, want, name).ratio()
        if name == want:
            score += 0.5
        if EDITION_WORDS.search(it.get("name", "")) and not EDITION_WORDS.search(title):
            score -= 0.25
        if score > best_score:
            best, best_score = it, score
    if not best or best_score < 0.6:
        return None
    price = best.get("price") or {}
    base = price.get("initial")
    current = price.get("final")
    return {
        "name": best.get("name"),
        "store": "Steam",
        "appid": best.get("id"),
        "currency": price.get("currency", "USD"),
        "base": round(base / 100, 2) if base else None,
        "current": round(current / 100, 2) if current else None,
    }
