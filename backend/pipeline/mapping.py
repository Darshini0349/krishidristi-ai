"""
Current-season maps for the command area:
crop type (+ confidence), growth stage, moisture stress and irrigation advisory at the advisory period,
plus per-pixel series saved for the farmer field lookup and an area summary for planners.
"""
import json

import numpy as np

import config
from core import analysis, phenology, series, stress
from ml import classifier
from pipeline import gee_io, imd

AREA_DIR = config.OUTPUT_DIR / "area"
STAGE_COLORS = {0: "#d9c8a9", 1: "#c7e59b", 2: "#7cc16b", 3: "#2e8b3d", 4: "#d9a33b", 5: "#9c7a54", -1: None}
STRESS_COLORS = {0: "#2e9e44", 1: "#f2c12e", 2: "#ec7a24", 3: "#c6282b", -1: None}
IRRIGATION_COLORS = {0: "#cfe8c9", 1: "#8ec5f2", 2: "#2f7fd1", 3: "#0b2f75", -1: None}
CROP_PALETTE = ["#2e8b3d", "#e3b505", "#8c510a", "#1f78b4", "#e7298a", "#66a61e", "#d95f02", "#7570b3",
                "#a6761d", "#1b9e77", "#e6ab02", "#666666", "#b2df8a", "#fb9a99", "#cab2d6", "#ffff99",
                "#6a3d9a", "#b15928", "#33a02c", "#fdbf6f", "#a6cee3", "#bc80bd", "#80b1d3", "#ccebc5"]


def crop_colors(classes):
    return {c: ("#b8a07e" if c == "fallow" else CROP_PALETTE[i % len(CROP_PALETTE)]) for i, c in enumerate(classes)}


def _pixel_latlon(rows, cols, transform, crs):
    from pyproj import Transformer
    xs = transform.c + (cols + 0.5) * transform.a + (rows + 0.5) * transform.b
    ys = transform.f + (cols + 0.5) * transform.d + (rows + 0.5) * transform.e
    lon, lat = Transformer.from_crs(crs, "EPSG:4326", always_xy=True).transform(xs, ys)
    return np.asarray(lat), np.asarray(lon), xs, ys


def _weather_at(xs, ys, crs, season, T, lat, lon, periods_df):
    wx = {k: np.full((len(xs), T), np.nan, np.float32) for k in config.WX_BANDS}
    w = gee_io.weather_raster(season)
    if w is not None:
        arr, names, tr, wcrs = w
        if wcrs != crs:
            from pyproj import Transformer
            xs, ys = Transformer.from_crs(crs, wcrs, always_xy=True).transform(xs, ys)
        col = np.clip(((xs - tr.c) / tr.a).astype(int), 0, arr.shape[2] - 1)
        row = np.clip(((ys - tr.f) / tr.e).astype(int), 0, arr.shape[1] - 1)
        periodic, _, _ = series.parse_bands(names)
        for k in config.WX_BANDS:
            for t, name in periodic.get(k, {}).items():
                if t < T:
                    wx[k][:, t] = arr[names.index(name), row, col]
    else:
        print("  warning: no kd_weather file - irrigation advice needs rain and temperature")
    imd_wx = imd.per_period(lat, lon, periods_df)
    if imd_wx is not None:
        for k in ("rain", "tmax", "tmin"):
            ok = ~np.isnan(imd_wx[k])
            wx[k][ok] = imd_wx[k][ok]
    for k in ("tmax", "tmin", "et", "pet"):
        wx[k] = series.fill_gaps_2d(wx[k])
    return wx


def _advisory_period(raw_valid_frac):
    if config.ADVISORY_PERIOD != "latest":
        return int(config.ADVISORY_PERIOD)
    ok = np.where(raw_valid_frac >= 0.2)[0]
    return int(ok[-1]) if len(ok) else len(raw_valid_frac) - 1


def run(chunk=150_000):
    AREA_DIR.mkdir(parents=True, exist_ok=True)
    b = classifier.load()
    classes, feats, T_model = b["classes"], b["features"], b["n_periods"]
    arr, names, transform, crs = gee_io.area(config.CURRENT_SEASON)
    pdf = gee_io.periods(config.CURRENT_SEASON)
    periodic, static_names, T = series.parse_bands(names)
    T_use = min(T, T_model)
    H, W = arr.shape[1:]
    idx = {(f, t): names.index(n) for f, d in periodic.items() for t, n in d.items()}
    ndvi_bands = [idx[("ndvi", t)] for t in range(T) if ("ndvi", t) in idx]
    valid = (arr[ndvi_bands] != config.NODATA_INT16).any(axis=0)
    rows, cols = np.nonzero(valid)
    N = len(rows)
    print(f"  area {H}x{W} pixels, {N} with data, {T} periods (model trained on {T_model})")
    lat, lon, xs, ys = _pixel_latlon(rows, cols, transform, crs)

    def cube_for(sel):
        c = np.full((len(sel), T, len(feats)), np.nan, np.float32)
        for f, feat in enumerate(feats):
            for t in range(T):
                if (feat, t) in idx:
                    c[:, t, f] = gee_io.unscale(arr[idx[(feat, t)], rows[sel], cols[sel]], feat)
        return c

    raw_ndvi_valid = np.array([(arr[idx[("ndvi", t)]][valid] != config.NODATA_INT16).mean() if ("ndvi", t) in idx else 0
                               for t in range(T)])
    adv_t = min(_advisory_period(raw_ndvi_valid), T_use - 1)

    probs_top = np.zeros((N, 3), np.int16)
    probs_val = np.zeros((N, 3), np.float32)
    keep_series = {k: np.zeros((N, T_use), np.float32) for k in ("ndvi", "ndwi", "vv")}
    for s in range(0, N, chunk):
        sel = np.arange(s, min(N, s + chunk))
        c = series.align_periods(cube_for(sel), T_model)
        prep, _ = series.prepare(c, feats, b.get("fill_values"))
        st = None
        if b["static_names"]:
            st = np.stack([gee_io.unscale(arr[names.index(n), rows[sel], cols[sel]], n) if n in names
                           else np.zeros(len(sel), np.float32) for n in b["static_names"]], axis=1)
        p = classifier.predict_proba(b, prep, st)
        top = np.argsort(-p, axis=1)[:, :3]
        probs_top[sel] = top
        probs_val[sel] = np.take_along_axis(p, top, axis=1)
        for k in keep_series:
            keep_series[k][sel] = prep[:, :T_use, feats.index(k)]
        print(f"  classified {min(N, s + chunk)}/{N}")
    crop_idx = probs_top[:, 0].astype(int)

    wx = _weather_at(xs, ys, crs, config.CURRENT_SEASON, T_use, lat, lon, pdf.iloc[:T_use])
    doy = pdf["mid_doy"].to_numpy()[:T_use]

    # stress reference from a sample of pixels
    rng = np.random.default_rng(0)
    samp = rng.choice(N, size=min(N, 300_000), replace=False)
    st_s = phenology.stages(keep_series["ndvi"][samp])
    ref = stress.fit_reference(keep_series["ndvi"][samp], keep_series["ndwi"][samp], crop_idx[samp], st_s, len(classes))

    layers = {k: np.full(N, -1, np.int16) for k in ("stage", "stress", "irrigation", "days")}
    fl = {k: np.full(N, np.nan, np.float32) for k in ("stress_score", "deficit", "gross_mm", "etc", "rain")}
    stress_ts = np.zeros((4, T_use), np.int64)
    irr_ts = np.zeros((4, T_use), np.int64)
    ndvi_crop_sum = np.zeros((len(classes), T_use))
    for s in range(0, N, chunk):
        sel = np.arange(s, min(N, s + chunk))
        crops_sel = [classes[i] for i in crop_idx[sel]]
        res = analysis.run(keep_series["ndvi"][sel], keep_series["ndwi"][sel], keep_series["vv"][sel], crops_sel,
                           crop_idx[sel], ref, lat[sel], doy, {k: wx[k][sel] for k in config.WX_BANDS})
        layers["stage"][sel] = res["stage"][:, adv_t]
        layers["stress"][sel] = res["stress"]["cls"][:, adv_t]
        layers["irrigation"][sel] = res["water"]["status"][:, adv_t]
        layers["days"][sel] = res["water"]["days_to_next"][:, adv_t]
        fl["stress_score"][sel] = res["stress"]["score"][:, adv_t]
        fl["deficit"][sel] = res["water"]["deficit"][:, adv_t]
        fl["gross_mm"][sel] = res["water"]["gross_mm"][:, adv_t]
        fl["etc"][sel] = res["water"]["etc"][:, adv_t]
        fl["rain"][sel] = np.nan_to_num(wx["rain"][sel, adv_t])
        for k in range(4):
            stress_ts[k] += (res["stress"]["cls"] == k).sum(0)
            irr_ts[k] += (res["water"]["status"] == k).sum(0)
        np.add.at(ndvi_crop_sum, crop_idx[sel], keep_series["ndvi"][sel])

    # ------------------------------------------------------------ save rasters + lookup arrays
    def grid(v, fill, dtype):
        g = np.full((H, W), fill, dtype=dtype)
        g[rows, cols] = v
        return g

    crop_grid = grid(crop_idx.astype(np.uint8), 255, np.uint8)
    conf_grid = grid(np.round(probs_val[:, 0] * 100).astype(np.uint8), 0, np.uint8)
    out = {"crop": crop_grid, "confidence": conf_grid,
           "stage": grid(layers["stage"].astype(np.int8), -2, np.int8),
           "stress": grid(layers["stress"].astype(np.int8), -2, np.int8),
           "irrigation": grid(layers["irrigation"].astype(np.int8), -2, np.int8)}
    _write_tifs(out, fl, rows, cols, H, W, transform, crs)
    np.save(AREA_DIR / "top3_class.npy", np.stack([grid(probs_top[:, k].astype(np.int16), -1, np.int16) for k in range(3)]))
    np.save(AREA_DIR / "top3_prob.npy", np.stack([grid(np.round(probs_val[:, k] * 100).astype(np.uint8), 0, np.uint8) for k in range(3)]))
    for k, v in keep_series.items():
        g = np.full((T_use, H, W), config.NODATA_INT16, np.int16)
        g[:, rows, cols] = np.round(v.T * config.SCALE_FACTORS[k]).clip(-32767, 32767).astype(np.int16)
        np.save(AREA_DIR / f"series_{k}.npy", g)
    for k in ("rain", "tmax", "tmin", "et"):
        g = np.full((T_use, H, W), np.nan, np.float16)
        g[:, rows, cols] = wx[k].T.astype(np.float16)
        np.save(AREA_DIR / f"wx_{k}.npy", g)
    np.save(AREA_DIR / "stress_ref.npy", ref)

    bounds_ll = _overlays(out, transform, crs, H, W, classes)
    px_area = abs(transform.a * transform.e)
    counts = np.bincount(crop_idx, minlength=len(classes))
    summary = {
        "advisory_period": adv_t, "advisory_start": str(pdf["start"].iloc[adv_t]),
        "pixel_area_m2": px_area, "n_pixels": int(N),
        "crop_area_ha": {c: round(float(counts[i] * px_area / 1e4), 1) for i, c in enumerate(classes)},
        "stress_area_ha": _class_area(layers["stress"], crop_idx, classes, px_area),
        "irrigation_area_ha": _class_area(layers["irrigation"], crop_idx, classes, px_area),
        "water_needed_m3": round(float(np.nansum(np.where(layers["irrigation"] >= 1, fl["gross_mm"], 0)) / 1000 * px_area), 0),
        "mean_deficit_mm": round(float(np.nanmean(np.where(layers["stage"] >= 1, fl["deficit"], np.nan))), 1),
        "stress_timeline": {"none": stress_ts[0].tolist(), "mild": stress_ts[1].tolist(),
                            "moderate": stress_ts[2].tolist(), "severe": stress_ts[3].tolist()},
        "irrigation_timeline": {"none": irr_ts[0].tolist(), "soon": irr_ts[1].tolist(),
                                "now": irr_ts[2].tolist(), "urgent": irr_ts[3].tolist()},
        "ndvi_by_crop": {c: np.round(ndvi_crop_sum[i] / max(counts[i], 1), 3).tolist() for i, c in enumerate(classes)},
    }
    meta = {"season": config.CURRENT_SEASON, "season_type": config.CURRENT_SEASON_TYPE, "classes": classes,
            "crop_colors": crop_colors(classes), "n_periods": T_use, "advisory_period": adv_t,
            "periods": pdf.iloc[:T_use][["t", "start", "end"]].astype(str).to_dict("records"),
            "mid_doy": doy.tolist(), "shape": [H, W], "transform": list(transform)[:6], "crs": crs.to_wkt(),
            "bounds_latlon": bounds_ll, "model": b["name"]}
    (AREA_DIR / "meta.json").write_text(json.dumps(meta, indent=1))
    (AREA_DIR / "summary.json").write_text(json.dumps(summary, indent=1))
    print(f"  maps written to {AREA_DIR} (advisory period {adv_t}: {pdf['start'].iloc[adv_t]})")


def _class_area(cls, crop_idx, classes, px_area):
    out = {}
    for i, c in enumerate(classes):
        m = crop_idx == i
        out[c] = {str(k): round(float(((cls == k) & m).sum() * px_area / 1e4), 1) for k in range(4)}
    return out


def _write_tifs(out, fl, rows, cols, H, W, transform, crs):
    import rasterio
    for name, g in out.items():
        with rasterio.open(AREA_DIR / f"{name}.tif", "w", driver="GTiff", height=H, width=W, count=1,
                           dtype=g.dtype, crs=crs, transform=transform, compress="deflate") as dst:
            dst.write(g, 1)
    for name, v in fl.items():
        g = np.full((H, W), np.nan, np.float32)
        g[rows, cols] = v
        with rasterio.open(AREA_DIR / f"{name}.tif", "w", driver="GTiff", height=H, width=W, count=1,
                           dtype="float32", crs=crs, transform=transform, compress="deflate", nodata=np.nan) as dst:
            dst.write(g, 1)


def _hex(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def _overlays(out, transform, crs, H, W, classes):
    """Reproject class layers to lat/lon and write coloured PNGs for the web map."""
    from PIL import Image
    from rasterio.warp import Resampling, calculate_default_transform, reproject
    from rasterio.transform import array_bounds
    left, bottom, right, top = array_bounds(H, W, transform)
    dst_tr, dw, dh = calculate_default_transform(crs, "EPSG:4326", W, H, left, bottom, right, top)
    cc = crop_colors(classes)
    palettes = {
        "crop": {i: cc[c] for i, c in enumerate(classes)},
        "stage": STAGE_COLORS, "stress": STRESS_COLORS, "irrigation": IRRIGATION_COLORS,
    }
    for name, pal in palettes.items():
        src = out[name].astype(np.int16)
        nodata = 255 if name == "crop" else -2
        dst = np.full((dh, dw), nodata, np.int16)
        reproject(src, dst, src_transform=transform, src_crs=crs, dst_transform=dst_tr, dst_crs="EPSG:4326",
                  resampling=Resampling.nearest, src_nodata=nodata, dst_nodata=nodata)
        rgba = np.zeros((dh, dw, 4), np.uint8)
        for k, col in pal.items():
            if col is None:
                continue
            m = dst == k
            rgba[m, :3] = _hex(col)
            rgba[m, 3] = 230
        Image.fromarray(rgba, "RGBA").save(AREA_DIR / f"{name}.png")
    b = array_bounds(dh, dw, dst_tr)
    return [[b[1], b[0]], [b[3], b[2]]]   # [[south, west], [north, east]]
