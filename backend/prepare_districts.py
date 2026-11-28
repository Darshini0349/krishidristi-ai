"""
Turns the government's district crop statistics into the small table the app uses: for every
state > district > season, which crops are grown there and on what share of the farmland.

Data: "Area, Production, Yield (APY)" - Ministry of Agriculture & Farmers Welfare (Directorate of Economics and
Statistics), district-wise, all crops and seasons, 1997-2023. Free CSV (about 64 MB) on India Data Portal:
    https://ckandev.indiadataportal.com/dataset/area-production-yield-apy/resource/f980409d-49a2-42ae-9eb0-182365005c04
Save it as  datasets/raw/apy_district.csv  then run from the backend folder:
    python prepare_districts.py                    (or: python prepare_districts.py "C:\\path\\to\\file.csv")
Writes datasets/processed/district_crops.json. The older Kaggle "crop_production.csv" (1997-2015) also works.
"""
import json
import re
import sys
from pathlib import Path

import pandas as pd

import config
from core.crops import CROPS

DEFAULT_CSV = config.ROOT / "datasets" / "raw" / "apy_district.csv"
OUT = config.PROCESSED_DIR / "district_crops.json"
YEARS = 5                      # average the latest 5 years of each district
MIN_SHARE = 0.005              # keep crops on at least 0.5% of a season's farmland

# government crop name (letters only, lower case) -> our crop key
CROP_NAMES = {
    "rice": "rice", "paddy": "rice", "wheat": "wheat", "maize": "maize", "ragi": "finger_millet",
    "jowar": "sorghum", "bajra": "pearl_millet", "sugarcane": "sugarcane", "cottonlint": "cotton", "cotton": "cotton",
    "groundnut": "groundnut", "soyabean": "soybean", "soybean": "soybean", "gram": "chickpea",
    "arhartur": "pigeonpea", "tur": "pigeonpea", "arhar": "pigeonpea", "moonggreengram": "green_gram", "moong": "green_gram",
    "urad": "black_gram", "masoor": "lentil", "peasbeanspulses": "green_pea", "peasandbeanspulses": "green_pea",
    "peasbeans": "green_pea", "rapeseedmustard": "mustard", "rapeseedandmustard": "mustard", "sunflower": "sunflower",
    "potato": "potato", "onion": "onion", "garlic": "garlic", "coriander": "coriander",
    "coconut": "coconut", "arecanut": "arecanut", "banana": "banana",
}
SEASON_NAMES = {"kharif": "kharif", "autumn": "kharif", "rabi": "rabi", "winter": "rabi", "summer": "summer",
                "wholeyear": "whole"}


def letters(s):
    return re.sub(r"[^a-z]", "", str(s).lower())


def pick(columns, *want, avoid=("code", "unit", "type")):
    """Find a column whose name contains all words in `want` and none in `avoid`."""
    for c in columns:
        low = c.lower()
        if all(w in low for w in want) and not any(a in low for a in avoid):
            return c
    raise SystemExit(f"Could not find a '{' '.join(want)}' column in the file. Columns: {list(columns)}")


def title(s):
    s = re.sub(r"\s+", " ", str(s)).strip()
    return s.title() if s.isupper() or s.islower() else s


def main():
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_CSV
    if not src.exists():
        raise SystemExit(f"File not found: {src}\nDownload the APY CSV (see the top of this file) and save it there.")
    head = pd.read_csv(src, nrows=5)
    cols = {"state": pick(head.columns, "state"), "district": pick(head.columns, "district"),
            "year": pick(head.columns, "year", avoid=("code",)), "season": pick(head.columns, "season"),
            "crop": pick(head.columns, "crop", avoid=("code", "unit", "type", "year")),
            "area": pick(head.columns, "area")}
    df = pd.read_csv(src, usecols=list(cols.values()), low_memory=False).rename(columns={v: k for k, v in cols.items()})
    print(f"Read {len(df):,} rows from {src.name}")

    df["crop"] = df["crop"].map(lambda s: CROP_NAMES.get(letters(s)))
    df["season"] = df["season"].map(lambda s: SEASON_NAMES.get(letters(s)))
    df["year"] = pd.to_numeric(df["year"].astype(str).str[:4], errors="coerce")
    df["area"] = pd.to_numeric(df["area"], errors="coerce")
    df = df.dropna(subset=["crop", "season", "year", "area"])
    df = df[df["area"] > 0]
    df["state"] = df["state"].map(title)
    df["district"] = df["district"].map(title)

    # districts that stopped reporting long ago were renamed or split - their new names are in the data
    newest = int(df["year"].max())
    last = df.groupby(["state", "district"])["year"].transform("max")
    old = df.loc[last < newest - YEARS, ["state", "district"]].drop_duplicates()
    if len(old):
        print(f"Skipped {len(old)} old district names with no data after {newest - YEARS}")
    df = df[last >= newest - YEARS]
    # latest YEARS years of each district
    last = df.groupby(["state", "district"])["year"].transform("max")
    df = df[df["year"] > last - YEARS]
    nyears = df.groupby(["state", "district"])["year"].transform("nunique")
    df = df.assign(area=df["area"] / nyears)            # average area per year

    # "whole year" area counts in every season the crop is grown in (sugarcane holds land all year)
    rows = []
    for (state, district, season, crop), area in df.groupby(["state", "district", "season", "crop"])["area"].sum().items():
        seasons = [season]
        if season == "whole":
            grown = CROPS[crop]["seasons"]
            seasons = ["kharif", "rabi", "summer"] if "annual" in grown else [s for s in grown if s != "annual"]
        rows += [(state, district, s, crop, area) for s in seasons]
    t = pd.DataFrame(rows, columns=["state", "district", "season", "crop", "area"])
    t = t.groupby(["state", "district", "season", "crop"], as_index=False)["area"].sum()
    t["share"] = t["area"] / t.groupby(["state", "district", "season"])["area"].transform("sum")
    t = t[t["share"] >= MIN_SHARE]

    out = {}
    for (state, district, season), g in t.groupby(["state", "district", "season"]):
        g = g.sort_values("share", ascending=False)
        out.setdefault(state, {}).setdefault(district, {})[season] = {
            r.crop: {"share": round(float(r.share), 3), "ha": int(round(r.area))} for r in g.itertuples()}

    years = f"{int(df['year'].min())}-{int(df['year'].max())}"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"source": "Area, Production, Yield (APY), Ministry of Agriculture & Farmers Welfare",
                               "years": years, "states": out}, ensure_ascii=False, indent=0), encoding="utf-8")
    n = sum(len(d) for d in out.values())
    print(f"Saved {OUT}  ({len(out)} states, {n} districts, years {years})")


if __name__ == "__main__":
    main()
