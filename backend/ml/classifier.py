"""
Crop-type classifiers: Random Forest, XGBoost, TempCNN and LSTM.
Evaluation uses a spatially grouped hold-out (fields from the same ~5 km block never appear in both
training and test) and reports Overall Accuracy, Cohen's kappa, per-crop precision/recall/F1 and the
confusion matrix. The model with the highest kappa is saved for mapping.
"""
import json
import time

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, cohen_kappa_score, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.utils.class_weight import compute_sample_weight

import config
from core import features as feats

# PyTorch is imported only when a sequence model (TempCNN / LSTM) is trained or used, so the web server
# can run without it when the best model is XGBoost or Random Forest.


def spatial_groups(lat, lon, block_deg=0.05):
    return (np.floor(np.asarray(lat) / block_deg).astype(int) * 100000 + np.floor(np.asarray(lon) / block_deg).astype(int))


def split(y, groups, test_fraction=config.TEST_FRACTION, seed=config.RANDOM_STATE):
    k = max(2, int(round(1 / test_fraction)))
    n_groups = len(np.unique(groups))
    if n_groups < k:   # too few blocks: fall back to a stratified split by field
        groups = np.arange(len(y))
    sgkf = StratifiedGroupKFold(n_splits=k, shuffle=True, random_state=seed)
    tr, te = next(sgkf.split(np.zeros(len(y)), y, groups))
    return tr, te


def evaluate(y_true, y_pred, classes):
    labels = list(range(len(classes)))
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    rep = classification_report(y_true, y_pred, labels=labels, target_names=classes, output_dict=True, zero_division=0)
    return {
        "overall_accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "kappa": round(float(cohen_kappa_score(y_true, y_pred)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "per_class": {c: {k: round(float(v), 4) for k, v in rep[c].items()} for c in classes},
        "confusion_matrix": cm.tolist(),
        "n_test": int(len(y_true)),
    }


def train_all(cube, static, static_names, features, y, classes, lat, lon, models=config.MODELS):
    """cube (N, T, F) prepared; y int class indices. Returns best bundle and all metrics."""
    X, names = feats.tabular(cube, features, static, static_names)
    groups = spatial_groups(lat, lon)
    tr, te = split(y, groups)
    results, bundles = {}, {}
    sw = compute_sample_weight("balanced", y[tr])

    if "random_forest" in models:
        t0 = time.time()
        rf = RandomForestClassifier(n_estimators=400, class_weight="balanced_subsample", n_jobs=-1,
                                    random_state=config.RANDOM_STATE, min_samples_leaf=1)
        rf.fit(X[tr], y[tr])
        res = evaluate(y[te], rf.predict(X[te]), classes)
        res["train_seconds"] = round(time.time() - t0, 1)
        imp = np.argsort(rf.feature_importances_)[::-1][:25]
        res["top_features"] = [{"feature": names[i], "importance": round(float(rf.feature_importances_[i]), 4)} for i in imp]
        results["random_forest"] = res
        bundles["random_forest"] = {"kind": "tabular", "model": rf}

    if "xgboost" in models:
        try:
            from xgboost import XGBClassifier
            t0 = time.time()
            xgb = XGBClassifier(n_estimators=500, max_depth=6, learning_rate=0.08, subsample=0.8,
                                colsample_bytree=0.6, tree_method="hist", n_jobs=-1,
                                random_state=config.RANDOM_STATE, eval_metric="mlogloss")
            xgb.fit(X[tr], y[tr], sample_weight=sw)
            res = evaluate(y[te], xgb.predict(X[te]), classes)
            res["train_seconds"] = round(time.time() - t0, 1)
            results["xgboost"] = res
            bundles["xgboost"] = {"kind": "tabular", "model": xgb}
        except ImportError:
            print("  xgboost not installed - skipping")

    mean, std = feats.sequence_stats(cube[tr])
    seq = ((cube - mean) / std).astype(np.float32)
    for arch in ("tempcnn", "lstm"):
        if arch not in models:
            continue
        from ml import temporal
        t0 = time.time()
        rng = np.random.default_rng(config.RANDOM_STATE)
        perm = rng.permutation(tr)
        nv = max(1, int(0.15 * len(perm)))
        va_i, tr_i = perm[:nv], perm[nv:]
        net = temporal.train(arch, seq[tr_i], y[tr_i], seq[va_i], y[va_i], len(classes), **config.TEMPCNN)
        pred = temporal.predict_proba(net, seq[te]).argmax(1)
        res = evaluate(y[te], pred, classes)
        res["train_seconds"] = round(time.time() - t0, 1)
        results[arch] = res
        bundles[arch] = {"kind": "sequence", "arch": arch, "state_dict": net.state_dict(),
                         "seq_mean": mean, "seq_std": std}

    best = max(results, key=lambda k: (results[k]["kappa"], results[k]["overall_accuracy"]))
    bundle = dict(bundles[best])
    bundle.update({"name": best, "classes": list(classes), "features": list(features), "n_periods": cube.shape[1],
                   "static_names": list(static_names), "feature_names": names})
    return bundle, results, best


def save(bundle, results, best, extra):
    config.MODEL_DIR.mkdir(parents=True, exist_ok=True)
    b = dict(bundle)
    if b["kind"] == "sequence":
        import torch
        torch.save(b.pop("state_dict"), config.MODEL_DIR / "temporal_net.pt")
    joblib.dump(b, config.MODEL_DIR / "crop_classifier.joblib")
    payload = {"best_model": best, "models": results, **extra}
    (config.OUTPUT_DIR / "metrics.json").write_text(json.dumps(payload, indent=1))


def load():
    path = config.MODEL_DIR / "crop_classifier.joblib"
    if not path.exists():
        raise FileNotFoundError("No trained model. Run: python run_pipeline.py train")
    b = joblib.load(path)
    if b["kind"] == "sequence":
        import torch
        from ml import temporal
        sd = torch.load(config.MODEL_DIR / "temporal_net.pt", map_location="cpu", weights_only=False)
        b["net"] = temporal.build(b["arch"], len(b["features"]), b["n_periods"], len(b["classes"]), sd)
    return b


def predict_proba(b, cube, static=None, batch=200_000):
    """cube (N, T, F) prepared -> probabilities (N, C)."""
    out = []
    for s in range(0, len(cube), batch):
        c = cube[s:s + batch]
        if b["kind"] == "tabular":
            st = None if static is None else static[s:s + batch]
            X, _ = feats.tabular(c, b["features"], st, b["static_names"])
            out.append(b["model"].predict_proba(X).astype(np.float32))
        else:
            from ml import temporal
            seq = ((c - b["seq_mean"]) / b["seq_std"]).astype(np.float32)
            out.append(temporal.predict_proba(b["net"], seq))
    return np.concatenate(out)
