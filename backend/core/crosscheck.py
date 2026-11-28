"""
Cross-checks so the app never blindly trusts a crop name - not the model's, not the farmer's.

  landcover  Is this place farmland at all? (Google Dynamic World class probabilities, averaged over months)
  crop       Does the satellite evidence agree with the crop?
               - a crop must be visible in the greenness curve (unless it is sowing time for that crop)
               - the peak of the curve must fall in a season that crop is grown in
               - where the crop model is valid, it must not strongly prefer another crop
               - the place must look like a crop field over the season (not mostly bushes, grass or bare land)
             Where the crop model cannot tell crops apart (far from the training fields), the crop TYPE is
             never called "confirmed" - only that a crop is growing at a fitting time.
"""
from core.crops import CROPS

DW_CLASSES = ["water", "trees", "grass", "flooded_vegetation", "crops", "shrub_and_scrub", "built", "bare", "snow_and_ice"]
NOT_FARM = ("built", "water", "trees", "snow_and_ice")
LOOKS_NOT_CROP = ("shrub_and_scrub", "grass", "bare")
WET = ("water", "flooded_vegetation")


def fits_landcover(crop, lc):
    """A plantation under trees, or a pond crop on water, is not 'not farmland'."""
    if not lc:
        return False
    k = CROPS.get(crop, {}).get("kind", "field")
    return (k == "tree" and lc["top"] in ("trees", "shrub_and_scrub")) or (k == "wetland" and lc["top"] in WET)


def _special_check(kind, ndvi_row, landcover):
    """Plantations and pond crops: the satellite can check the kind of place, not which tree or pond crop it is."""
    bad = []
    probs = (landcover or {}).get("probs") or {}
    top = (landcover or {}).get("top")
    if kind == "tree":
        recent = [float(v) for v in ndvi_row[-6:] if v == v]
        if top in ("water", "built", "bare"):
            bad.append({"code": f"looks_{top}"})
        elif recent and sum(recent) / len(recent) < 0.3:
            bad.append({"code": "trees_not_green"})
    elif kind == "wetland" and landcover:
        if top not in WET and probs.get("water", 0) + probs.get("flooded_vegetation", 0) < 0.25:
            bad.append({"code": "not_wet"})
    if bad:
        return {"verdict": "mismatch", "reasons": bad}
    return {"verdict": "unsure", "reasons": [{"code": f"type_unknown_{kind}"}]}


def landcover_verdict(probs, ndvi_median=None):
    """
    {class: mean probability} -> {top, probs, is_farm} or None when unknown.
    A lake or pond is caught even when its score is split between open water and plants in water (weeds,
    hyacinth), and when the greenness itself says water (NDVI near or below zero all season).
    """
    if not probs or any(probs.get(k) is None for k in DW_CLASSES):
        return None
    top = max(DW_CLASSES, key=lambda k: probs[k])
    is_farm = not (top in NOT_FARM and probs[top] >= 0.45)
    wet = probs["water"] + probs["flooded_vegetation"]
    if wet >= 0.45 and probs["crops"] < 0.25:
        is_farm = False
        top = "water" if probs["water"] >= probs["flooded_vegetation"] else "flooded_vegetation"
    if ndvi_median is not None and ndvi_median < 0.05 and probs["crops"] < 0.4:
        is_farm, top = False, "water"
    return {"top": top, "probs": {k: round(float(probs[k]), 2) for k in DW_CLASSES}, "is_farm": is_farm}


def peak_season(month):
    return "kharif" if 7 <= month <= 10 else "rabi" if (month >= 11 or month <= 3) else "summer"


def sowing_season(month):
    return "kharif" if 6 <= month <= 9 else "rabi" if (month >= 10 or month <= 1) else "summer"


def grown_in(crop, season):
    seasons = CROPS.get(crop, {}).get("seasons", [])
    return "annual" in seasons or season in seasons


def crop_check(crop, source, ndvi_row, dates, cropped, peak_t, top3=None, model_valid=False, sown_now=False,
               landcover=None):
    """
    dates: list of datetime.date (period starts); ndvi_row: smoothed NDVI per period.
    -> {"verdict": "match" | "unsure" | "mismatch", "reasons": [{"code": ..., "crop"/"other": ...}]}
    """
    k = CROPS.get(crop, {}).get("kind", "field")
    if k != "field":
        out = _special_check(k, ndvi_row, landcover)
        if out["reasons"][0]["code"].startswith("type_unknown"):
            out["reasons"][0]["crop"] = crop
        return out
    bad, unsure = [], []
    latest = float(ndvi_row[-1])
    if crop == "fallow":
        if latest >= 0.5:
            bad.append({"code": "green_now"})
    elif sown_now:
        # nothing (or only an old, finished crop) is visible: fine only if it is sowing time for this crop
        if grown_in(crop, sowing_season(dates[-1].month)):
            unsure.append({"code": "young"})
        else:
            bad.append({"code": "no_crop"})
    elif not cropped:
        bad.append({"code": "no_crop"})
    elif not grown_in(crop, peak_season(dates[int(peak_t)].month)):
        bad.append({"code": "season", "crop": crop})

    if source == "farmer" and model_valid and top3:
        probs = {c["key"]: c["p"] for c in top3}
        top = top3[0]
        if top["key"] != crop and top["p"] >= 60 and probs.get(crop, 0) < 15:
            bad.append({"code": "model", "other": top["key"]})

    # Dynamic World over the season: mostly bushes / grass / bare land and hardly any crop
    if crop != "fallow" and landcover and landcover.get("probs"):
        top, probs = landcover["top"], landcover["probs"]
        if top in LOOKS_NOT_CROP and probs.get("crops", 0) < 0.2 and not (sown_now and top == "bare"):
            bad.append({"code": f"looks_{top}"})

    if bad:
        return {"verdict": "mismatch", "reasons": bad}
    if unsure:
        return {"verdict": "unsure", "reasons": unsure}
    type_checked = source == "model" or (model_valid and bool(top3))
    if crop != "fallow" and not type_checked:
        return {"verdict": "unsure", "reasons": [{"code": "type_unknown", "crop": crop}]}
    return {"verdict": "match", "reasons": [{"code": "ok"}]}
