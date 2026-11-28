"""Feature vectors for crop classification from multi-temporal optical + SAR series."""
import numpy as np

from core import phenology

PHENO_NAMES = ["sos", "peak_t", "eos", "lgp_days", "peak_ndvi", "base_ndvi", "amp_ndvi", "integral_ndvi"]


def tabular(cube, features, static=None, static_names=()):
    """
    cube (N, T, F) prepared series -> X (N, D), names.
    D = T*F per-period values + per-feature season stats + phenology + texture.
    """
    N, T, F = cube.shape
    cols, names = [], []
    for f, feat in enumerate(features):
        cols.append(cube[:, :, f])
        names += [f"{feat}_t{t:02d}" for t in range(T)]
    stats = np.stack([cube.mean(1), cube.std(1), cube.min(1), cube.max(1)], axis=2)  # (N, F, 4)
    cols.append(stats.reshape(N, F * 4))
    names += [f"{feat}_{s}" for feat in features for s in ("mean", "std", "min", "max")]
    ndvi = cube[:, :, features.index("ndvi")]
    m = phenology.metrics(ndvi)
    pheno = np.stack([m["sos"], m["peak_t"], m["eos"], m["lgp_days"], m["peak"], m["base"], m["amp"], m["integral"]], axis=1)
    cols.append(pheno.astype(np.float32))
    names += PHENO_NAMES
    if static is not None and len(static_names):
        cols.append(np.nan_to_num(static.astype(np.float32)))
        names += list(static_names)
    X = np.concatenate(cols, axis=1).astype(np.float32)
    return np.nan_to_num(X), names


def sequence_stats(cube):
    """Mean/std per feature for normalising sequences for the temporal network."""
    flat = cube.reshape(-1, cube.shape[2])
    return flat.mean(0), flat.std(0) + 1e-6
