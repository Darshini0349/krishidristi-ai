"""
Karnataka crop-type add-on (kept separate from the original north-India model, which is not changed).

    datasets/karnataka/raw/*.csv        Karnataka Crop Survey files you download (karnataka.data.gov.in)
    datasets/karnataka/labels_ka.csv    cleaned plots (python -m karnataka labels)
    datasets/karnataka/fields_<season>.csv   satellite series of every plot (python -m karnataka extract)
    outputs/karnataka/model_<season>.joblib  one model per season (python -m karnataka train)
    outputs/karnataka/metrics_<season>.json  test results, whole state and Mandya + Mysuru separately

The app uses these models only for fields in Karnataka, only when the original model cannot name the crop,
and only if the model files exist. Turn it off with  KD_KARNATAKA=off  (environment variable).
"""
import os

import config

DATA = config.DATA_DIR / "karnataka"
RAW = DATA / "raw"
LABELS = DATA / "labels_ka.csv"
OUT = config.OUTPUT_DIR / "karnataka"

BOX = (11.5, 18.5, 74.0, 78.6)                 # lat_min, lat_max, lon_min, lon_max (Karnataka)
FOCUS = ("mandya", "mysore", "mysuru")          # districts that get extra weight and their own test score
FOCUS_WEIGHT = 2.0                             # a Mandya / Mysuru plot counts this much in training
OTHER_PER_CROP = 1500                          # plots per crop and season kept from the rest of the state
                                               # (all Mandya / Mysuru plots are always kept)

# Season windows: 24 periods of 8 days (~6.3 months) from the season start, same length as the original model
SEASONS = {"kharif": (6, 1), "rabi": (10, 16), "summer": (2, 1)}
N_PERIODS = 24
MIN_PERIODS = 16                               # the model is only asked once ~4 months of the season are visible
NEAR_KM = 100                                  # ... and only this close to a labelled plot of that season
MIN_PLOTS = 15                                 # crops with fewer plots in a season are left out


def enabled():
    return os.environ.get("KD_KARNATAKA", "on").lower() not in ("off", "0", "false", "no")


def in_karnataka(lat, lon):
    return BOX[0] <= lat <= BOX[1] and BOX[2] <= lon <= BOX[3]


def is_focus(district):
    return str(district or "").strip().lower() in FOCUS
