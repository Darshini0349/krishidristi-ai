"""Loads pipeline outputs and answers field lookups for the farmer app (exported map area)."""
import datetime as dt
import json

import numpy as np

import config
from core import advice, analysis, phenology, rotation, special
from core.crops import CROPS
from core.crosscheck import crop_check, fits_landcover
from core.stress import CLASSES as STRESS_CLASSES
from core.water import STATUS, litres_per_acre

AREA = config.OUTPUT_DIR / "area"
M2_PER_ACRE = 4046.86


class NotReady(Exception):
    pass


class Store:
    def __init__(self):
        self.reload()

    def reload(self):
        self.metrics = _json(config.OUTPUT_DIR / "metrics.json")
        self.meta = _json(AREA / "meta.json")
        self.summary = _json(AREA / "summary.json")
        self._arrays = {}
        self._transformer = None

    @property
    def ready(self):
        return {"model": self.metrics is not None, "maps": self.meta is not None}

    def _arr(self, name):
        if name not in self._arrays:
            f = AREA / f"{name}.npy"
            if not f.exists():
                raise NotReady(f"{f.name} missing - run: python run_pipeline.py map")
            self._arrays[name] = np.load(f, mmap_mode="r")
        return self._arrays[name]

    def _xy(self, lat, lon):
        from pyproj import CRS, Transformer
        if self._transformer is None:
            self._transformer = Transformer.from_crs("EPSG:4326", CRS.from_wkt(self.meta["crs"]), always_xy=True)
        return self._transformer.transform(lon, lat)

    def _rowcol_f(self, lat, lon):
        x, y = self._xy(lat, lon)
        a, b, c, d, e, f = self.meta["transform"]
        return (y - f) / e, (x - c) / a

    def _outline_mask(self, points, H, W):
        """Pixels inside the farmer's outline -> (mask, r0, r1, c0, c1) or None if it misses the map."""
        from rasterio.features import geometry_mask
        from rasterio.transform import Affine
        rc = np.array([self._rowcol_f(la, lo) for la, lo in points])
        r0, r1 = int(np.floor(rc[:, 0].min())) - 1, int(np.ceil(rc[:, 0].max())) + 1
        c0, c1 = int(np.floor(rc[:, 1].min())) - 1, int(np.ceil(rc[:, 1].max())) + 1
        r0, r1, c0, c1 = max(r0, 0), min(r1, H), max(c0, 0), min(c1, W)
        if r0 >= r1 or c0 >= c1:
            return None
        ring = [(float(c), float(r)) for r, c in rc] + [(float(rc[0, 1]), float(rc[0, 0]))]
        mask = geometry_mask([{"type": "Polygon", "coordinates": [ring]}], out_shape=(r1 - r0, c1 - c0),
                             transform=Affine.translation(c0, r0), all_touched=True, invert=True)
        return (mask, r0, r1, c0, c1) if mask.any() else None

    def field(self, lat, lon, crop_override=None, shape=None, force=False):
        if self.meta is None:
            raise NotReady("Maps are not ready yet - run the pipeline (train, then map).")
        H, W = self.meta["shape"]
        rf, cf = self._rowcol_f(lat, lon)
        row, col = int(np.floor(rf)), int(np.floor(cf))
        if shape is None and not (0 <= row < H and 0 <= col < W):
            raise KeyError("outside_area")
        top_cls = self._arr("top3_class")
        top_p = self._arr("top3_prob")
        classes = self.meta["classes"]

        if shape is not None:
            win = self._outline_mask(shape["points"], H, W)
            if win is None:
                raise KeyError("outside_area")
            mask, r0, r1, c0, c1 = win
            cls_block = np.asarray(top_cls[0, r0:r1, c0:c1])
            valid = mask & (cls_block >= 0)
            if not valid.any():
                raise KeyError("no_data")
            votes = np.bincount(cls_block[valid], minlength=len(classes)).astype(float)
            share = votes / votes.sum()
            center = int(np.argmax(votes))
            same = valid & (cls_block == center)
            mean_p = float(np.asarray(top_p[0, r0:r1, c0:c1])[same].mean()) / 100
            model_conf = float(share[center] * mean_p)
            top3 = [{"key": classes[i], "p": int(round(share[i] * 100))} for i in np.argsort(-share)[:3] if share[i] > 0]
        else:
            center = int(top_cls[0, row, col])
            if center < 0:
                raise KeyError("no_data")
            r0, r1, c0, c1 = max(row - 1, 0), min(row + 2, H), max(col - 1, 0), min(col + 2, W)
            same = np.asarray(top_cls[0, r0:r1, c0:c1]) == center      # 3x3 pixels of the same crop
            model_conf = float(top_p[0, row, col]) / 100
            top3 = [{"key": classes[int(top_cls[k, row, col])], "p": int(top_p[k, row, col])}
                    for k in range(3) if int(top_cls[k, row, col]) >= 0]

        periods = self.meta["periods"]
        lc = None
        if not force:
            from api import live
            lc = live.landcover(lat, lon, shape, dt.date.fromisoformat(periods[0]["start"]),
                                dt.date.fromisoformat(periods[-1]["end"]))
            if lc is not None and not lc["is_farm"] and not fits_landcover(crop_override, lc):
                return {"not_farm": True, "landcover": lc, "mode": "area", "location": {"lat": lat, "lon": lon}}

        def med(name, scale=None):
            block = np.asarray(self._arr(name)[:, r0:r1, c0:c1], dtype=np.float32)
            if scale:
                block = np.where(block == config.NODATA_INT16, np.nan, block / scale)
            return np.nanmedian(block[:, same], axis=1)[None]

        ndvi = med("series_ndvi", config.SCALE_FACTORS["ndvi"])
        ndwi = med("series_ndwi", config.SCALE_FACTORS["ndwi"])
        vv = med("series_vv", config.SCALE_FACTORS["vv"])
        wx = {k: med(f"wx_{k}") for k in ("rain", "tmax", "tmin", "et")}
        if crop_override:
            crop, conf, source = crop_override, 1.0, "farmer"
        else:
            crop, conf, source = classes[center], model_conf, "model"
        crop_idx = classes.index(crop) if crop in classes else len(classes)
        out = build_report(
            lat=lat, lon=lon, crop=crop, crop_idx=crop_idx, conf=conf, source=source, top3=top3,
            ndvi=ndvi, ndwi=ndwi, vv=vv, wx=wx, ref=np.load(AREA / "stress_ref.npy"),
            doy=np.array(self.meta["mid_doy"]), periods=periods, t=self.meta["advisory_period"],
            season_type=self.meta.get("season_type", config.CURRENT_SEASON_TYPE),
            model_valid=True, area_m2=shape["area_m2"] if shape else None, landcover=lc)
        out["location"].update({"row": row, "col": col})
        out["mode"] = "area"
        return out


def build_report(*, lat, lon, crop, crop_idx, conf, source, top3, ndvi, ndwi, vv, wx, ref, doy, periods, t,
                 season_type, stage=None, model_valid=False, sown_now=False, area_m2=None, landcover=None):
    """Runs the analysis chain for one field (arrays shaped (1, T)) and builds the farmer report."""
    if CROPS.get(crop, {}).get("kind", "field") != "field":
        # trees and pond crops have no seasonal greenness curve: treat them as fully grown all the time
        stage = np.full(ndvi.shape, 3, np.int8)
    res = analysis.run(ndvi, ndwi, vv, [crop], np.array([crop_idx]), ref, np.array([lat]), doy, wx, stage=stage)
    st = int(res["stage"][0, t])
    s_cls = int(res["stress"]["cls"][0, t])
    w = res["water"]
    status = int(w["status"][0, t])
    gross = float(np.nan_to_num(w["gross_mm"][0, t]))
    smi = float(res["stress"]["smi"][0, t])
    rain_now = float(np.nan_to_num(wx["rain"][0, t])) if wx.get("rain") is not None else 0.0
    items = advice.build(crop, conf, st, s_cls, status, gross, int(w["days_to_next"][0, t]), rain_now, smi,
                         config.MIN_CONFIDENCE)
    water_short = s_cls >= 2 or status >= 2
    m = res["metrics"]
    cropped = bool(m["cropped"][0])
    dates = [dt.date.fromisoformat(p["start"]) for p in periods[:t + 1]]
    check = crop_check(crop, source, ndvi[0, :t + 1], dates, cropped and int(m["peak_t"][0]) <= t,
                       min(int(m["peak_t"][0]), t), top3, model_valid, sown_now, landcover)
    litres_acre = round(litres_per_acre(gross), -2)
    acres = area_m2 / M2_PER_ACRE if area_m2 else None

    def clean(a, nd=3):
        return [None if (x is None or np.isnan(x)) else round(float(x), nd) for x in np.asarray(a, dtype=np.float64)]

    def num(x, nd):
        return None if x is None or np.isnan(x) else round(float(x), nd)

    out = {
        "location": {"lat": lat, "lon": lon},
        "advisory_date": periods[t]["start"], "advisory_period": t,
        "crop": {"key": crop, "emoji": CROPS.get(crop, {}).get("emoji", "🌱"), "confidence": round(float(conf), 2),
                 "sure": bool(conf >= config.MIN_CONFIDENCE), "source": source, "top3": top3,
                 "water_need": CROPS.get(crop, {}).get("water")},
        "check": check,
        "stage": {"code": st, "name": phenology.stage_name(st),
                  "sos": periods[int(m["sos"][0])]["start"] if cropped else None,
                  "peak": periods[int(m["peak_t"][0])]["start"] if cropped else None,
                  "progress": round(float(np.clip((t - m["sos"][0]) / max(m["eos"][0] - m["sos"][0], 1), 0, 1)), 2)},
        "stress": {"class": s_cls, "name": STRESS_CLASSES[s_cls] if s_cls >= 0 else "not_applicable",
                   "score": num(res["stress"]["score"][0, t], 2),
                   "vci": num(res["stress"]["vci"][0, t], 2), "wci": num(res["stress"]["wci"][0, t], 2),
                   "smi": num(smi, 2)},
        "water": {"status": status, "name": STATUS[status] if status >= 0 else "not_applicable",
                  "deficit_mm": num(w["deficit"][0, t], 1),
                  "crop_need_mm": num(w["etc"][0, t], 1), "rain_mm": round(rain_now, 1),
                  "apply_mm": round(gross, 1), "apply_cm": round(gross / 10, 1),
                  "litres_per_acre": litres_acre,
                  "litres_field": round(litres_acre * acres, -2) if acres else None,
                  "days_to_next": int(w["days_to_next"][0, t])},
        "advice": items,
        "season_type": season_type, "water_short": bool(water_short),
        "next_crops": rotation.recommend(crop, season_type, water_short),
        "needs_crop": False,
        "series": {"dates": [p["start"] for p in periods], "ndvi": clean(ndvi[0]), "ndwi": clean(ndwi[0]),
                   "vv": clean(vv[0], 2), "smi": clean(res["stress"]["smi"][0], 2),
                   "stress": clean(res["stress"]["score"][0], 2), "stage": res["stage"][0].tolist(),
                   "rain": clean(wx["rain"][0], 1) if wx.get("rain") is not None else [],
                   "etc": clean(w["etc"][0], 1), "deficit": clean(w["deficit"][0], 1),
                   "status": w["status"][0].tolist()},
    }
    return special.adjust(out, crop)


def _json(path):
    return json.loads(path.read_text()) if path.exists() else None
