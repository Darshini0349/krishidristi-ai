"""
Growth-stage-aware moisture stress.

Indicators (0 = worst, 1 = best), each compared with the same crop on the same date:
  VCI  Vegetation Condition Index from NDVI           (vigour)
  WCI  Water Condition Index from NDWI (NIR-SWIR)     (canopy water)
  SMI  Soil Moisture Index from Sentinel-1 VV         (change detection between the season's dry and wet extremes)
  ETR  actual / crop evapotranspiration (MODIS ET vs Kc x ET0), when available

Weights shift with the stage: early on the soil is visible, so radar soil moisture counts more;
at full canopy, NDVI and NDWI count more. The stress score is scaled by how sensitive the
stage is to water shortage (flowering / mid-season is the most sensitive).
"""
import numpy as np

import config

STAGE_WEIGHTS = {  # (VCI, WCI, SMI)
    1: (0.20, 0.30, 0.50),
    2: (0.35, 0.35, 0.30),
    3: (0.45, 0.45, 0.10),
    4: (0.50, 0.40, 0.10),
}
STAGE_KEYS = {1: "initial", 2: "development", 3: "mid", 4: "late"}
CLASSES = ["none", "mild", "moderate", "severe"]


def fit_reference(ndvi, ndwi, crop_idx, stage, n_crops, min_n=20):
    """5th/95th percentiles of NDVI and NDWI per (crop, period) among cropped samples."""
    N, T = ndvi.shape
    ref = np.full((n_crops + 1, T, 4), np.nan, dtype=np.float32)   # last row = all crops
    active = (stage >= 1) & (stage <= 4)
    for t in range(T):
        sel_all = active[:, t]
        if sel_all.sum() >= min_n:
            ref[n_crops, t] = _pcts(ndvi[sel_all, t], ndwi[sel_all, t])
        for c in range(n_crops):
            sel = sel_all & (crop_idx == c)
            if sel.sum() >= min_n:
                ref[c, t] = _pcts(ndvi[sel, t], ndwi[sel, t])
    # fill gaps: crop rows fall back to the all-crop row, then along time
    for c in range(n_crops):
        miss = np.isnan(ref[c, :, 0])
        ref[c, miss] = ref[n_crops, miss]
    for c in range(n_crops + 1):
        for k in range(4):
            col = ref[c, :, k]
            ok = ~np.isnan(col)
            if ok.any() and (~ok).any():
                ref[c, ~ok, k] = np.interp(np.where(~ok)[0], np.where(ok)[0], col[ok])
    return ref


def _pcts(a, b):
    return np.array([np.percentile(a, 5), np.percentile(a, 95), np.percentile(b, 5), np.percentile(b, 95)])


def soil_moisture_index(vv):
    """Change-detection SMI per series: (VV - dry) / (wet - dry), dry/wet = 5th/95th pct over the season."""
    lo = np.nanpercentile(vv, 5, axis=1, keepdims=True)
    hi = np.nanpercentile(vv, 95, axis=1, keepdims=True)
    return np.clip((vv - lo) / np.maximum(hi - lo, 0.5), 0, 1).astype(np.float32)


def assess(ndvi, ndwi, vv, stage, crop_idx, ref, et_ratio=None):
    """
    All inputs (N, T). Returns dict with vci, wci, smi, score (0-1, higher = more stress)
    and cls (0 none, 1 mild, 2 moderate, 3 severe, -1 not applicable).
    """
    N, T = ndvi.shape
    r = ref[np.clip(crop_idx, 0, ref.shape[0] - 1)]                 # (N, T, 4)
    vci = np.clip((ndvi - r[..., 0]) / np.maximum(r[..., 1] - r[..., 0], 0.05), 0, 1)
    wci = np.clip((ndwi - r[..., 2]) / np.maximum(r[..., 3] - r[..., 2], 0.05), 0, 1)
    smi = soil_moisture_index(vv)
    w = np.zeros((N, T, 3), dtype=np.float32)
    sens = np.zeros((N, T), dtype=np.float32)
    for code, weights in STAGE_WEIGHTS.items():
        m = stage == code
        w[m] = weights
        sens[m] = config.STAGE_SENSITIVITY[STAGE_KEYS[code]]
    condition = w[..., 0] * vci + w[..., 1] * wci + w[..., 2] * smi
    if et_ratio is not None:
        etr = np.clip((np.nan_to_num(et_ratio, nan=1.0) - 0.4) / 0.5, 0, 1)
        condition = 0.75 * condition + 0.25 * etr
    score = np.clip((1 - condition) * sens, 0, 1)
    th = config.STRESS_THRESHOLDS
    cls = np.zeros((N, T), dtype=np.int8)
    cls[score >= th["mild"]] = 1
    cls[score >= th["moderate"]] = 2
    cls[score >= th["severe"]] = 3
    active = (stage >= 1) & (stage <= 4)
    cls[~active] = -1
    score = np.where(active, score, np.nan)
    return {"vci": vci.astype(np.float32), "wci": wci.astype(np.float32), "smi": smi,
            "score": score.astype(np.float32), "cls": cls}
