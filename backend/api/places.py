"""
Find a district on the map (OpenStreetMap Nominatim search, 1 request per second, cached on disk).
Shares the rate limit with the place names in geo.py.
"""
import json
import time

import requests

import config
from api import geo

SEARCH = "https://nominatim.openstreetmap.org/search"
CACHE = config.OUTPUT_DIR / "search_cache.json"
_state = {"cache": None}


def _load():
    if _state["cache"] is None:
        try:
            _state["cache"] = json.loads(CACHE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            _state["cache"] = {}
    return _state["cache"]


def _ask(query):
    wait = 1.05 - (time.time() - geo._state["last"])
    if wait > 0:
        time.sleep(wait)
    try:
        r = requests.get(SEARCH, params={"q": query, "format": "jsonv2", "limit": 1, "countrycodes": "in"},
                         headers={**geo.HEADERS, "Accept-Language": "en"}, timeout=8)
        geo._state["last"] = time.time()
        r.raise_for_status()
        hits = r.json()
    except (requests.RequestException, ValueError):
        return None
    if not hits:
        return {}
    h = hits[0]
    s, n, w, e = (float(v) for v in h.get("boundingbox", [0, 0, 0, 0]))
    return {"lat": float(h["lat"]), "lon": float(h["lon"]), "bounds": [[s, w], [n, e]] if n > s else None}


def district(state, name):
    """Centre and bounding box of a district -> {"lat", "lon", "bounds"} or None."""
    key = f"{state}|{name}".lower()
    with geo._lock:
        cache = _load()
        if key in cache:
            return cache[key] or None
        hit = None
        for q in (f"{name} district, {state}, India", f"{name}, {state}, India"):
            hit = _ask(q)
            if hit is None:          # network problem: do not cache
                return None
            if hit:
                break
        cache[key] = hit or {}
        try:
            CACHE.parent.mkdir(parents=True, exist_ok=True)
            CACHE.write_text(json.dumps(cache), encoding="utf-8")
        except OSError:
            pass
        return hit or None
