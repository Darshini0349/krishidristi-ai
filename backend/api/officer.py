"""
Officer view of one district.

  checked fields   every field a farmer checks in the app is logged (spot, crop, stress, water advice, day).
                   The officer sees the latest check of each field on a map, with counts per village.
  satellite layer  crop condition for ALL farmland in the district, not only the checked fields:
                   Sentinel-2 greenness (NDVI) of the last 20 days compared with the same 20 days in earlier
                   years, on farmland only (Dynamic World). Made in Google Earth Engine, shown as map tiles.
"""
import datetime as dt
import json
import time

import config
from api import db, places
from core import district as district_data

WINDOW_DAYS = 20               # recent clear photos used for "now"
PAST_YEARS = 6                 # earlier years that make "usual for this time of year"
CLEAR = 0.60                   # Cloud Score+ threshold, same as the farmer app
# NDVI now minus usual NDVI -> class (0 much worse, 1 worse, 2 normal, 3 better)
BREAKS = (-0.15, -0.05, 0.05)
CONDITION = ["much_worse", "worse", "normal", "better"]
PALETTE = ["c6282b", "ec7a24", "f1e7b6", "2e9e44"]
LAYER_HOURS = 6                # Earth Engine map tiles stay valid for a few hours: make new ones after this
CACHE = config.OUTPUT_DIR / "officer_cache.json"
GAUL1 = "FAO/GAUL_SIMPLIFIED_500m/2015/level1"
GAUL2 = "FAO/GAUL_SIMPLIFIED_500m/2015/level2"


# ------------------------------------------------------------------ checked fields
def district_report(state, name, days=30):
    since = (dt.date.today() - dt.timedelta(days=days)).isoformat()
    rows = db.checks_for(state, name, since)
    stress = {k: 0 for k in ("none", "mild", "moderate", "severe", "other")}
    water = {k: 0 for k in ("none", "soon", "now", "urgent", "other")}
    crops, villages = {}, {}
    litres = 0.0
    for r in rows:
        stress[r["stress"] if r["stress"] in stress else "other"] += 1
        w = r["water"] if r["water"] in water else "other"
        water[w] += 1
        crops[r["crop"]] = crops.get(r["crop"], 0) + 1
        v = r["village"] or "unknown"
        row = villages.setdefault(v, {"village": v, "fields": 0, "need_water": 0, "stressed": 0})
        row["fields"] += 1
        row["need_water"] += int(w in ("now", "urgent") and not r["wait_rain"])
        row["stressed"] += int(r["stress"] in ("moderate", "severe"))
        if r["area_acres"] and r["apply_mm"] and w in ("now", "urgent") and not r["wait_rain"]:
            litres += r["apply_mm"] * 4046.86 * r["area_acres"]   # 1 mm of water on 1 m2 = 1 litre
    return {
        "state": state, "district": name, "days": days, "since": since, "fields": rows,
        "stress": stress, "water": water,
        "crops": sorted(({"crop": k, "fields": v} for k, v in crops.items()), key=lambda x: -x["fields"]),
        "villages": sorted(villages.values(), key=lambda x: (-x["need_water"], -x["stressed"], -x["fields"])),
        "litres_needed": round(litres, -3),
        "location": places.district(state, name),
    }


def district_choices():
    """Districts for the officer: the full government list, with the number of checked fields."""
    counts = {(r["state"], r["district"]): r for r in db.check_districts()}
    listing = district_data.listing() or {}
    for (s, d) in counts:
        if d not in listing.setdefault(s, []):
            listing[s] = sorted(listing[s] + [d])
    return {"states": listing,
            "checked": [{"state": s, "district": d, "fields": r["fields"], "last_day": r["last_day"]}
                        for (s, d), r in counts.items()]}


# ------------------------------------------------------------------ satellite layer
def _cache():
    try:
        return json.loads(CACHE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _save(cache):
    try:
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        CACHE.write_text(json.dumps(cache), encoding="utf-8")
    except OSError:
        pass


def _gaul_name(ee, cache, state, name):
    """Official boundary names (FAO GAUL) matching the chosen state and district, or (None, None)."""
    if "gaul_states" not in cache:
        cache["gaul_states"] = (ee.FeatureCollection(GAUL1).filter(ee.Filter.eq("ADM0_NAME", "India"))
                                .aggregate_array("ADM1_NAME").distinct().getInfo())
    g_state = district_data._match(state, cache["gaul_states"])
    if g_state is None:
        return None, None
    key = f"gaul_{g_state}"
    if key not in cache:
        cache[key] = (ee.FeatureCollection(GAUL2).filter(ee.Filter.eq("ADM1_NAME", g_state))
                      .aggregate_array("ADM2_NAME").distinct().getInfo())
    return g_state, district_data._match(name, cache[key])


def _ndvi_collection(ee, region, start, end):
    s2 = (ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED").filterBounds(region).filterDate(start, end)
          .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 80)))
    csp = ee.ImageCollection("GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED").filterBounds(region).filterDate(start, end)
    joined = ee.ImageCollection(ee.Join.saveFirst("csp").apply(
        s2, csp, ee.Filter.equals(leftField="system:index", rightField="system:index")))

    def one(img):
        img = ee.Image(img)
        scl = img.select("SCL")
        clear = ee.Image(img.get("csp")).select("cs_cdf").gte(CLEAR).And(
            scl.eq(4).Or(scl.eq(5)).Or(scl.eq(6)).Or(scl.eq(7)))
        return img.normalizedDifference(["B8", "B4"]).rename("ndvi").toFloat().updateMask(clear)
    # an empty (fully masked) image keeps median() valid when there was no clear photo at all
    empty = ee.ImageCollection([ee.Image.constant(0).rename("ndvi").toFloat().updateMask(0)])
    return joined.map(one).merge(empty)


def _condition(ee, region, today):
    """(class image 0-3 on farmland, farmland mask, start, end)."""
    end = today
    start = today - dt.timedelta(days=WINDOW_DAYS)
    now = _ndvi_collection(ee, region, ee.Date(start.isoformat()), ee.Date(end.isoformat())).median()
    past = []
    for k in range(1, PAST_YEARS + 1):
        a, b = start.replace(year=start.year - k), end.replace(year=end.year - k)
        if a.year < 2019:
            break
        past.append(_ndvi_collection(ee, region, ee.Date(a.isoformat()), ee.Date(b.isoformat())).median())
    usual = ee.ImageCollection(past).median()
    diff = now.subtract(usual)
    cls = (ee.Image(0).where(diff.gte(BREAKS[0]), 1).where(diff.gte(BREAKS[1]), 2).where(diff.gte(BREAKS[2]), 3)
           .updateMask(diff.mask()))
    # farmland: Dynamic World says "crops" most often over the last 3 months
    dw = (ee.ImageCollection("GOOGLE/DYNAMICWORLD/V1").filterBounds(region)
          .filterDate(ee.Date((today - dt.timedelta(days=90)).isoformat()), ee.Date(today.isoformat()))
          .select("label").mode())
    farm = dw.eq(4)
    return cls.updateMask(farm).clip(region).toByte(), farm.clip(region), start, end


def _region(ee, cache, state, name):
    g_state, g_dist = _gaul_name(ee, cache, state, name)
    if g_dist is not None:
        fc = ee.FeatureCollection(GAUL2).filter(ee.Filter.eq("ADM1_NAME", g_state)).filter(
            ee.Filter.eq("ADM2_NAME", g_dist))
        return fc.geometry(), "boundary"
    loc = places.district(state, name)
    if not loc or not loc.get("bounds"):
        raise LookupError("district not found on the map")
    (s, w), (n, e) = loc["bounds"]
    return ee.Geometry.Rectangle([w, s, e, n]), "box"


def district_layer(state, name, today=None):
    """Map tiles of crop condition for the whole district -> {"tiles", "start", "end", "classes", ...}."""
    from api import live
    today = today or dt.date.today()
    cache = _cache()
    key = f"layer|{state}|{name}|{today.isoformat()}".lower()
    hit = cache.get(key)
    if hit and time.time() - hit["made"] < LAYER_HOURS * 3600:
        return hit
    ee = live._ee()
    region, shape = _region(ee, cache, state, name)
    cls, _, start, end = _condition(ee, region, today)
    mid = cls.getMapId({"min": 0, "max": 3, "palette": PALETTE})
    outline = ee.Image().byte().paint(ee.FeatureCollection([ee.Feature(region)]), 1, 2)
    line = outline.getMapId({"palette": ["1d2b1f"]})
    out = {"tiles": mid["tile_fetcher"].url_format, "outline": line["tile_fetcher"].url_format,
           "start": start.isoformat(), "end": end.isoformat(), "classes": CONDITION,
           "colors": ["#" + c for c in PALETTE], "region": shape, "made": time.time()}
    cache[key] = out
    _save(cache)
    return out


def cached_stats(state, name, today=None):
    """Satellite hectares if they were counted today (the report does not start a slow Earth Engine job)."""
    today = today or dt.date.today()
    return _cache().get(f"stats|{state}|{name}|{today.isoformat()}".lower())


def district_layer_stats(state, name, today=None):
    """Hectares of farmland per condition class, and how much farmland had a clear photo."""
    from api import live
    today = today or dt.date.today()
    cache = _cache()
    key = f"stats|{state}|{name}|{today.isoformat()}".lower()
    if key in cache:
        return cache[key]
    ee = live._ee()
    region, shape = _region(ee, cache, state, name)
    cls, farm, start, end = _condition(ee, region, today)
    ha = ee.Image.pixelArea().divide(1e4)
    by_class = ha.addBands(cls).reduceRegion(
        reducer=ee.Reducer.sum().group(groupField=1, groupName="cls"), geometry=region, scale=60,
        maxPixels=1e10, bestEffort=True, tileScale=4)
    farm_ha = ha.updateMask(farm).reduceRegion(reducer=ee.Reducer.sum(), geometry=region, scale=60,
                                               maxPixels=1e10, bestEffort=True, tileScale=4)
    res = ee.Dictionary({"groups": by_class.get("groups"), "farm": farm_ha.get("area")}).getInfo()
    hectares = {c: 0.0 for c in CONDITION}
    for g in res.get("groups") or []:
        hectares[CONDITION[int(g["cls"])]] = round(float(g["sum"]))
    seen = sum(hectares.values())
    farm_total = float(res.get("farm") or 0)
    out = {"hectares": hectares, "farm_ha": round(farm_total), "seen_ha": round(seen),
           "seen_share": round(seen / farm_total, 2) if farm_total else None,
           "start": start.isoformat(), "end": end.isoformat(), "region": shape}
    cache[key] = out
    _save(cache)
    return out
