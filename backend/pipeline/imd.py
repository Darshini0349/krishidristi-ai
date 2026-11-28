"""
IMD gridded weather (optional, preferred over CHIRPS/ERA5 when present):
rain 0.25° and Tmax/Tmin 1.0° yearly binary files in datasets/imd/<var>/<year>.grd|GRD.

    python run_pipeline.py imd --years 2021 2022
"""
import numpy as np
import pandas as pd

import config

GRIDS = {"rain": (66.5, 6.5, 0.25, 135, 129), "tmax": (67.5, 7.5, 1.0, 31, 31), "tmin": (67.5, 7.5, 1.0, 31, 31)}
NAMES = {"rain": ["{y}.grd", "{y}.GRD", "Rainfall_ind{y}_rfp25.grd"],
         "tmax": ["{y}.GRD", "{y}.grd", "Maxtemp_MaxT_{y}.GRD"],
         "tmin": ["{y}.GRD", "{y}.grd", "Mintemp_MinT_{y}.GRD"]}


def download(years):
    import imdlib as imd
    for var in ("rain", "tmax", "tmin"):
        (config.IMD_DIR / var).mkdir(parents=True, exist_ok=True)
        for y in years:
            if _find(var, y):
                print(f"  {var} {y}: already present")
                continue
            try:
                imd.get_data(var, y, y, fn_format="yearwise", file_dir=str(config.IMD_DIR))
            except Exception as exc:
                print(f"  {var} {y}: download failed ({exc}); download it by hand (links in datasets/README.md)")


def _find(var, year):
    for folder in (config.IMD_DIR / var, config.IMD_DIR):
        for pat in NAMES[var]:
            f = folder / pat.format(y=year)
            if f.exists():
                return f
    return None


def _read(var, year):
    lon0, lat0, step, nlon, nlat = GRIDS[var]
    leap = (year % 4 == 0 and year % 100 != 0) or year % 400 == 0
    days = 366 if leap else 365
    f = _find(var, year)
    if f is None:
        return None
    a = np.fromfile(f, dtype="<f4")
    if a.size != days * nlat * nlon:
        print(f"  {f.name}: unexpected size, skipped")
        return None
    a = a.reshape(days, nlat, nlon).astype(np.float32)
    a[(a < -900) | (a > 99) if var != "rain" else (a < -900)] = np.nan
    return a


def per_period(lat, lon, periods_df):
    """IMD rain sum and Tmax/Tmin mean per 8-day period at points -> dict (N, T) or None if files missing."""
    starts = pd.to_datetime(periods_df["start"])
    years = sorted({d.year for d in starts} | {(d + pd.Timedelta(days=7)).year for d in starts})
    out = {}
    for var in ("rain", "tmax", "tmin"):
        data = {y: _read(var, y) for y in years}
        if any(v is None for v in data.values()):
            return None
        lon0, lat0, step, nlon, nlat = GRIDS[var]
        i = np.clip(np.round((np.asarray(lat) - lat0) / step).astype(int), 0, nlat - 1)
        j = np.clip(np.round((np.asarray(lon) - lon0) / step).astype(int), 0, nlon - 1)
        res = np.full((len(i), len(starts)), np.nan, dtype=np.float32)
        for t, s in enumerate(starts):
            vals = []
            for k in range(8):
                d = s + pd.Timedelta(days=k)
                vals.append(data[d.year][d.dayofyear - 1][i, j])
            v = np.stack(vals)
            res[:, t] = np.nansum(v, 0) if var == "rain" else np.nanmean(v, 0)
        out[var] = res
    print("  using IMD gridded rain and temperature")
    return out
