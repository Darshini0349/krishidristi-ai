"""
Karnataka Crop Survey files -> one clean table of labelled plots.

Files can be CSV, Excel, JSON or the XML the Crop_Survey API gives (kodi.karnataka.gov.in).
The survey files (one per hobli and season, karnataka.data.gov.in) have: crop survey id, district name,
village name, taluk name, hobli name, latitude, longitude, season, crop name, crop extent, crop survey date, year.
Column names are matched loosely, so CSV or Excel exports with slightly different headings both work.

Cleaning:
  - only points inside Karnataka with a season and a crop the app knows (crop names mapped to the app's list)
  - a plot with several crops keeps the main one only if it covers at least 70% of the plot, else it is dropped
  - duplicates (same spot, season, year) are removed
  - every Mandya / Mysuru plot is kept; the rest of the state is limited to OTHER_PER_CROP plots per crop and season
"""
import re

import numpy as np
import pandas as pd

from core.crops import normalise_crop
from karnataka import BOX, FOCUS, LABELS, OTHER_PER_CROP, RAW, SEASONS, is_focus

COLUMNS = {
    "id": ["crop_survey_id", "survey_id", "cropsurveyid", "surveyid", "id"],
    "district": ["district_name", "district", "districtname"],
    "taluk": ["taluk_name", "taluk", "talukname"],
    "hobli": ["hobli_name", "hobli", "hobliname"],
    "village": ["village_name", "village", "villagename"],
    "lat": ["latitude", "lat"],
    "lon": ["longitude", "longtitude", "lon", "long", "lng"],
    "season": ["season", "season_name"],
    "crop": ["crop_name", "crop", "cropname"],
    "extent": ["crop_extent", "extent", "cropextent", "area"],
    "date": ["crop_survey_date", "cropsurveydate", "survey_date", "date"],
    "year": ["year", "years", "crop_year", "season_year"],
}
# Kannada / local names seen in the survey that the app's crop list does not know yet
LOCAL = {"bhatta": "rice", "bhatha": "rice", "kabbu": "sugarcane", "jola": "sorghum", "thengu": "coconut",
         "tengu": "coconut", "adike": "arecanut", "baale": "banana", "bale": "banana", "togari": "pigeonpea",
         "shenga": "groundnut", "kadale": "chickpea", "hesaru": "green_gram", "uddu": "black_gram",
         "paddyirrigated": "rice", "paddyrainfed": "rice", "ragiirrigated": "finger_millet",
         "ragirainfed": "finger_millet", "maizeirrigated": "maize", "maizerainfed": "maize", "sugarcane": "sugarcane", "betelnut": "arecanut", "arecanut": "arecanut"}


def _norm(s):
    return re.sub(r"[^a-z0-9]+", "_", str(s).strip().lower()).strip("_")


def _pick(df, key):
    cols = {_norm(c): c for c in df.columns}
    for name in COLUMNS[key]:
        if name in cols:
            return cols[name]
    return None


def _crop(name):
    if name is None or (isinstance(name, float) and np.isnan(name)):
        return None
    key = normalise_crop(name)
    if key:
        return key
    compact = re.sub(r"[^a-z]", "", str(name).lower())
    if compact in LOCAL:
        return LOCAL[compact]
    for word, k in LOCAL.items():                     # "Paddy (Irrigated)" and similar
        if compact.startswith(word):
            return k
    base = re.split(r"[\(\-,/]", str(name))[0]
    return normalise_crop(base)


def _season(s):
    s = str(s or "").lower()
    for name in SEASONS:
        if name in s:
            return name
    if "summer" in s or "zaid" in s or "zayed" in s:
        return "summer"
    return None


def _year(row_year, row_date, season):
    """First calendar year of the season (2021-22 -> 2021)."""
    m = re.search(r"(20\d\d)", str(row_year or ""))
    if m:
        return int(m.group(1))
    d = pd.to_datetime(row_date, errors="coerce", dayfirst=True)
    if pd.isna(d):
        return None
    if season == "kharif":
        return d.year if d.month >= 5 else d.year - 1
    if season == "rabi":
        return d.year if d.month >= 9 else d.year - 1
    return d.year - 1                              # summer 2022 belongs to the 2021-22 crop year


def _extent(v):
    """Crop extent: a number, or the survey's acre-gunta-aana text like '0-7-0.00' (1 acre = 40 guntas = 640 aana)."""
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return np.nan
    t = str(v).strip()
    if re.fullmatch(r"\d+-\d+(-[\d.]+)?", t):
        parts = [float(x) for x in t.split("-")]
        return parts[0] + parts[1] / 40 + (parts[2] / 640 if len(parts) > 2 else 0)
    return pd.to_numeric(t, errors="coerce")


def read_xml(path):
    """The Crop_Survey API answer (<ArrayOfoutput><output>...</output>...), read piece by piece (files are big)."""
    import xml.etree.ElementTree as ET
    rows, row = [], None
    for event, el in ET.iterparse(path, events=("start", "end")):
        tag = el.tag.rsplit("}", 1)[-1]
        if event == "start" and tag == "output":
            row = {}
        elif event == "end":
            if tag == "output":
                rows.append(row)
                row = None
                el.clear()
            elif row is not None:
                row[tag] = el.text
    return pd.DataFrame(rows)


def read_raw(files=None):
    files = files or sorted(list(RAW.glob("*.csv")) + list(RAW.glob("*.xlsx")) + list(RAW.glob("*.xls"))
                            + list(RAW.glob("*.xml")) + list(RAW.glob("*.json")))
    if not files:
        raise SystemExit(f"No survey files found. Put the downloaded CSV files in {RAW}")
    parts, skipped = [], []
    for f in files:
        try:
            if f.suffix == ".csv":
                df = pd.read_csv(f, low_memory=False)
            elif f.suffix == ".xml":
                df = read_xml(f)
            elif f.suffix == ".json":
                data = pd.read_json(f)
                df = pd.json_normalize(data["records"]) if "records" in data else data
            else:
                df = pd.read_excel(f)
        except Exception as exc:  # noqa: BLE001
            skipped.append(f"{f.name} ({str(exc)[:60]})")
            continue
        cols = {k: _pick(df, k) for k in COLUMNS}
        if not (cols["lat"] and cols["lon"] and cols["crop"]):
            skipped.append(f"{f.name} (no latitude / longitude / crop name columns)")
            continue
        out = pd.DataFrame({k: (df[c] if c else None) for k, c in cols.items()})
        out["file"] = f.name
        parts.append(out)
    if skipped:
        print("  skipped files:\n    " + "\n    ".join(skipped))
    if not parts:
        raise SystemExit("None of the files had the survey columns.")
    return pd.concat(parts, ignore_index=True)


def build(files=None):
    raw = read_raw(files)
    n_raw = len(raw)
    raw["lat"] = pd.to_numeric(raw["lat"], errors="coerce")
    raw["lon"] = pd.to_numeric(raw["lon"], errors="coerce")
    raw = raw[raw.lat.between(BOX[0], BOX[1]) & raw.lon.between(BOX[2], BOX[3])].copy()
    raw["season"] = raw["season"].map(_season)
    raw["crop_key"] = raw["crop"].map(_crop)
    unknown = raw.loc[raw.crop_key.isna(), "crop"].astype(str).str.strip().value_counts().head(15)
    raw = raw[raw.season.notna() & raw.crop_key.notna()].copy()
    raw["year"] = [_year(y, d, s) for y, d, s in zip(raw["year"], raw["date"], raw["season"])]
    raw = raw[raw.year.notna()].copy()
    raw["year"] = raw["year"].astype(int)
    raw["extent"] = raw["extent"].map(_extent).fillna(1.0)

    # one crop per plot: plots are grouped by survey id (or by the exact spot when there is no id)
    raw["plot"] = np.where(raw["id"].notna(), raw["id"].astype(str),
                           raw["lat"].round(6).astype(str) + "," + raw["lon"].round(6).astype(str))
    raw["plot"] = raw["plot"] + "|" + raw["season"] + "|" + raw["year"].astype(str)
    share = raw.groupby(["plot", "crop_key"])["extent"].sum().reset_index()
    total = share.groupby("plot")["extent"].transform("sum")
    share["share"] = share["extent"] / total.replace(0, np.nan)
    main = share.sort_values("share", ascending=False).drop_duplicates("plot")
    main = main[main.share.fillna(1) >= 0.7][["plot", "crop_key"]]
    first = raw.drop_duplicates("plot").drop(columns=["crop_key"])
    plots = first.merge(main, on="plot")
    spot = plots.assign(a=plots.lat.round(5), b=plots.lon.round(5))
    plots = plots.loc[~spot.duplicated(["a", "b", "season", "year"])]
    plots["focus"] = plots["district"].map(is_focus)

    # keep every Mandya / Mysuru plot, sample the rest of the state
    keep = [plots[plots.focus]]
    rest = plots[~plots.focus]
    for _, g in rest.groupby(["season", "crop_key"]):
        keep.append(g.sample(min(len(g), OTHER_PER_CROP), random_state=0))
    out = pd.concat(keep, ignore_index=True)
    out = out[["plot", "lat", "lon", "crop_key", "crop", "season", "year", "district", "taluk", "hobli", "village",
               "date", "focus"]].rename(columns={"crop": "crop_as_written", "crop_key": "crop"})
    out.insert(0, "id", range(len(out)))
    LABELS.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(LABELS, index=False)

    print(f"  {n_raw} survey rows -> {len(out)} clean plots ({int(out.focus.sum())} in Mandya / Mysuru)")
    table = out.pivot_table(index="crop", columns="season", values="id", aggfunc="count", fill_value=0)
    print(table.to_string())
    if len(unknown):
        print("  crop names the app does not know yet (left out):",
              ", ".join(f"{k} ({v})" for k, v in unknown.items()))
    if not out.focus.any():
        print(f"  NOTE: no plots from {', '.join(FOCUS[:2]).title()} yet. Download their hobli files too.")
    print(f"  saved -> {LABELS}")
    return out
