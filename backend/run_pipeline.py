
"""
KrishiDrishti pipeline.

    python run_pipeline.py labels          # datasets/labels -> datasets/processed/labels_for_gee.csv
    python run_pipeline.py imd --years 2021 2022   # optional IMD weather download
    python run_pipeline.py train           # train RF / XGBoost / TempCNN / LSTM on kd_fields_<TRAIN_SEASON>.csv
    python run_pipeline.py map             # crop, stage, stress and irrigation maps from kd_area_<CURRENT_SEASON>*.tif
    python run_pipeline.py all             # train + map
"""
import argparse
import time

import config


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=["labels", "imd", "train", "map", "all"])
    ap.add_argument("--years", type=int, nargs="+", help="years for the IMD download")
    ap.add_argument("--models", nargs="+", choices=["random_forest", "xgboost", "tempcnn", "lstm"])
    args = ap.parse_args()
    t0 = time.time()
    config.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if args.step == "labels":
        from pipeline import labels
        labels.build()
    elif args.step == "imd":
        if not args.years:
            raise SystemExit("Give the years, e.g. --years 2021 2022")
        from pipeline import imd
        imd.download(args.years)
    if args.step in ("train", "all"):
        print("\n[train] crop classifiers")
        from pipeline import train
        train.run(args.models)
    if args.step in ("map", "all"):
        print("\n[map] current-season maps and advisory")
        from pipeline import mapping
        mapping.run()
    print(f"\ndone in {(time.time() - t0) / 60:.1f} min")


if __name__ == "__main__":
    main()
