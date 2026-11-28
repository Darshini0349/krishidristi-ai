"""
Used by the app (api/live.py) for fields in Karnataka when the original model cannot name the crop.
If anything is missing or goes wrong, the app's original answer is returned unchanged.
"""
import datetime as dt
import json

import joblib
import numpy as np

import config
from core import series
from karnataka import MIN_PERIODS, N_PERIODS, NEAR_KM, OUT, SEASONS, enabled, in_karnataka
from ml import classifier

_cache = {}


def _bundle(season):
    if season not in _cache:
        f = OUT / f"model_{season}.joblib"
        p = OUT / f"points_{season}.npy"
        _cache[season] = (joblib.load(f), np.load(p) if p.exists() else None) if f.exists() else None
    return _cache[season]


def reload():
    _cache.clear()


def _near(points, lat, lon):
    if points is None or not len(points):
        return True
    p1, p2 = np.radians(lat), np.radians(points[:, 0])
    a = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(np.radians(points[:, 1] - lon) / 2) ** 2
    return float(2 * 6371 * np.arcsin(np.sqrt(a.min()))) <= NEAR_KM


def current_season(today):
    """-> (season, first day, periods seen) of the most recent season with enough of it visible, or None."""
    best = None
    for name, (m, d) in SEASONS.items():
        if _bundle(name) is None:
            continue
        start = dt.date(today.year, m, d)
        if start > today:
            start = dt.date(today.year - 1, m, d)
        seen = min(((today - dt.timedelta(days=8)) - start).days // 8 + 1, N_PERIODS)
        over = (today - start).days > N_PERIODS * 8 + 45          # that season ended long ago: not this crop
        if seen >= MIN_PERIODS and not over and (best is None or start > best[1]):
            best = (name, start, seen)
    return best


def guess(lat, lon, today, shape=None):
    """-> (top3, reason) like the original model, or None when the Karnataka model has no answer."""
    from api import live
    if not enabled() or not in_karnataka(lat, lon):
        return None
    cur = current_season(today)
    if cur is None:
        return None
    season, start, seen = cur
    bundle, points = _bundle(season)
    if not _near(points, lat, lon):
        return None
    starts = [start + dt.timedelta(days=8 * k) for k in range(seen)]
    sat = live._fetch(lat, lon, starts, today, shape)["sat"]
    cube = np.full((1, N_PERIODS, len(bundle["features"])), np.nan, np.float32)
    cube[:, :seen] = live._arrays(sat, bundle["features"], seen)
    if np.isnan(cube[0, :, bundle["features"].index("ndvi")]).all():
        return None
    prep, _ = series.prepare(cube, bundle["features"], bundle["fill_values"])
    static = np.array([[sat.get(n) if sat.get(n) is not None else 0.0 for n in bundle["static_names"]]], np.float32)
    p = classifier.predict_proba(bundle, prep, static)[0]
    order = np.argsort(-p)[:3]
    top3 = [{"key": bundle["classes"][i], "p": int(round(p[i] * 100))} for i in order]
    return top3, (None if p[order[0]] >= config.MIN_CONFIDENCE else "unsure")


def covers(lat, lon):
    """True when a trained Karnataka model knows this area (any season)."""
    try:
        if not enabled() or not in_karnataka(lat, lon):
            return False
        return any(b is not None and _near(b[1], lat, lon) for b in (_bundle(s) for s in SEASONS))
    except Exception:  # noqa: BLE001
        return False


def try_guess(lat, lon, today, shape, top3, reason):
    """Hook for api/live.py: the Karnataka answer if there is one, else the original (top3, reason)."""
    try:
        res = guess(lat, lon, today, shape)
    except Exception:  # noqa: BLE001 - never break the app because of the add-on
        res = None
    return res if res is not None else (top3, reason)


def summary():
    """Test results of the Karnataka models for the Accuracy page (None when there are none)."""
    out = {}
    for season in SEASONS:
        f = OUT / f"metrics_{season}.json"
        if not f.exists():
            continue
        m = json.loads(f.read_text(encoding="utf-8"))
        best = m["models"][m["best_model"]]
        focus = best.get("focus")
        out[season] = {
            "model": m["best_model"], "plots": m["plots"], "focus_plots": m["focus_plots"], "n_test": m["n_test"],
            "years": m["years"], "classes": m["classes"],
            "overall_accuracy": best["overall_accuracy"], "kappa": best["kappa"], "macro_f1": best["macro_f1"],
            "per_crop": [{"crop": c, "f1": r["f1-score"], "fields": int(r["support"])} for c, r in best["per_class"].items()],
            "focus": None if not focus else {"overall_accuracy": focus["overall_accuracy"], "kappa": focus["kappa"],
                                             "n_test": focus["n_test"]},
        }
    return out or None
