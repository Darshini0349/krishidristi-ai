"""
Time-series helpers: parse GEE band names, build (N, T, F) cubes, fill cloud gaps, smooth.
Band naming from the GEE script: <feature>_t<NN> for 8-day period NN, plain <feature> for static bands.
"""
import re

import numpy as np
from scipy.signal import savgol_filter

PERIOD_RE = re.compile(r"^([a-z0-9]+)_t(\d\d)$")


def parse_bands(names):
    """-> (periodic: {feature: {t: name}}, static: [names], n_periods)"""
    periodic, static = {}, []
    for n in names:
        m = PERIOD_RE.match(str(n))
        if m:
            periodic.setdefault(m.group(1), {})[int(m.group(2))] = n
        else:
            static.append(n)
    n_periods = 1 + max((max(d) for d in periodic.values()), default=-1)
    return periodic, static, n_periods


def table_to_cube(df, features, n_periods):
    """DataFrame with <feature>_tNN columns -> float32 array (N, T, F), NaN where missing."""
    out = np.full((len(df), n_periods, len(features)), np.nan, dtype=np.float32)
    for f, feat in enumerate(features):
        for t in range(n_periods):
            col = f"{feat}_t{t:02d}"
            if col in df.columns:
                out[:, t, f] = df[col].to_numpy(dtype=np.float32, na_value=np.nan)
    return out


def fill_gaps_2d(a):
    """Linear interpolation along the last axis of (M, T); edges take the nearest valid value."""
    a = np.asarray(a, dtype=np.float32)
    M, T = a.shape
    valid = ~np.isnan(a)
    idx = np.arange(T)
    prev_i = np.where(valid, idx, -1)
    prev_i = np.maximum.accumulate(prev_i, axis=1)
    next_i = np.where(valid, idx, T)
    next_i = np.minimum.accumulate(next_i[:, ::-1], axis=1)[:, ::-1]
    has_prev, has_next = prev_i >= 0, next_i < T
    pv = np.take_along_axis(a, np.clip(prev_i, 0, T - 1), axis=1)
    nv = np.take_along_axis(a, np.clip(next_i, 0, T - 1), axis=1)
    span = np.maximum(next_i - prev_i, 1)
    w = (idx[None] - prev_i) / span
    out = np.where(valid, a,
                   np.where(has_prev & has_next, pv + (nv - pv) * w,
                            np.where(has_prev, pv, np.where(has_next, nv, np.nan))))
    return out.astype(np.float32)


def fill_gaps(cube, chunk=200_000):
    """(N, T, F) -> gaps filled along T. Series with no data at all stay NaN."""
    N, T, F = cube.shape
    out = np.empty_like(cube)
    flat = np.moveaxis(cube, 1, 2).reshape(N * F, T)
    res = np.empty_like(flat)
    for s in range(0, len(flat), chunk):
        res[s:s + chunk] = fill_gaps_2d(flat[s:s + chunk])
    out[:] = np.moveaxis(res.reshape(N, F, T), 1, 2)
    return out


def smooth(cube, features, optical=("ndvi", "evi", "ndwi", "ndre", "swir1"), sar=("vv", "vh", "vhvv")):
    """Savitzky-Golay (window 5, order 2) on optical indices; 3-period moving average on SAR."""
    out = cube.copy()
    T = cube.shape[1]
    for f, name in enumerate(features):
        series = out[:, :, f]
        if np.isnan(series).all():
            continue
        if name in optical and T >= 5:
            ok = ~np.isnan(series).any(axis=1)
            series[ok] = savgol_filter(series[ok], 5, 2, axis=1)
        elif name in sar and T >= 3:
            pad = np.pad(series, ((0, 0), (1, 1)), mode="edge")
            series[:] = (pad[:, :-2] + pad[:, 1:-1] + pad[:, 2:]) / 3.0
        out[:, :, f] = series
    return out


def align_periods(cube, n_target):
    """Truncate or edge-pad the period axis so two seasons line up."""
    T = cube.shape[1]
    if T == n_target:
        return cube
    if T > n_target:
        return cube[:, :n_target]
    pad = np.repeat(cube[:, -1:], n_target - T, axis=1)
    return np.concatenate([cube, pad], axis=1)


def prepare(cube, features, fill_values=None):
    """Gap-fill, smooth, and replace fully-missing series with dataset medians."""
    c = fill_gaps(cube)
    if fill_values is None:
        fill_values = np.nanmedian(c.reshape(-1, c.shape[2]), axis=0)
        fill_values = np.nan_to_num(fill_values)
    for f in range(c.shape[2]):
        bad = np.isnan(c[:, :, f])
        c[:, :, f][bad] = fill_values[f]
    return smooth(c, features), fill_values
