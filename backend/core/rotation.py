"""
Next-crop advice: which crop to grow after the current one.

Scoring combines widely used rotation principles:
  * proven sequences in Indian cropping systems (rice-pulse, maize-chickpea, wheat-moong ...)
  * legume after cereal adds nitrogen; cereal after legume uses it
  * avoid the same crop/family back to back (pest and disease build-up)
  * when water is short, favour crops that need less water
  * crop must fit the next season
  * when the district is known: favour crops that farmers there really grow in that season (government district
    crop statistics) and push down crops that are hardly grown there
"""
import math

from core.crops import CROPS

NEXT_SEASON = {"kharif": ["rabi"], "rabi": ["summer", "kharif"], "summer": ["kharif"]}

GOOD_SEQUENCES = {
    "rice": ["chickpea", "lentil", "mustard", "green_gram", "black_gram", "wheat", "maize", "green_pea"],
    "wheat": ["green_gram", "maize", "rice", "soybean", "pigeonpea", "groundnut"],
    "maize": ["chickpea", "mustard", "wheat", "potato", "green_pea", "lentil"],
    "sugarcane": ["green_gram", "black_gram", "wheat", "groundnut", "soybean"],
    "cotton": ["wheat", "chickpea", "mustard", "sorghum"],
    "chickpea": ["rice", "maize", "sorghum", "pearl_millet", "cotton"],
    "lentil": ["rice", "maize", "pearl_millet"],
    "mustard": ["green_gram", "rice", "maize", "soybean", "pearl_millet"],
    "potato": ["wheat", "maize", "green_gram", "onion"],
    "garlic": ["green_gram", "maize", "rice"],
    "onion": ["green_gram", "maize"],
    "coriander": ["rice", "maize", "green_gram"],
    "berseem": ["maize", "rice", "cotton", "sorghum"],
    "green_pea": ["rice", "maize", "sorghum"],
    "finger_millet": ["chickpea", "groundnut", "black_gram", "green_gram"],
    "sorghum": ["chickpea", "green_gram", "sunflower", "wheat"],
    "pearl_millet": ["mustard", "chickpea", "wheat", "lentil"],
    "groundnut": ["wheat", "sorghum", "finger_millet", "maize"],
    "soybean": ["wheat", "chickpea", "mustard"],
    "pigeonpea": ["wheat", "sorghum"],
    "green_gram": ["rice", "maize", "wheat", "mustard"],
    "black_gram": ["rice", "maize", "wheat"],
    "sunflower": ["groundnut", "green_gram", "rice", "maize"],
    "fallow": ["green_gram", "chickpea", "pearl_millet", "sorghum"],
}
LEGUMES = {"pulse", "oilseed_legume", "fodder_legume"}
NON_LEGUME_FIELD = {"cereal", "millet", "cash", "oilseed", "vegetable", "spice"}


def recommend(current_crop, current_season, water_short=False, top=3, local=None):
    """local: {season: {crop: share 0-1}} for the farmer's district (core.district.local_shares), or None."""
    seasons = NEXT_SEASON.get(current_season, ["kharif", "rabi"])
    cur = CROPS.get(current_crop, CROPS["fallow"])
    preferred = GOOD_SEQUENCES.get(current_crop, [])
    out = []
    if CROPS.get(current_crop, {}).get("kind", "field") != "field":
        return []                    # plantations and pond crops stay where they are: no rotation advice
    for key, info in CROPS.items():
        if key == "fallow" or info.get("kind", "field") != "field":
            continue
        fit = [s for s in seasons if s in info["seasons"]] or (["annual"] if "annual" in info["seasons"] else [])
        if not fit:
            continue
        score, reasons = 0.0, []
        share = 0.0
        if local is not None:
            # the season in which this crop is most common in the district
            options = seasons if fit == ["annual"] else fit
            best = max(options, key=lambda s: (local.get(s) or {}).get(key, 0))
            share = (local.get(best) or {}).get(key, 0)
            if fit != ["annual"]:
                fit = [best]
            if share >= 0.02:
                score += 1 + 4 * math.sqrt(share)
            elif share > 0:
                score -= 0.5
            else:
                score -= 3
        if key in preferred:
            score += 3 - 0.2 * preferred.index(key)
            reasons.append("good_sequence")
        if info["family"] in LEGUMES and cur["family"] in NON_LEGUME_FIELD:
            score += 2
            reasons.append("adds_nitrogen")
        elif cur["family"] in LEGUMES and info["family"] in ("cereal", "millet"):
            score += 1
            reasons.append("uses_nitrogen")
        if key == current_crop:
            score -= 3
        elif info["family"] == cur["family"] and cur["family"] != "none":
            score -= 1.5
        else:
            reasons.append("breaks_pest_cycle")
        if water_short:
            if info["water"] == "low":
                score += 2
                reasons.append("low_water_need")
            elif info["water"] == "high":
                score -= 2.5
        elif info["water"] == "low":
            score += 0.3
        if current_crop == "rice" and info["family"] == "pulse" and "rabi" in fit:
            score += 1
            reasons.append("uses_residual_moisture")
        reasons.append("fits_season")
        if share >= 0.02:
            reasons.insert(0, "common_here")
        out.append({"crop": key, "season": fit[0], "score": round(score, 2), "water": info["water"],
                    "emoji": info["emoji"], "reasons": reasons[:3],
                    "share": round(share * 100, 1) if local is not None else None})
    out.sort(key=lambda r: -r["score"])
    return out[:top]
