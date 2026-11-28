"""
Phenology from smoothed NDVI series: start of season (SOS), peak, end of season (EOS),
length of growing period, and the growth stage of every 8-day period.

Stages follow FAO-56: initial -> development -> mid-season -> late season.
"""
import numpy as np

from core.crops import kc_values

STAGES = ["pre_sowing", "initial", "development", "mid", "late", "harvested"]
NO_CROP = -1
MIN_AMPLITUDE = 0.15
MIN_PEAK = 0.35


def metrics(ndvi):
    """ndvi (N, T) -> dict of arrays (N,)."""
    N, T = ndvi.shape
    base = np.nanpercentile(ndvi, 10, axis=1)
    peak_t = np.nanargmax(ndvi, axis=1)
    peak = ndvi[np.arange(N), peak_t]
    amp = peak - base
    frac = (ndvi - base[:, None]) / np.maximum(amp[:, None], 1e-6)
    t = np.arange(T)[None]
    before = t <= peak_t[:, None]
    after = t >= peak_t[:, None]
    # SOS: last period before the peak still below 20% of amplitude, +1
    low_before = np.where(before & (frac < 0.2), t, -1).max(axis=1)
    sos = np.clip(low_before + 1, 0, T - 1)
    # EOS: first period after the peak that drops below 30% of amplitude
    low_after = np.where(after & (frac < 0.3), t, T).min(axis=1)
    eos = np.clip(low_after, 0, T - 1)
    cropped = (amp >= MIN_AMPLITUDE) & (peak >= MIN_PEAK)
    integral = np.clip(ndvi - base[:, None], 0, None).sum(axis=1)
    return {"base": base, "peak": peak, "peak_t": peak_t, "amp": amp, "sos": sos, "eos": eos,
            "lgp_days": (eos - sos) * 8, "integral": integral, "cropped": cropped, "frac": frac}


def stages(ndvi, m=None):
    """Growth stage code per period, (N, T). -1 where the pixel/field shows no crop."""
    m = m or metrics(ndvi)
    N, T = ndvi.shape
    t = np.arange(T)[None]
    f = m["frac"]
    peak_t, sos, eos = m["peak_t"][:, None], m["sos"][:, None], m["eos"][:, None]
    st = np.full((N, T), 3, dtype=np.int8)                       # mid by default
    rising = t <= peak_t
    st[rising & (f < 0.85)] = 2                                   # development
    st[rising & (f < 0.40)] = 1                                   # initial
    st[(t > peak_t) & (f < 0.85)] = 4                             # late
    st[t < sos] = 0                                               # not sown yet
    st[t > eos] = 5                                               # harvested
    st[~m["cropped"]] = NO_CROP
    return st


def crop_coefficient(stage, frac, crops):
    """Kc per period following the FAO-56 curve. stage/frac (N, T), crops: list of N crop keys."""
    kc = np.array([kc_values(c) for c in crops], dtype=np.float32)       # (N, 3)
    ini, mid, end = kc[:, 0:1], kc[:, 1:2], kc[:, 2:3]
    dev_prog = np.clip((frac - 0.40) / 0.45, 0, 1)
    late_prog = np.clip((0.85 - frac) / 0.55, 0, 1)
    out = np.zeros(stage.shape, dtype=np.float32)
    out = np.where(stage == 1, ini, out)
    out = np.where(stage == 2, ini + (mid - ini) * dev_prog, out)
    out = np.where(stage == 3, mid, out)
    out = np.where(stage == 4, mid + (end - mid) * late_prog, out)
    return out.astype(np.float32)


def stage_name(code):
    return "no_crop" if code < 0 else STAGES[int(code)]
