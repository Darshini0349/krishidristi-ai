"""
8-day crop water balance and irrigation advisory.

  ET0   reference evapotranspiration, Hargreaves (FAO-56 eq. 52) from Tmax/Tmin and latitude
  ETc   = Kc(stage) x ET0                      crop water demand
  Peff  effective rain: 80% up to 75 mm per 8 days, little extra beyond (runoff / deep percolation)
  Soil  a readily-available-water store (RAW) carries surplus rain into the next period
  Deficit = ETc - Peff - soil store                (mm per 8 days)
  ETa/ETc from MODIS actual ET shows whether the crop is already transpiring below demand.
"""
import numpy as np

import config

RAW_MM = 40.0   # readily available soil water held between periods (loam, ~0.5 m roots)
STATUS = ["none", "soon", "now", "urgent"]


def extraterrestrial_radiation_mm(lat_deg, doy):
    """Ra in mm/day equivalent. lat (N,), doy (T,) -> (N, T)."""
    phi = np.deg2rad(np.asarray(lat_deg, dtype=np.float64))[:, None]
    j = np.asarray(doy, dtype=np.float64)[None]
    dr = 1 + 0.033 * np.cos(2 * np.pi * j / 365)
    delta = 0.409 * np.sin(2 * np.pi * j / 365 - 1.39)
    ws = np.arccos(np.clip(-np.tan(phi) * np.tan(delta), -1, 1))
    ra = (24 * 60 / np.pi) * 0.0820 * dr * (ws * np.sin(phi) * np.sin(delta) + np.cos(phi) * np.cos(delta) * np.sin(ws))
    return (0.408 * ra).astype(np.float32)


def et0_period(tmax, tmin, lat, doy, days=8):
    """Hargreaves ET0 summed over an 8-day period (mm). tmax/tmin (N, T) in °C."""
    ra = extraterrestrial_radiation_mm(lat, doy)
    tmean = (tmax + tmin) / 2
    et0 = 0.0023 * (tmean + 17.8) * np.sqrt(np.clip(tmax - tmin, 0, None)) * ra
    return (np.clip(et0, 0, None) * days).astype(np.float32)


def effective_rain(rain):
    r = np.nan_to_num(rain, nan=0.0)
    return np.where(r <= 75, 0.8 * r, 60 + 0.1 * (r - 75)).astype(np.float32)


def balance(kc, et0, rain, stage, et_actual=None, stress_cls=None):
    """
    All (N, T). Returns etc, peff, deficit, store, et_ratio, status (0-3, -1 not applicable),
    gross_mm (irrigation to apply), days_to_next.
    """
    N, T = kc.shape
    etc = (kc * et0).astype(np.float32)
    peff = effective_rain(rain)
    active = (stage >= 1) & (stage <= 4)
    deficit = np.zeros((N, T), dtype=np.float32)
    store_after = np.zeros((N, T), dtype=np.float32)
    store = np.full(N, RAW_MM / 2, dtype=np.float32)
    for t in range(T):
        supply = peff[:, t] + store
        need = np.where(active[:, t], etc[:, t], 0.0)
        deficit[:, t] = np.maximum(need - supply, 0)
        store = np.clip(supply - need, 0, RAW_MM)
        store_after[:, t] = store
    missing = np.isnan(et0) | np.isnan(kc)
    deficit[missing] = np.nan

    et_ratio = None
    if et_actual is not None:
        with np.errstate(invalid="ignore", divide="ignore"):
            et_ratio = np.where(etc > 0.5, et_actual / etc, np.nan).astype(np.float32)

    th = config.IRRIGATION_CLASSES_MM
    status = np.zeros((N, T), dtype=np.int8)
    status[deficit >= th["soon"]] = 1
    status[deficit >= th["now"]] = 2
    status[deficit >= th["urgent"]] = 3
    if stress_cls is not None:
        bump = (stress_cls >= 2) & (status >= 1) & (status < 3)
        status[bump] += 1
    status[~active | np.isnan(deficit)] = -1

    gross = np.where(status >= 1, deficit / config.APPLICATION_EFFICIENCY, 0).astype(np.float32)
    daily_etc = np.maximum(etc / 8.0, 0.1)
    days = np.where(status >= 2, 0, np.clip(np.floor(store_after / daily_etc), 0, 14)).astype(np.int16)
    days = np.where(status == 1, np.minimum(days, 3), days)
    return {"etc": etc, "peff": peff, "deficit": deficit, "store": store_after, "et_ratio": et_ratio,
            "status": status, "gross_mm": gross, "days_to_next": days}


def litres_per_acre(mm):
    return float(mm) * config.LITRES_PER_MM_PER_ACRE
