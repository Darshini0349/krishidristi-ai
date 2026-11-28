"""
Ground-truth crop labels -> clean point table + an upload file for Earth Engine.

Sources (any combination, all found automatically under datasets/labels/):
  * AgriFieldNet chips: folders with raster_labels.tif + field_ids.tif
  * CSV files: columns lat/latitude, lon/longitude, crop  (optional: id, date)
  * GeoJSON files: Point or Polygon features with a "crop" property
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

import config
from core.crops import AGRIFIELDNET_CODES, normalise_crop


def from_agrifieldnet(root):
    import rasterio
    from pyproj import Transformer
    rows = []
    for lab in sorted(Path(root).rglob("raster_labels.tif")):
        fid_path = lab.with_name("field_ids.tif")
        if not fid_path.exists():
            continue
        with rasterio.open(lab) as src:
            crop = src.read(1)
            transform, crs = src.transform, src.crs
        with rasterio.open(fid_path) as src:
            fid = src.read(1)
        to_ll = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)
        chip = lab.parent.name.split("_")[-1]
        for f in np.unique(fid[fid > 0]):
            m = (fid == f) & (crop > 0)
            n = int(m.sum())
            if n < config.AGRIFIELDNET_MIN_PIXELS:
                continue
            codes, counts = np.unique(crop[m], return_counts=True)
            code = int(codes[np.argmax(counts)])
            key = AGRIFIELDNET_CODES.get(code)
            if key is None:
                continue
            rr, cc = np.nonzero(m)
            k = np.argmin((rr - rr.mean()) ** 2 + (cc - cc.mean()) ** 2)    # field pixel nearest the centre
            x, y = transform * (cc[k] + 0.5, rr[k] + 0.5)
            lon, lat = to_ll.transform(x, y)
            rows.append({"id": f"afn_{int(f)}", "crop": key, "lat": round(lat, 6), "lon": round(lon, 6),
                         "n_pixels": n, "source": "agrifieldnet", "group": chip})
    return pd.DataFrame(rows)


def from_csv(path):
    df = pd.read_csv(path)
    cols = {c.lower().strip(): c for c in df.columns}
    lat = cols.get("lat") or cols.get("latitude")
    lon = cols.get("lon") or cols.get("lng") or cols.get("longitude")
    crop = cols.get("crop") or cols.get("crop_type") or cols.get("crop_name")
    if not (lat and lon and crop):
        raise ValueError(f"{path.name}: needs lat, lon and crop columns")
    out = pd.DataFrame({"lat": df[lat].astype(float), "lon": df[lon].astype(float), "crop_raw": df[crop].astype(str)})
    out["id"] = df[cols["id"]].astype(str) if "id" in cols else [f"{path.stem}_{i}" for i in range(len(df))]
    out["date"] = df[cols["date"]] if "date" in cols else None
    out["source"] = path.name
    return out


def from_geojson(path):
    gj = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = []
    for i, f in enumerate(gj.get("features", [])):
        props, geom = f.get("properties") or {}, f.get("geometry") or {}
        crop = props.get("crop") or props.get("Crop") or props.get("crop_type")
        if crop is None or not geom:
            continue
        coords = geom.get("coordinates")
        if geom.get("type") == "Point":
            lon, lat = coords[:2]
        else:
            ring = coords[0] if geom.get("type") == "Polygon" else coords[0][0]
            arr = np.array(ring)[:, :2]
            lon, lat = arr[:, 0].mean(), arr[:, 1].mean()
        rows.append({"id": str(props.get("id", f"{Path(path).stem}_{i}")), "lat": float(lat), "lon": float(lon),
                     "crop_raw": str(crop), "date": props.get("date"), "source": Path(path).name})
    return pd.DataFrame(rows)


def build():
    parts = []
    afn_dirs = [p for p in config.LABELS_DIR.rglob("raster_labels.tif")]
    if afn_dirs:
        afn = from_agrifieldnet(config.LABELS_DIR)
        print(f"  AgriFieldNet: {len(afn)} fields")
        parts.append(afn)
    for p in sorted(config.LABELS_DIR.rglob("*.csv")):
        try:
            d = from_csv(p)
        except ValueError as exc:
            print(f"  skipped {exc}")
            continue
        d["crop"] = d["crop_raw"].map(normalise_crop)
        unknown = sorted(set(d.loc[d["crop"].isna(), "crop_raw"]))
        if unknown:
            print(f"  {p.name}: unknown crop names skipped -> {unknown} (add them to ALIASES in core/crops.py)")
        print(f"  {p.name}: {d['crop'].notna().sum()} fields")
        parts.append(d.dropna(subset=["crop"]))
    for p in sorted(list(config.LABELS_DIR.rglob("*.geojson")) + list(config.LABELS_DIR.rglob("*.json"))):
        if p.name.endswith("stac.json") or p.name == "collection.json":
            continue
        d = from_geojson(p)
        if d.empty:
            continue
        d["crop"] = d["crop_raw"].map(normalise_crop)
        print(f"  {p.name}: {d['crop'].notna().sum()} fields")
        parts.append(d.dropna(subset=["crop"]))
    if not parts:
        raise SystemExit(f"No labels found in {config.LABELS_DIR}. See datasets/README.md.")

    df = pd.concat(parts, ignore_index=True)
    df = df.drop_duplicates(subset=["lat", "lon", "crop"])
    if "group" not in df:
        df["group"] = None
    counts = df["crop"].value_counts()
    keep = counts[counts >= config.MIN_SAMPLES_PER_CLASS].index
    dropped = counts[counts < config.MIN_SAMPLES_PER_CLASS]
    if len(dropped):
        print(f"  dropped (fewer than {config.MIN_SAMPLES_PER_CLASS} fields): {dropped.to_dict()}")
    df = df[df["crop"].isin(keep)]
    if df.empty:
        raise SystemExit(f"No crop has at least {config.MIN_SAMPLES_PER_CLASS} labelled fields - collect more labels "
                         "or lower MIN_SAMPLES_PER_CLASS in config.py.")
    idx = []
    for _, g in df.groupby("crop"):
        idx += list(g.sample(min(len(g), config.MAX_SAMPLES_PER_CLASS), random_state=config.RANDOM_STATE).index)
    df = df.loc[sorted(idx)].reset_index(drop=True)
    config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    df[["id", "crop", "lat", "lon", "source", "group"]].to_csv(config.PROCESSED_DIR / "labels_clean.csv", index=False)
    gee = df[["id", "crop"]].copy()
    gee["latitude"], gee["longitude"] = df["lat"], df["lon"]
    gee.to_csv(config.PROCESSED_DIR / "labels_for_gee.csv", index=False)
    print(f"  {len(df)} labelled fields, {df['crop'].nunique()} crops: {df['crop'].value_counts().to_dict()}")
    print(f"  upload {config.PROCESSED_DIR / 'labels_for_gee.csv'} to Earth Engine as an asset (see datasets/README.md)")
    return df
