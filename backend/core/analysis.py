"""
One analysis chain shared by the area maps and the farmer field lookup, so both always agree:
series -> growth stage -> Kc -> ET0/ETc -> water balance -> stage-aware stress -> irrigation status.
"""
import numpy as np

from core import phenology, stress, water


def run(ndvi, ndwi, vv, crops, crop_idx, ref, lat, doy, wx, stage=None):
    """
    ndvi, ndwi, vv : (N, T) prepared series
    crops          : list of N crop keys;  crop_idx: (N,) index into the class list
    ref            : stress reference from stress.fit_reference
    lat            : (N,) latitude;  doy: (T,) mid-period day of year
    wx             : dict of (N, T): rain, tmax, tmin, et (MODIS actual ET) - any may be None
    stage          : optional (N, T) growth stages to use instead of the NDVI-derived ones
    """
    m = phenology.metrics(ndvi)
    st = phenology.stages(ndvi, m) if stage is None else stage
    kc = phenology.crop_coefficient(st, m["frac"], crops)
    et0 = water.et0_period(wx["tmax"], wx["tmin"], lat, doy) if wx.get("tmax") is not None else np.full(ndvi.shape, np.nan, np.float32)
    rain = wx.get("rain") if wx.get("rain") is not None else np.zeros(ndvi.shape, np.float32)
    first = water.balance(kc, et0, rain, st, wx.get("et"))
    s = stress.assess(ndvi, ndwi, vv, st, crop_idx, ref, first["et_ratio"])
    wb = water.balance(kc, et0, rain, st, wx.get("et"), s["cls"])
    return {"metrics": m, "stage": st, "kc": kc, "et0": et0, "stress": s, "water": wb}