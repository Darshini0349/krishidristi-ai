"""Readers for the files exported by gee/krishidrishti_export.js."""
import json

import numpy as np
import pandas as pd

import config
from core import series


def _one(pattern):
    files = sorted(config.GEE_DIR.glob(pattern))
    return files


def periods(season):
    f = config.GEE_DIR / f"kd_periods_{season}.csv"
    if not f.exists():
        raise FileNotFoundError(f"Missing {f.name} in datasets/gee/ (exported by the GEE script).")
    df = pd.read_csv(f).sort_values("t").reset_index(drop=True)
    start = pd.to_datetime(df["start"])
    df["mid_doy"] = (start + pd.Timedelta(days=4)).dt.dayofyear
    return df


def fields(season):
    """kd_fields_<season>.csv -> dict with ids, crop, lat, lon, cube (N,T,F), weather (N,T,5), static (N,S)."""
    f = config.GEE_DIR / f"kd_fields_{season}.csv"
    if not f.exists():
        raise FileNotFoundError(f"Missing {f.name} in datasets/gee/. Run the GEE script with RUN_FIELDS = true.")
    df = pd.read_csv(f, low_memory=False)
    periodic, static, T = series.parse_bands(df.columns)
    feats = [b for b in config.OPT_BANDS + config.SAR_BANDS if b in periodic]
    missing = [b for b in config.OPT_BANDS + config.SAR_BANDS if b not in periodic]
    if missing:
        print(f"  warning: bands not in the export: {missing}")
    cube = series.table_to_cube(df, feats, T)
    wx = series.table_to_cube(df, config.WX_BANDS, T)
    st_names = [s for s in config.TEXTURE_BANDS if s in df.columns]
    stat = df[st_names].to_numpy(dtype=np.float32) if st_names else None
    lat, lon = _coords(df)
    return {"df": df, "id": df["id"].astype(str).to_numpy() if "id" in df else np.arange(len(df)).astype(str),
            "crop": df["crop"].astype(str).to_numpy() if "crop" in df else None,
            "lat": lat, "lon": lon, "cube": cube, "features": feats, "weather": wx,
            "static": stat, "static_names": st_names, "n_periods": T}


def _coords(df):
    if "latitude" in df and "longitude" in df:
        return df["latitude"].to_numpy(float), df["longitude"].to_numpy(float)
    if ".geo" in df:
        pts = [json.loads(g)["coordinates"] if isinstance(g, str) else [np.nan, np.nan] for g in df[".geo"]]
        arr = np.array([p[:2] if isinstance(p[0], (int, float)) else np.array(p).reshape(-1, 2).mean(0) for p in pts])
        return arr[:, 1].astype(float), arr[:, 0].astype(float)
    lab = config.PROCESSED_DIR / "labels_clean.csv"
    if lab.exists() and "id" in df:
        ll = pd.read_csv(lab).set_index("id")
        j = ll.reindex(df["id"].astype(str))
        return j["lat"].to_numpy(float), j["lon"].to_numpy(float)
    raise ValueError("Cannot find field coordinates (.geo or latitude/longitude columns).")


def area(season):
    """Merge kd_area_<season>*.tif tiles -> int16 array (B, H, W), band names, transform, crs."""
    import rasterio
    from rasterio.merge import merge
    tiles = [p for p in _one(f"kd_area_{season}*.tif") if "bands" not in p.name]
    if not tiles:
        raise FileNotFoundError(f"No kd_area_{season}*.tif in datasets/gee/. Run the GEE script with RUN_AREA = true.")
    names_file = config.GEE_DIR / f"kd_area_bands_{season}.csv"
    if not names_file.exists():
        raise FileNotFoundError(f"Missing {names_file.name} (band names of the area stack).")
    names = pd.read_csv(names_file)["bands"].iloc[0].split(",")
    srcs = [rasterio.open(t) for t in tiles]
    if len(srcs) == 1:
        arr, transform = srcs[0].read(), srcs[0].transform
    else:
        arr, transform = merge(srcs, nodata=config.NODATA_INT16)
    crs = srcs[0].crs
    for s in srcs:
        s.close()
    if arr.shape[0] != len(names):
        raise ValueError(f"Area stack has {arr.shape[0]} bands but the names file lists {len(names)}.")
    return arr, names, transform, crs


def weather_raster(season):
    """kd_weather_<season>.tif -> float array (B, h, w), names, transform, crs (or None)."""
    import rasterio
    f = config.GEE_DIR / f"kd_weather_{season}.tif"
    nf = config.GEE_DIR / f"kd_weather_bands_{season}.csv"
    if not f.exists() or not nf.exists():
        return None
    with rasterio.open(f) as src:
        arr = src.read().astype(np.float32)
        tr, crs = src.transform, src.crs
    arr[arr <= config.NODATA_WEATHER + 1] = np.nan
    names = pd.read_csv(nf)["bands"].iloc[0].split(",")
    return arr, names, tr, crs


def unscale(arr_int16, base):
    a = arr_int16.astype(np.float32)
    a[arr_int16 == config.NODATA_INT16] = np.nan
    return a / config.SCALE_FACTORS[base]
