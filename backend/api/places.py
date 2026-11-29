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


def _from_boundaries(state, name):
    """Fallback when the map search does not answer (it often blocks cloud servers such as Render):
    the official district boundary (FAO GAUL, in Earth Engine) -> centre and box. None if not found."""
    try:
        from api import live, officer
        ee = live._ee()
        ocache = officer._cache()
        g_state, g_dist = officer._gaul_name(ee, ocache, state, name)
        officer._save(ocache)
        if g_dist is None:
            return None
        geom = (ee.FeatureCollection(officer.GAUL2).filter(ee.Filter.eq("ADM1_NAME", g_state))
                .filter(ee.Filter.eq("ADM2_NAME", g_dist)).geometry())
        res = ee.Dictionary({"c": geom.centroid(1000).coordinates(),
                             "b": geom.bounds(1000).coordinates()}).getInfo()
        ring = res["b"][0]
        lons, lats = [p[0] for p in ring], [p[1] for p in ring]
        return {"lat": res["c"][1], "lon": res["c"][0], "bounds": [[min(lats), min(lons)], [max(lats), max(lons)]]}
    except Exception:  # noqa: BLE001 - no Earth Engine login, or no answer
        return None


def district(state, name):
    """Centre and bounding box of a district -> {"lat", "lon", "bounds"} or None."""
    key = f"{state}|{name}".lower()
    with geo._lock:
        cache = _load()
        if key in cache and cache[key]:
            return cache[key]
        hit = None
        for q in (f"{name} district, {state}, India", f"{name}, {state}, India"):
            hit = _ask(q)
            if hit:
                break
        if not hit:                  # map search blocked or found nothing: use the official boundaries
            hit = _from_boundaries(state, name) or hit
        if hit is None:              # network problem and no fallback: do not cache
            return None
        cache[key] = hit or {}
        try:
            CACHE.parent.mkdir(parents=True, exist_ok=True)
            CACHE.write_text(json.dumps(cache), encoding="utf-8")
        except OSError:
            pass
        return hit or None