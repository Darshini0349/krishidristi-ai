"""
Live mode: advice for ANY field in India, not only inside the exported map area.

  satellite  Google Earth Engine, fetched on demand for one point: Sentinel-2 indices (Cloud Score+ masked)
             and Sentinel-1 radar, in 8-day periods over the last ~6 months
  weather    Open-Meteo (free, no key): daily rain and Tmax/Tmin for the same periods, plus the next 7 days'
             forecast (refreshed every day; the satellite part is refreshed every 8-day period)
  crop       the trained model is used only where and when it was trained (near the label fields, late enough
             in the rabi season). Everywhere else the farmer taps their crop.
  analysis   the same chain as the area maps (core.analysis.run)

One-time setup on the PC:   pip install earthengine-api requests      then      earthengine authenticate
"""
import datetime as dt
import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
import requests

import config
from api.store import build_report
from core import forecast, phenology, series
from core.crops import normalise_crop
from core.crosscheck import DW_CLASSES, fits_landcover, landcover_verdict
from core.crops import kind as crop_kind
from ml import classifier
from pipeline import gee_io

EE_PROJECT = getattr(config, "EE_PROJECT", "still-entity-475806-j7")
WINDOW = 24                    # 8-day periods shown (~6 months back from today)
MODEL_PERIODS = 24             # periods the crop model was trained on (rabi, from 16 Oct)
MIN_MODEL_PERIODS = 16         # the model is only asked once this much of the season is visible
MAX_LABEL_KM = 150             # ... and only this close to the fields it was trained on
RABI_START = (10, 16)
INDIA = (6.0, 37.6, 68.0, 97.5)   # lat_min, lat_max, lon_min, lon_max
CLEAR = 0.60                   # Cloud Score+ threshold, same as the export script
OPT = ["ndvi", "evi", "ndwi", "ndre", "swir1"]
SAR = ["vv", "vh", "vhvv"]
GLCM = ["glcm_contrast", "glcm_ent", "glcm_idm", "glcm_savg"]
CACHE = config.OUTPUT_DIR / "live_cache"
STAGE_REF_FILE = config.MODEL_DIR / "stage_ref.npy"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
DAILY = "precipitation_sum,temperature_2m_max,temperature_2m_min"
FORECAST_DAYS = 7
CACHE_DAYS = 30                # saved field data older than this is deleted

_state = {"ee": None, "model": None, "labels": None, "stage_ref": None, "cleaned": False}
LANDCOVER_CACHE = config.OUTPUT_DIR / "landcover_cache.json"


class LiveError(Exception):
    pass


# ------------------------------------------------------------------ periods
def period_grid(today=None):
    """8-day periods on the same grid as the training season (anchored at 16 Oct), last complete one last."""
    today = today or dt.date.today()
    year = today.year if (today.month, today.day) >= RABI_START else today.year - 1
    anchor = dt.date(year, *RABI_START)
    k_last = ((today - dt.timedelta(days=8)) - anchor).days // 8
    ks = list(range(k_last - WINDOW + 1, k_last + 1))
    starts = [anchor + dt.timedelta(days=8 * k) for k in ks]
    return ks, starts


# ------------------------------------------------------------------ Earth Engine
def _ee():
    if _state["ee"] is None:
        try:
            import ee
        except ImportError as exc:
            raise LiveError("Live mode needs Earth Engine: pip install earthengine-api") from exc
        try:
            ee.Initialize(project=EE_PROJECT)
        except Exception as exc:  # noqa: BLE001 - any auth/project problem
            raise LiveError(f"Earth Engine login needed - run: earthengine authenticate  ({str(exc)[:160]})") from exc
        _state["ee"] = ee
    return _state["ee"]


def _region(ee, lat, lon, shape):
    """The farmer's outline (if big enough to hold a few 10 m pixels), else ~3x3 pixels around the point."""
    if shape is not None and shape["area_m2"] >= 300:
        return ee.Geometry.Polygon([[[lo, la] for la, lo in shape["points"]]], None, False)
    return ee.Geometry.Point([lon, lat]).buffer(15)


def _dynamic_world(ee, region, first, last):
    """Mean Dynamic World class probabilities (bands dw_<class>) over the period."""
    empty = ee.ImageCollection([ee.Image.constant([0] * len(DW_CLASSES)).rename(DW_CLASSES).updateMask(0).toFloat()])
    return (ee.ImageCollection("GOOGLE/DYNAMICWORLD/V1").filterBounds(region).filterDate(first, last)
            .select(DW_CLASSES).map(lambda i: ee.Image(i).toFloat()).merge(empty).mean()
            .rename([f"dw_{c}" for c in DW_CLASSES]))


def landcover(lat, lon, shape, start, end):
    """Dynamic World verdict for a field (used for the exported map area). None if Earth Engine is unavailable."""
    key = f"{lat:.4f}_{lon:.4f}_{_shape_key(shape)}_{start}_{end}"
    try:
        cache = json.loads(LANDCOVER_CACHE.read_text())
    except (OSError, ValueError):
        cache = {}
    if key not in cache:
        try:
            ee = _ee()
            region = _region(ee, lat, lon, shape)
            vals = _dynamic_world(ee, region, ee.Date(start.isoformat()), ee.Date(end.isoformat())).reduceRegion(
                reducer=ee.Reducer.mean(), geometry=region, scale=10, maxPixels=1e7, bestEffort=True).getInfo()
        except Exception:  # noqa: BLE001 - no Earth Engine login / network: skip the check
            return None
        cache[key] = vals
        try:
            LANDCOVER_CACHE.parent.mkdir(parents=True, exist_ok=True)
            LANDCOVER_CACHE.write_text(json.dumps(cache))
        except OSError:
            pass
    vals = cache[key]
    return landcover_verdict({c: vals.get(f"dw_{c}") for c in DW_CLASSES})


def _shape_key(shape):
    if shape is None:
        return "pt"
    return hashlib.md5(json.dumps([[round(a, 6), round(b, 6)] for a, b in shape["points"]]).encode()).hexdigest()[:10]


def _satellite(lat, lon, starts, shape=None):
    """-> {band_tNN: value or None} for the optical + radar series, texture and land cover of one field."""
    ee = _ee()
    pt = ee.Geometry.Point([lon, lat])
    region = _region(ee, lat, lon, shape)
    first = ee.Date(starts[0].isoformat())
    last = ee.Date((starts[-1] + dt.timedelta(days=8)).isoformat())

    s2 = (ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED").filterBounds(pt).filterDate(first, last)
          .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 85)))
    csp = ee.ImageCollection("GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED").filterBounds(pt).filterDate(first, last)
    joined = ee.ImageCollection(ee.Join.saveFirst("csp").apply(
        s2, csp, ee.Filter.equals(leftField="system:index", rightField="system:index")))

    def s2_index(img):
        img = ee.Image(img)
        scl = img.select("SCL")
        clear = ee.Image(img.get("csp")).select("cs_cdf").gte(CLEAR).And(
            scl.eq(4).Or(scl.eq(5)).Or(scl.eq(6)).Or(scl.eq(7)))
        r = img.select(["B2", "B4", "B5", "B8", "B8A", "B11"]).divide(10000)
        ndvi = r.normalizedDifference(["B8", "B4"]).rename("ndvi")
        evi = r.expression("2.5 * (N - R) / (N + 6 * R - 7.5 * B + 1)",
                           {"N": r.select("B8"), "R": r.select("B4"), "B": r.select("B2")}).clamp(-1, 1).rename("evi")
        ndwi = r.normalizedDifference(["B8", "B11"]).rename("ndwi")
        ndre = r.normalizedDifference(["B8A", "B5"]).rename("ndre")
        swir1 = r.select("B11").rename("swir1")
        out = ee.Image.cat([ndvi, evi, ndwi, ndre, swir1]).toFloat().updateMask(clear)
        return ee.Image(out.copyProperties(img, ["system:time_start"]))

    def lee(band):
        k = ee.Kernel.square(3)
        mean = band.reduceNeighborhood(ee.Reducer.mean(), k)
        var = band.reduceNeighborhood(ee.Reducer.variance(), k)
        w = ee.Image(1).subtract(ee.Image(1 / 4.4).divide(var.divide(mean.multiply(mean)))).clamp(0, 1)
        return mean.add(w.multiply(band.subtract(mean)))

    def s1_prep(img):
        img = ee.Image(img)
        valid = img.select("VV").gt(-30)
        lin = ee.Image(10).pow(img.select(["VV", "VH"]).divide(10))
        out = lee(lin.select("VV")).rename("vv").addBands(lee(lin.select("VH")).rename("vh")).toFloat().updateMask(valid)
        return ee.Image(out.copyProperties(img, ["system:time_start"]))

    s2i = joined.map(s2_index)
    s1 = (ee.ImageCollection("COPERNICUS/S1_GRD").filterBounds(pt).filterDate(first, last)
          .filter(ee.Filter.eq("instrumentMode", "IW"))
          .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
          .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VH"))
          .map(s1_prep))
    empty_opt = ee.ImageCollection([ee.Image.constant([0] * 5).rename(OPT).updateMask(0).toFloat()])
    empty_sar = ee.ImageCollection([ee.Image.constant([1, 1]).rename(["vv", "vh"]).updateMask(0).toFloat()])

    imgs = []
    for t, d in enumerate(starts):
        a, b = ee.Date(d.isoformat()), ee.Date((d + dt.timedelta(days=8)).isoformat())
        opt = s2i.filterDate(a, b).merge(empty_opt).median()
        sar = s1.filterDate(a, b).merge(empty_sar).mean()
        vv, vh = sar.select("vv").log10().multiply(10), sar.select("vh").log10().multiply(10)
        imgs.append(opt.select(OPT).addBands(ee.Image.cat([vv.rename("vv"), vh.rename("vh"), vh.subtract(vv).rename("vhvv")]))
                    .rename([f"{n}_t{t:02d}" for n in OPT + SAR]))
    nir = (ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED").filterBounds(pt).filterDate(first, last)
           .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 30)).select("B8").median().divide(100).toInt32())
    glcm = (nir.glcmTexture(size=2).select(["B8_contrast", "B8_ent", "B8_idm", "B8_savg"]).rename(GLCM).toFloat())
    stack = ee.Image.cat(imgs).addBands(glcm).addBands(_dynamic_world(ee, region, first, last))
    try:
        return stack.reduceRegion(reducer=ee.Reducer.mean(), geometry=region, scale=10,
                                  maxPixels=1e7, bestEffort=True).getInfo()
    except Exception as exc:  # noqa: BLE001
        raise LiveError(f"Earth Engine request failed: {str(exc)[:200]}") from exc


# ------------------------------------------------------------------ weather
def _weather(lat, lon, starts, today):
    """Open-Meteo daily rain / Tmax / Tmin -> per-period rain sum and mean temperatures (lists of length T)."""
    days = {}
    first = starts[0]
    end = today - dt.timedelta(days=1)
    common = {"latitude": round(lat, 4), "longitude": round(lon, 4), "daily": DAILY, "timezone": "Asia/Kolkata"}
    try:
        r = requests.get(ARCHIVE_URL, params={**common, "start_date": first.isoformat(), "end_date": end.isoformat()},
                         timeout=40)
        r.raise_for_status()
        _collect(r.json().get("daily", {}), days)
        r = requests.get(FORECAST_URL, params={**common, "past_days": 31, "forecast_days": FORECAST_DAYS}, timeout=40)
        r.raise_for_status()
        future = r.json().get("daily", {})
        _collect(future, days, only_missing=True)
    except requests.RequestException as exc:
        raise LiveError(f"Weather service not reachable: {exc}") from exc
    ahead = []
    for i, d in enumerate(future.get("time", [])):
        if d >= today.isoformat():
            ahead.append({"date": d, "rain": future.get("precipitation_sum", [None])[i],
                          "tmax": future.get("temperature_2m_max", [None])[i],
                          "tmin": future.get("temperature_2m_min", [None])[i]})
    rain, tmax, tmin = [], [], []
    for d in starts:
        vals = [days.get((d + dt.timedelta(days=i)).isoformat()) for i in range(8)]
        vals = [v for v in vals if v is not None]
        p = [v[0] for v in vals if v[0] is not None]
        hi = [v[1] for v in vals if v[1] is not None]
        lo = [v[2] for v in vals if v[2] is not None]
        rain.append(float(sum(p) * 8 / len(p)) if len(p) >= 5 else None)
        tmax.append(float(np.mean(hi)) if hi else None)
        tmin.append(float(np.mean(lo)) if lo else None)
    return {"rain": rain, "tmax": tmax, "tmin": tmin, "forecast": ahead[:FORECAST_DAYS]}


def _collect(daily, days, only_missing=False):
    for i, d in enumerate(daily.get("time", [])):
        row = (daily.get("precipitation_sum", [None])[i], daily.get("temperature_2m_max", [None])[i],
               daily.get("temperature_2m_min", [None])[i])
        if all(v is None for v in row):
            continue
        if only_missing and d in days:
            continue
        days[d] = row


# ------------------------------------------------------------------ cached fetch
def _clean_cache():
    """Delete saved field data older than CACHE_DAYS (once per server start)."""
    if _state["cleaned"]:
        return
    _state["cleaned"] = True
    limit = time.time() - CACHE_DAYS * 86400
    for f in CACHE.glob("*.json"):
        try:
            if f.stat().st_mtime < limit:
                f.unlink()
        except OSError:
            pass


def _read(f):
    try:
        return json.loads(f.read_text())
    except (OSError, ValueError):
        return None


def _fetch(lat, lon, starts, today, shape=None):
    """Satellite data (saved per 8-day period) and weather (saved per day), fetched at the same time."""
    CACHE.mkdir(parents=True, exist_ok=True)
    _clean_cache()
    f_sat = CACHE / f"{lat:.4f}_{lon:.4f}_{_shape_key(shape)}_{starts[-1].isoformat()}.json"
    f_wx = CACHE / f"wx_{lat:.3f}_{lon:.3f}_{today.isoformat()}.json"
    sat = _read(f_sat)
    if sat is not None and "sat" in sat:          # files saved by the older version held both parts
        sat = sat["sat"]
    wx = _read(f_wx)
    if sat is not None and wx is not None:
        return {"sat": sat, "wx": wx}
    with ThreadPoolExecutor(max_workers=2) as pool:
        job_sat = pool.submit(_satellite, lat, lon, starts, shape) if sat is None else None
        job_wx = pool.submit(_weather, lat, lon, starts, today) if wx is None else None
        if job_sat is not None:
            sat = job_sat.result()
            f_sat.write_text(json.dumps(sat))
        if job_wx is not None:
            wx = job_wx.result()
            f_wx.write_text(json.dumps(wx))
    return {"sat": sat, "wx": wx}


# ------------------------------------------------------------------ crop model, references
def _model():
    if _state["model"] is None:
        try:
            _state["model"] = classifier.load()
        except FileNotFoundError:
            _state["model"] = False
    return _state["model"] or None


def _near_labels(lat, lon):
    if _state["labels"] is None:
        f = config.PROCESSED_DIR / "labels_clean.csv"
        _state["labels"] = pd.read_csv(f)[["lat", "lon"]].to_numpy(float) if f.exists() else np.zeros((0, 2))
    ll = _state["labels"]
    if not len(ll):
        return False
    p1, p2 = np.radians(lat), np.radians(ll[:, 0])
    a = (np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(np.radians(ll[:, 1] - lon) / 2) ** 2)
    return float(2 * 6371 * np.arcsin(np.sqrt(a.min()))) <= MAX_LABEL_KM


def _stage_reference(classes, feats):
    """NDVI/NDWI 5th-95th percentiles per crop and growth stage, from the labelled training fields."""
    if _state["stage_ref"] is not None:
        return _state["stage_ref"]
    C = len(classes)
    # saved copy (made once on the PC by deploy/prepare_render.py) - the server does not need the big training table
    if STAGE_REF_FILE.exists():
        saved = np.load(STAGE_REF_FILE)
        if saved.shape == (C + 1, 6, 4):
            _state["stage_ref"] = saved
            return saved
    ref = np.full((C + 1, 6, 4), np.nan, np.float32)
    found = False
    try:
        data = gee_io.fields(config.TRAIN_SEASON)
        found = True
        crops = np.array([normalise_crop(c) for c in data["crop"]], dtype=object)
        prep, _ = series.prepare(data["cube"], data["features"])
        ndvi, ndwi = prep[:, :, data["features"].index("ndvi")], prep[:, :, data["features"].index("ndwi")]
        st = phenology.stages(ndvi)
        for s in range(6):
            sel = st == s
            if sel.sum() >= 50:
                ref[C, s] = _pcts(ndvi[sel], ndwi[sel])
            for c, name in enumerate(classes):
                m = sel & (crops == name)[:, None]
                if m.sum() >= 30:
                    ref[c, s] = _pcts(ndvi[m], ndwi[m])
    except Exception:  # noqa: BLE001 - training table missing: fall back to typical ranges
        pass
    fallback = np.array([0.15, 0.80, -0.10, 0.40], np.float32)
    for s in range(6):
        if np.isnan(ref[C, s, 0]):
            ref[C, s] = fallback
    for c in range(C):
        miss = np.isnan(ref[c, :, 0])
        ref[c, miss] = ref[C, miss]
    if found:
        try:
            np.save(STAGE_REF_FILE, ref)
        except OSError:
            pass
    _state["stage_ref"] = ref
    return ref


def _pcts(a, b):
    a, b = a[~np.isnan(a)], b[~np.isnan(b)]
    return np.array([np.percentile(a, 5), np.percentile(a, 95), np.percentile(b, 5), np.percentile(b, 95)])


def _arrays(sat, names, T):
    out = np.full((1, T, len(names)), np.nan, np.float32)
    for f, n in enumerate(names):
        for t in range(T):
            v = sat.get(f"{n}_t{t:02d}")
            if v is not None:
                out[0, t, f] = v
    return out


def _guess_crop(bundle, cube_win, sat, ks, lat, lon):
    """-> (top3 list, reason). reason None means the model is confident."""
    classes = bundle["classes"]
    pos = {k: i for i, k in enumerate(ks)}
    seen = [k for k in range(MODEL_PERIODS) if k in pos]
    if 0 not in pos or len(seen) < MIN_MODEL_PERIODS:
        return [], "early_season"
    if not _near_labels(lat, lon):
        return [], "new_region"
    cube = np.full((1, MODEL_PERIODS, cube_win.shape[2]), np.nan, np.float32)
    for k in seen:
        cube[0, k] = cube_win[0, pos[k]]
    prep, _ = series.prepare(cube, bundle["features"], bundle.get("fill_values"))
    static = None
    if bundle["static_names"]:
        static = np.array([[sat.get(n) if sat.get(n) is not None else 0.0 for n in bundle["static_names"]]], np.float32)
    p = classifier.predict_proba(bundle, prep, static)[0]
    order = np.argsort(-p)[:3]
    top3 = [{"key": classes[i], "p": int(round(p[i] * 100))} for i in order]
    return top3, (None if p[order[0]] >= config.MIN_CONFIDENCE else "unsure")


def _season_type(dates, ndvi_row, cropped):
    d = dates[int(np.nanargmax(ndvi_row))] if cropped else dates[-1]
    return "kharif" if 6 <= d.month <= 10 else "rabi"


# ------------------------------------------------------------------ main entry
def field(lat, lon, crop=None, shape=None, force=False, today=None):
    if not (INDIA[0] <= lat <= INDIA[1] and INDIA[2] <= lon <= INDIA[3]):
        raise KeyError("outside_area")
    today = today or dt.date.today()
    ks, starts = period_grid(today)
    data = _fetch(lat, lon, starts, today, shape)
    sat, wxd = data["sat"], data["wx"]
    ndvi_vals = [sat.get(f"ndvi_t{t:02d}") for t in range(len(starts))]
    ndvi_vals = [v for v in ndvi_vals if v is not None]
    lc = landcover_verdict({c: sat.get(f"dw_{c}") for c in DW_CLASSES},
                           float(np.median(ndvi_vals)) if len(ndvi_vals) >= 4 else None)
    if lc is not None and not lc["is_farm"] and not force and not fits_landcover(crop, lc):
        return {"not_farm": True, "landcover": lc, "mode": "live", "location": {"lat": lat, "lon": lon}}
    bundle = _model()
    feats = bundle["features"] if bundle else OPT + SAR
    classes = bundle["classes"] if bundle else []
    T = len(starts)
    cube = _arrays(sat, feats, T)
    if np.isnan(cube[0, :, feats.index("ndvi")]).all():
        raise KeyError("no_data")
    periods = [{"t": t, "start": d.isoformat(), "end": (d + dt.timedelta(days=7)).isoformat()} for t, d in enumerate(starts)]

    top3, reason = ([], "no_model") if bundle is None else _guess_crop(bundle, cube, sat, ks, lat, lon)
    from karnataka import predict as karnataka_model                    # add-on: Karnataka model (backend/karnataka)
    if reason in ("new_region", "early_season", "no_model"):
        top3, reason = karnataka_model.try_guess(lat, lon, today, shape, top3, reason)
    # add-on: no crop model covers this place yet -> the app says "coming soon" instead of guessing
    detection = "available" if (_near_labels(lat, lon) or karnataka_model.covers(lat, lon)) else "coming_soon"
    source = "model"
    model_valid = reason in (None, "unsure")
    if crop:
        source, conf = "farmer", 1.0
    elif reason is None:
        crop, conf = top3[0]["key"], top3[0]["p"] / 100
    else:
        return {"needs_crop": True, "mode": "live", "reason": reason, "top3": top3, "landcover": lc,
                "crop_detection": detection,
                "location": {"lat": lat, "lon": lon}, "advisory_date": periods[-1]["start"]}

    prep, _ = series.prepare(cube, feats, bundle.get("fill_values") if bundle else None)
    ndvi = prep[:, :, feats.index("ndvi")]
    ndwi = prep[:, :, feats.index("ndwi")]
    vv = prep[:, :, feats.index("vv")]
    m = phenology.metrics(ndvi)
    stage = phenology.stages(ndvi, m)
    t = T - 1
    sown_now = False
    if source == "farmer" and crop != "fallow" and crop_kind(crop) == "field":
        s, peak_age = int(stage[0, t]), t - int(m["peak_t"][0])
        if s in (-1, 0) or (s == 5 and peak_age >= 10 and ndvi[0, t] < 0.35):
            # the farmer says a crop is there but the satellite sees little yet (or only an old, harvested
            # crop): treat it as freshly sown
            stage = stage.copy()
            stage[0, max(t - 1, 0):] = 1
            sown_now = True
    crop_idx = classes.index(crop) if crop in classes else len(classes)
    sref = _stage_reference(classes, feats)
    ref = sref[:, np.clip(stage[0], 0, 5), :]                                # (C+1, T, 4) for this field's stages
    wx = {k: np.array([[np.nan if v is None else v for v in wxd[k]]], np.float32) for k in ("rain", "tmax", "tmin")}
    wx["et"] = None
    doy = np.array([(d + dt.timedelta(days=4)).timetuple().tm_yday for d in starts])
    out = build_report(lat=lat, lon=lon, crop=crop, crop_idx=crop_idx, conf=conf, source=source, top3=top3,
                       ndvi=ndvi, ndwi=ndwi, vv=vv, wx=wx, ref=ref, doy=doy, periods=periods, t=t,
                       season_type=_season_type(starts, ndvi[0], bool(m["cropped"][0])), stage=stage,
                       model_valid=model_valid, sown_now=sown_now, area_m2=shape["area_m2"] if shape else None,
                       landcover=lc)
    forecast.apply(out, wxd.get("forecast"), crop)
    out["crop_detection"] = detection
    if sown_now:
        # young plants look like bare soil from space, so a crop-health score would be a false alarm
        out["stress"] = {"class": -1, "name": "young", "score": None, "vci": None, "wci": None,
                         "smi": out["stress"]["smi"]}
        out["advice"] = [a for a in out["advice"] if not a["code"].startswith("stress_")]
    out["mode"] = "live"
    return out
