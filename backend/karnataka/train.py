"""
Train one Karnataka crop model per season (Random Forest and XGBoost, the better one is kept).

  - test plots come from different ~5 km blocks than training plots (same rule as the original model)
  - Mandya / Mysuru plots count FOCUS_WEIGHT times in training
  - test results are reported for the whole state AND for Mandya + Mysuru on their own
Saved to outputs/karnataka/ only. The original model in outputs/models/ is never touched.
"""
import json

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.utils.class_weight import compute_sample_weight

import config
from core import features as feats
from core import series
from karnataka import FOCUS_WEIGHT, MIN_PLOTS, N_PERIODS, OUT, SEASONS
from karnataka.extract import GLCM, OPT, SAR, fields_file
from ml import classifier

FEATURES = OPT + SAR


def model_file(season):
    return OUT / f"model_{season}.joblib"


def metrics_file(season):
    return OUT / f"metrics_{season}.json"


def load_fields(season):
    df = pd.read_csv(fields_file(season))
    df = df.drop_duplicates("id", keep="last")
    cube = np.full((len(df), N_PERIODS, len(FEATURES)), np.nan, np.float32)
    for f, n in enumerate(FEATURES):
        for t in range(N_PERIODS):
            col = f"{n}_t{t:02d}"
            if col in df:
                cube[:, t, f] = pd.to_numeric(df[col], errors="coerce").to_numpy(np.float32)
    static = np.stack([pd.to_numeric(df[c], errors="coerce").to_numpy(np.float32) if c in df else
                       np.full(len(df), np.nan, np.float32) for c in GLCM], axis=1)
    return df.reset_index(drop=True), cube, static


def _fit(name, X, y, w):
    if name == "random_forest":
        m = RandomForestClassifier(n_estimators=400, class_weight="balanced_subsample", n_jobs=-1,
                                   random_state=config.RANDOM_STATE)
        m.fit(X, y, sample_weight=w)
        return m
    from xgboost import XGBClassifier
    m = XGBClassifier(n_estimators=500, max_depth=6, learning_rate=0.08, subsample=0.8, colsample_bytree=0.6,
                      tree_method="hist", n_jobs=-1, random_state=config.RANDOM_STATE, eval_metric="mlogloss")
    m.fit(X, y, sample_weight=w)
    return m


def train_season(season):
    df, cube, static = load_fields(season)
    ndvi_seen = (~np.isnan(cube[:, :, FEATURES.index("ndvi")])).sum(1)
    ok = ndvi_seen >= 4                                   # at least 4 clear periods
    counts = df[ok].crop.value_counts()
    classes = sorted(counts[counts >= MIN_PLOTS].index.tolist())
    ok &= df.crop.isin(classes).to_numpy()
    if len(classes) < 2:
        print(f"  {season}: not enough plots (need 2+ crops with {MIN_PLOTS}+ plots each): {counts.to_dict()}")
        return None
    df, cube, static = df[ok].reset_index(drop=True), cube[ok], static[ok]
    focus = df.focus.astype(str).str.lower().isin(["true", "1"]).to_numpy()
    y = np.array([classes.index(c) for c in df.crop])
    prep, fill_values = series.prepare(cube, FEATURES)
    X, names = feats.tabular(prep, FEATURES, static, GLCM)

    tr, te = classifier.split(y, classifier.spatial_groups(df.lat.to_numpy(), df.lon.to_numpy()))
    w = compute_sample_weight("balanced", y[tr]) * np.where(focus[tr], FOCUS_WEIGHT, 1.0)
    results, models = {}, {}
    for name in ("random_forest", "xgboost"):
        try:
            m = _fit(name, X[tr], y[tr], w)
        except ImportError:
            continue
        pred = m.predict(X[te])
        res = classifier.evaluate(y[te], pred, classes)
        ft = focus[te]
        res["focus"] = classifier.evaluate(y[te][ft], pred[ft], classes) if ft.sum() >= 10 else None
        results[name], models[name] = res, m
    # pick on Mandya / Mysuru kappa when there are enough test plots there, else on the whole state
    def score(k):
        r = results[k]
        return (r["focus"]["kappa"] if r["focus"] else r["kappa"], r["kappa"])
    best = max(results, key=score)

    # final model: refit on all plots (test plots included) for use in the app
    w_all = compute_sample_weight("balanced", y) * np.where(focus, FOCUS_WEIGHT, 1.0)
    final = _fit(best, X, y, w_all)
    bundle = {"kind": "tabular", "model": final, "name": best, "classes": classes, "features": FEATURES,
              "n_periods": N_PERIODS, "static_names": GLCM, "feature_names": names, "fill_values": fill_values,
              "season": season, "start": SEASONS[season]}
    OUT.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, model_file(season))
    pts = df[["lat", "lon"]].to_numpy(float)
    np.save(OUT / f"points_{season}.npy", pts)
    summary = {
        "season": season, "best_model": best, "models": results, "classes": classes,
        "plots": int(len(df)), "focus_plots": int(focus.sum()), "n_test": int(len(te)),
        "focus_test": int(focus[te].sum()), "class_counts": df.crop.value_counts().to_dict(),
        "years": sorted(int(v) for v in df.year.unique()),
        "bounds": [[float(df.lat.min()), float(df.lon.min())], [float(df.lat.max()), float(df.lon.max())]],
    }
    metrics_file(season).write_text(json.dumps(summary, indent=1))
    r = results[best]
    fr = r["focus"]
    print(f"  {season}: {len(df)} plots, {len(classes)} crops, best {best}: state accuracy {r['overall_accuracy']:.0%} "
          f"(kappa {r['kappa']:.2f})" + (f", Mandya+Mysuru accuracy {fr['overall_accuracy']:.0%} "
                                         f"on {focus[te].sum()} test plots" if fr else ""))
    return summary


def run(season=None):
    out = {}
    for sn in ([season] if season else list(SEASONS)):
        if not fields_file(sn).exists():
            print(f"  {sn}: no satellite data yet (run: python -m karnataka extract --season {sn})")
            continue
        out[sn] = train_season(sn)
    return out
