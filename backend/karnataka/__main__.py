"""
Karnataka crop model, step by step (run inside the backend folder):

    python -m karnataka labels                  clean the survey files in datasets/karnataka/raw/
    python -m karnataka extract                 satellite series for every plot (Earth Engine; can be stopped/restarted)
    python -m karnataka extract --focus         only Mandya / Mysuru plots (quick first run)
    python -m karnataka extract --season kharif --limit 300
    python -m karnataka check                   compare with the app's own satellite numbers on 3 plots
    python -m karnataka train                   train and test one model per season
    python -m karnataka status                  what is there so far
"""
import argparse

import pandas as pd

from karnataka import LABELS, OUT, RAW, SEASONS


def status():
    files = list(RAW.glob("*.csv")) + list(RAW.glob("*.xls*"))
    print(f"  survey files: {len(files)} in {RAW}")
    if LABELS.exists():
        df = pd.read_csv(LABELS)
        print(f"  clean plots: {len(df)} ({int(df.focus.sum())} in Mandya / Mysuru)")
    from karnataka.extract import fields_file
    for sn in SEASONS:
        f = fields_file(sn)
        n = len(pd.read_csv(f, usecols=["id"]).drop_duplicates()) if f.exists() else 0
        model = (OUT / f"model_{sn}.joblib").exists()
        print(f"  {sn:7s} satellite data for {n} plots, model: {'yes' if model else 'no'}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=["labels", "extract", "check", "train", "status"])
    ap.add_argument("--season", choices=list(SEASONS))
    ap.add_argument("--limit", type=int, help="at most this many plots in this run")
    ap.add_argument("--focus", action="store_true", help="only Mandya / Mysuru plots")
    a = ap.parse_args()
    if a.step == "labels":
        from karnataka import labels
        labels.build()
    elif a.step == "extract":
        from karnataka import extract
        extract.run(a.season, a.limit, a.focus)
    elif a.step == "check":
        from karnataka import extract
        extract.check()
    elif a.step == "train":
        from karnataka import train
        train.run(a.season)
    else:
        status()


if __name__ == "__main__":
    main()
