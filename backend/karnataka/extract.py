"""
Satellite series for every labelled Karnataka plot, from Google Earth Engine.

For each plot: 24 periods of 8 days from its season start (Sentinel-2 ndvi, evi, ndwi, ndre, swir1 with the same
Cloud Score+ mask, Sentinel-1 vv, vh, vh-vv with the same speckle filter) + 4 texture values. The band maths is the
same as the app's live mode (api/live.py) so the model sees the same numbers in training and in the app;
`python -m karnataka check` compares the two on a few plots.

Plots are sent in small groups of nearby plots (one request each) and saved as they finish, so the job can be
stopped and started again: plots already in fields_<season>.csv are skipped.
"""
import datetime as dt
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import numpy as np
import pandas as pd

from api import live
from karnataka import DATA, LABELS, N_PERIODS, SEASONS

BATCH = 120          # plots per Earth Engine request
WORKERS = 4          # requests at the same time
OPT, SAR, GLCM, CLEAR = live.OPT, live.SAR, live.GLCM, live.CLEAR


def season_starts(season, year):
    m, d = SEASONS[season]
    y = year + 1 if season == "summer" else year        # summer of the 2021-22 crop year starts in Feb 2022
    first = dt.date(y, m, d)
    return [first + dt.timedelta(days=8 * k) for k in range(N_PERIODS)]


def fields_file(season):
    return DATA / f"fields_{season}.csv"


def columns():
    return [f"{n}_t{t:02d}" for t in range(N_PERIODS) for n in OPT + SAR] + GLCM


def _stack(ee, area, starts):
    """Same image as live._satellite builds for one field, here for an area holding many plots."""
    first = ee.Date(starts[0].isoformat())
    last = ee.Date((starts[-1] + dt.timedelta(days=8)).isoformat())
    s2 = (ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED").filterBounds(area).filterDate(first, last)
          .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 85)))
    csp = ee.ImageCollection("GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED").filterBounds(area).filterDate(first, last)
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
    s1 = (ee.ImageCollection("COPERNICUS/S1_GRD").filterBounds(area).filterDate(first, last)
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
    nir = (ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED").filterBounds(area).filterDate(first, last)
           .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 30)).select("B8").median().divide(100).toInt32())
    glcm = nir.glcmTexture(size=2).select(["B8_contrast", "B8_ent", "B8_idm", "B8_savg"]).rename(GLCM).toFloat()
    return ee.Image.cat(imgs).addBands(glcm)


def _batch(ee, rows, starts):
    """-> list of dicts (id + band values) for nearby plots of one season and year."""
    feats = [ee.Feature(ee.Geometry.Point([float(r.lon), float(r.lat)]).buffer(15), {"kd_id": int(r.id)})
             for r in rows.itertuples()]
    fc = ee.FeatureCollection(feats)
    img = _stack(ee, fc.geometry().bounds(), starts)
    res = img.reduceRegions(collection=fc, reducer=ee.Reducer.mean(), scale=10, tileScale=4).getInfo()
    out = []
    for f in res["features"]:
        p = f["properties"]
        out.append({"id": p.pop("kd_id"), **p})
    return out


def _groups(df):
    """Nearby plots of the same season and year together (sorted on a ~10 km grid), in BATCH-sized pieces."""
    df = df.assign(cell=(np.floor(df.lat / 0.1) * 1000 + np.floor(df.lon / 0.1)))
    for (_, year), g in df.groupby(["season", "year"]):
        g = g.sort_values(["cell", "lat", "lon"])
        for s in range(0, len(g), BATCH):
            yield int(year), g.iloc[s:s + BATCH]


def run(season=None, limit=None, focus_only=False):
    labels = pd.read_csv(LABELS)
    seasons = [season] if season else sorted(labels.season.unique())
    ee = live._ee()
    for sn in seasons:
        todo = labels[labels.season == sn]
        if focus_only:
            todo = todo[todo.focus]
        out_file = fields_file(sn)
        done = pd.read_csv(out_file, usecols=["id"])["id"].tolist() if out_file.exists() else []
        todo = todo[~todo.id.isin(done)]
        if limit:
            todo = todo.head(limit)
        if todo.empty:
            print(f"  {sn}: nothing left to fetch ({len(done)} plots done)")
            continue
        # Mandya / Mysuru plots first, so a short run is already useful for them
        todo = pd.concat([todo[todo.focus], todo[~todo.focus]])
        jobs = list(_groups(todo))
        print(f"  {sn}: {len(todo)} plots in {len(jobs)} requests ({len(done)} already done)")
        t0, n_ok, n_fail = time.time(), 0, 0
        meta_cols = ["id", "lat", "lon", "crop", "season", "year", "district", "taluk", "hobli", "focus"]
        with ThreadPoolExecutor(max_workers=WORKERS) as pool:
            futures = {pool.submit(_batch, ee, rows, season_starts(sn, year)): rows for year, rows in jobs}
            for i, fut in enumerate(as_completed(futures), 1):
                rows = futures[fut]
                try:
                    vals = pd.DataFrame(fut.result())
                except Exception as exc:  # noqa: BLE001 - one bad request must not stop the rest
                    n_fail += len(rows)
                    print(f"    request failed ({len(rows)} plots): {str(exc)[:120]}")
                    continue
                part = rows[meta_cols].merge(vals, on="id", how="left").reindex(columns=meta_cols + columns())
                part.to_csv(out_file, mode="a", header=not out_file.exists(), index=False)
                n_ok += len(part)
                if i % 5 == 0 or i == len(jobs):
                    print(f"    {i}/{len(jobs)} requests, {n_ok} plots saved, {(time.time() - t0) / 60:.1f} min")
        print(f"  {sn}: saved {n_ok} plots, {n_fail} failed -> {out_file}")


def check(n=3):
    """Compare this batch extraction with the app's own live extraction on a few plots (should match closely)."""
    labels = pd.read_csv(LABELS)
    ee = live._ee()
    rows = labels.sample(min(n, len(labels)), random_state=1)
    for r in rows.itertuples():
        starts = season_starts(r.season, int(r.year))
        batch = _batch(ee, labels[labels.id == r.id], starts)[0]
        one = live._satellite(float(r.lat), float(r.lon), starts)
        diffs = [abs(batch[k] - one[k]) for k in columns() if batch.get(k) is not None and one.get(k) is not None]
        print(f"  plot {r.id} ({r.crop}, {r.season} {r.year}): {len(diffs)} values compared, "
              f"largest difference {max(diffs) if diffs else float('nan'):.4f}")
