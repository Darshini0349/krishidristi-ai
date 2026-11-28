"""
Field outlines drawn by the farmer, and place names for a location.

Place names come from OpenStreetMap Nominatim (free, 1 request per second, results cached on disk).
"""
import json
import math
import threading
import time

import requests

import config

INDIA = (6.0, 37.6, 68.0, 97.5)          # lat_min, lat_max, lon_min, lon_max
MIN_FIELD_M2 = 50
MAX_FIELD_M2 = 200 * 10_000               # 200 ha
NOMINATIM = "https://nominatim.openstreetmap.org/reverse"
HEADERS = {"User-Agent": "KrishiDrishti/2.0 (student portfolio project)"}
PLACE_CACHE = config.OUTPUT_DIR / "place_cache.json"
M2_PER_ACRE = 4046.86

_lock = threading.Lock()
_state = {"cache": None, "last": 0.0}


class FieldError(ValueError):
    pass


def in_india(lat, lon):
    return INDIA[0] <= lat <= INDIA[1] and INDIA[2] <= lon <= INDIA[3]


def parse_outline(text):
    """'lat,lon;lat,lon;...' (3-30 corners) -> {points, lat, lon (centre), area_m2}."""
    try:
        pts = [tuple(float(v) for v in pair.split(",")) for pair in text.strip().strip(";").split(";")]
    except ValueError as exc:
        raise FieldError("bad_field") from exc
    if not 3 <= len(pts) <= 30 or any(len(p) != 2 for p in pts):
        raise FieldError("bad_field")
    if not all(in_india(la, lo) for la, lo in pts):
        raise FieldError("outside_area")
    area = outline_area_m2(pts)
    if area < MIN_FIELD_M2:
        raise FieldError("field_too_small")
    if area > MAX_FIELD_M2:
        raise FieldError("field_too_big")
    return {"points": pts, "lat": sum(p[0] for p in pts) / len(pts), "lon": sum(p[1] for p in pts) / len(pts),
            "area_m2": area}


def outline_area_m2(pts):
    """Area of a small lat/lon polygon (local flat-earth projection, fine for single fields)."""
    lat0 = sum(p[0] for p in pts) / len(pts)
    kx, ky = 111_320 * math.cos(math.radians(lat0)), 110_540
    xy = [(lo * kx, la * ky) for la, lo in pts]
    s = sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(xy, xy[1:] + xy[:1]))
    return abs(s) / 2


def field_info(shape):
    if shape is None:
        return None
    return {"points": [[round(la, 6), round(lo, 6)] for la, lo in shape["points"]],
            "area_m2": round(shape["area_m2"]), "acres": round(shape["area_m2"] / M2_PER_ACRE, 2)}


def place(lat, lon, lang="en"):
    """Village / sub-district / district / state for a point, in the farmer's language when OSM has it."""
    key = f"{lat:.3f},{lon:.3f},{lang}"
    with _lock:
        cache = _load()
        if key in cache:
            return cache[key]
        wait = 1.05 - (time.time() - _state["last"])
        if wait > 0:
            time.sleep(wait)
        try:
            r = requests.get(NOMINATIM, params={"lat": lat, "lon": lon, "format": "jsonv2", "zoom": 14,
                                                "addressdetails": 1},
                             headers={**HEADERS, "Accept-Language": f"{lang},en"}, timeout=8)
            _state["last"] = time.time()
            r.raise_for_status()
            a = r.json().get("address", {})
        except (requests.RequestException, ValueError):
            return None
        village = next((a[k] for k in ("village", "hamlet", "town", "city", "suburb", "neighbourhood", "locality")
                        if a.get(k)), None)
        out = {"village": village, "subdistrict": a.get("county") or a.get("subdistrict") or a.get("municipality"),
               "district": a.get("state_district") or a.get("district"), "state": a.get("state")}
        out = {k: v for k, v in out.items() if v}
        cache[key] = out
        _save(cache)
        return out


def _load():
    if _state["cache"] is None:
        try:
            _state["cache"] = json.loads(PLACE_CACHE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            _state["cache"] = {}
    return _state["cache"]


def _save(cache):
    try:
        PLACE_CACHE.parent.mkdir(parents=True, exist_ok=True)
        PLACE_CACHE.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass