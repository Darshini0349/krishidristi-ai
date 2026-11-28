"""Train crop classifiers on the labelled training season and save the best one."""
import numpy as np

import config
from core import series
from core.crops import normalise_crop
from ml import classifier
from pipeline import gee_io


def run(models=None):
    data = gee_io.fields(config.TRAIN_SEASON)
    if data["crop"] is None:
        raise SystemExit("kd_fields file has no 'crop' column - export it with your labels asset.")
    crops = np.array([normalise_crop(c) for c in data["crop"]], dtype=object)
    cube = data["cube"]
    has_data = ~np.isnan(cube).all(axis=(1, 2))
    keep = (crops != None) & has_data  # noqa: E711
    counts = {c: int((crops[keep] == c).sum()) for c in set(crops[keep])}
    valid_classes = sorted([c for c, n in counts.items() if n >= config.MIN_SAMPLES_PER_CLASS])
    keep &= np.isin(crops, valid_classes)
    print(f"  {keep.sum()} fields with satellite data, {len(valid_classes)} crops: "
          f"{ {c: counts[c] for c in valid_classes} }")
    if len(valid_classes) < 2:
        raise SystemExit("Need at least 2 crops with enough labelled fields to train.")

    prepared, fill_values = series.prepare(cube[keep], data["features"])
    static = data["static"][keep] if data["static"] is not None else None
    y = np.array([valid_classes.index(c) for c in crops[keep]])
    bundle, results, best = classifier.train_all(prepared, static, data["static_names"], data["features"], y,
                                                 valid_classes, data["lat"][keep], data["lon"][keep],
                                                 models or config.MODELS)
    bundle["fill_values"] = fill_values
    for name, r in results.items():
        print(f"  {name:14s} OA {r['overall_accuracy']:.3f}  kappa {r['kappa']:.3f}  macro-F1 {r['macro_f1']:.3f}")
    print(f"  best: {best}")
    extra = {"train_season": config.TRAIN_SEASON, "n_fields": int(keep.sum()),
             "class_counts": {c: counts[c] for c in valid_classes}, "classes": valid_classes,
             "n_periods": int(cube.shape[1]), "features": data["features"]}
    classifier.save(bundle, results, best, extra)
    print(f"  saved -> {config.MODEL_DIR}")
