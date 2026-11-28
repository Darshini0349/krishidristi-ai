"""
Crop catalogue: names, crop coefficients (FAO-56 Table 12), water need, family and seasons.
Translations of crop names live in the frontend (frontend/src/i18n).

kind  "field"   (default) seasonal crops: growth stages, stress, rotation
      "tree"    plantations and orchards: green all year, water balance with a steady Kc, no rotation
      "wetland" crops grown in standing water (ponds): no irrigation advice, no rotation
"""

# kc = (initial, mid-season, end) from FAO Irrigation & Drainage Paper 56, Table 12
CROPS = {
    "rice":          {"emoji": "🌾", "family": "cereal",  "water": "high",   "seasons": ["kharif", "rabi"],  "kc": (1.05, 1.20, 0.75), "flooded": True},
    "wheat":         {"emoji": "🌾", "family": "cereal",  "water": "medium", "seasons": ["rabi"],            "kc": (0.30, 1.15, 0.30)},
    "maize":         {"emoji": "🌽", "family": "cereal",  "water": "medium", "seasons": ["kharif", "rabi", "summer"], "kc": (0.30, 1.20, 0.50)},
    "finger_millet": {"emoji": "🌾", "family": "millet",  "water": "low",    "seasons": ["kharif"],          "kc": (0.30, 1.00, 0.30)},
    "sorghum":       {"emoji": "🌾", "family": "millet",  "water": "low",    "seasons": ["kharif", "rabi"],  "kc": (0.30, 1.05, 0.55)},
    "pearl_millet":  {"emoji": "🌾", "family": "millet",  "water": "low",    "seasons": ["kharif", "summer"], "kc": (0.30, 1.00, 0.30)},
    "sugarcane":     {"emoji": "🎋", "family": "cash",    "water": "high",   "seasons": ["annual"],          "kc": (0.40, 1.25, 0.75)},
    "cotton":        {"emoji": "☁️", "family": "cash",    "water": "medium", "seasons": ["kharif"],          "kc": (0.35, 1.18, 0.60)},
    "groundnut":     {"emoji": "🥜", "family": "oilseed_legume", "water": "medium", "seasons": ["kharif", "summer"], "kc": (0.40, 1.15, 0.60)},
    "soybean":       {"emoji": "🫘", "family": "oilseed_legume", "water": "medium", "seasons": ["kharif"], "kc": (0.40, 1.15, 0.50)},
    "chickpea":      {"emoji": "🫘", "family": "pulse",   "water": "low",    "seasons": ["rabi"],            "kc": (0.40, 1.00, 0.35)},
    "pigeonpea":     {"emoji": "🫘", "family": "pulse",   "water": "low",    "seasons": ["kharif"],          "kc": (0.40, 1.05, 0.35)},
    "green_gram":    {"emoji": "🫛", "family": "pulse",   "water": "low",    "seasons": ["kharif", "summer", "rabi"], "kc": (0.40, 1.15, 0.35)},
    "black_gram":    {"emoji": "🫛", "family": "pulse",   "water": "low",    "seasons": ["kharif", "rabi"],  "kc": (0.40, 1.15, 0.35)},
    "lentil":        {"emoji": "🫘", "family": "pulse",   "water": "low",    "seasons": ["rabi"],            "kc": (0.40, 1.10, 0.30)},
    "green_pea":     {"emoji": "🫛", "family": "pulse",   "water": "medium", "seasons": ["rabi"],            "kc": (0.50, 1.15, 1.10)},
    "mustard":       {"emoji": "🌼", "family": "oilseed", "water": "low",    "seasons": ["rabi"],            "kc": (0.35, 1.07, 0.35)},
    "sunflower":     {"emoji": "🌻", "family": "oilseed", "water": "medium", "seasons": ["kharif", "rabi", "summer"], "kc": (0.35, 1.08, 0.35)},
    "potato":        {"emoji": "🥔", "family": "vegetable", "water": "medium", "seasons": ["rabi"],          "kc": (0.50, 1.15, 0.75)},
    "onion":         {"emoji": "🧅", "family": "vegetable", "water": "medium", "seasons": ["kharif", "rabi"], "kc": (0.70, 1.05, 0.75)},
    "garlic":        {"emoji": "🧄", "family": "vegetable", "water": "medium", "seasons": ["rabi"],          "kc": (0.70, 1.00, 0.70)},
    "coriander":     {"emoji": "🌿", "family": "spice",   "water": "low",    "seasons": ["rabi"],            "kc": (0.70, 1.00, 0.90)},
    "berseem":       {"emoji": "🍀", "family": "fodder_legume", "water": "medium", "seasons": ["rabi"],      "kc": (0.40, 0.90, 0.85)},
    # plantations / orchards (kc: FAO-56 "palm trees" for coconut and arecanut, banana 1st year, coffee with
    # bare ground; FAO-56 has no mango row - mid-range values reported for mature mango orchards are used)
    "coconut":       {"emoji": "🥥", "family": "tree", "water": "high",   "seasons": ["annual"], "kc": (0.95, 1.00, 1.00), "kind": "tree"},
    "arecanut":      {"emoji": "🌴", "family": "tree", "water": "high",   "seasons": ["annual"], "kc": (0.95, 1.00, 1.00), "kind": "tree"},
    "banana":        {"emoji": "🍌", "family": "tree", "water": "high",   "seasons": ["annual"], "kc": (0.50, 1.10, 1.00), "kind": "tree"},
    "mango":         {"emoji": "🥭", "family": "tree", "water": "medium", "seasons": ["annual"], "kc": (0.65, 0.75, 0.70), "kind": "tree"},
    "coffee":        {"emoji": "☕", "family": "tree", "water": "medium", "seasons": ["annual"], "kc": (0.90, 0.95, 0.95), "kind": "tree"},
    # crops grown in ponds and wetlands (no irrigation; kept flooded)
    "water_chestnut": {"emoji": "🌰", "family": "aquatic", "water": "pond", "seasons": ["kharif"], "kc": (1.05, 1.20, 1.00), "kind": "wetland", "flooded": True},
    "fox_nut":       {"emoji": "🪷", "family": "aquatic", "water": "pond", "seasons": ["kharif"], "kc": (1.05, 1.20, 1.00), "kind": "wetland", "flooded": True},
    "fallow":        {"emoji": "🟫", "family": "none",    "water": "none",   "seasons": [],                  "kc": (0.30, 0.30, 0.30)},
}

# AgriFieldNet pixel codes -> crop keys
AGRIFIELDNET_CODES = {
    1: "wheat", 2: "mustard", 3: "lentil", 4: "fallow", 5: "green_pea", 6: "sugarcane",
    8: "garlic", 9: "maize", 13: "chickpea", 14: "coriander", 15: "potato", 16: "berseem", 36: "rice",
}

# Names farmers and surveys use -> crop keys (lower-case, spaces/underscores ignored)
ALIASES = {
    "paddy": "rice", "dhan": "rice", "bhatta": "rice", "bhatha": "rice", "nel": "rice", "vari": "rice",
    "gehu": "wheat", "gehun": "wheat", "godhi": "wheat",
    "corn": "maize", "makka": "maize", "makkajola": "maize", "mekkejola": "maize",
    "ragi": "finger_millet", "nachni": "finger_millet", "mandua": "finger_millet", "fingermillet": "finger_millet",
    "jowar": "sorghum", "jola": "sorghum", "cholam": "sorghum",
    "bajra": "pearl_millet", "sajje": "pearl_millet", "kambu": "pearl_millet", "pearlmillet": "pearl_millet",
    "ganna": "sugarcane", "kabbu": "sugarcane", "cane": "sugarcane",
    "kapas": "cotton", "hatti": "cotton",
    "peanut": "groundnut", "moongphali": "groundnut", "shenga": "groundnut", "nelagadale": "groundnut",
    "soya": "soybean", "soyabean": "soybean",
    "gram": "chickpea", "chana": "chickpea", "bengalgram": "chickpea", "kadale": "chickpea", "harbhara": "chickpea",
    "tur": "pigeonpea", "toor": "pigeonpea", "arhar": "pigeonpea", "redgram": "pigeonpea", "togari": "pigeonpea",
    "moong": "green_gram", "mung": "green_gram", "greengram": "green_gram", "hesaru": "green_gram",
    "urad": "black_gram", "blackgram": "black_gram", "uddu": "black_gram",
    "masoor": "lentil", "masur": "lentil",
    "pea": "green_pea", "peas": "green_pea", "matar": "green_pea", "greenpea": "green_pea",
    "sarson": "mustard", "rai": "mustard", "rapeseed": "mustard",
    "surajmukhi": "sunflower",
    "aloo": "potato", "alu": "potato",
    "pyaz": "onion", "kanda": "onion", "eerulli": "onion",
    "lahsun": "garlic", "bellulli": "garlic",
    "dhania": "coriander", "kothambari": "coriander",
    "bersem": "berseem", "clover": "berseem",
    "nariyal": "coconut", "tengu": "coconut", "thengu": "coconut", "tenginamara": "coconut", "naral": "coconut",
    "areca": "arecanut", "supari": "arecanut", "adike": "arecanut", "adakemara": "arecanut", "betelnut": "arecanut", "pakku": "arecanut",
    "kela": "banana", "bale": "banana", "balehannu": "banana", "vazhai": "banana", "arati": "banana", "keli": "banana",
    "aam": "mango", "mavu": "mango", "maavu": "mango", "mamidi": "mango", "manga": "mango", "amba": "mango",
    "kaapi": "coffee", "kapi": "coffee",
    "singhara": "water_chestnut", "singada": "water_chestnut", "paniphal": "water_chestnut", "waterchestnut": "water_chestnut",
    "makhana": "fox_nut", "makhane": "fox_nut", "foxnut": "fox_nut", "gorgonnut": "fox_nut", "phoolmakhana": "fox_nut",
    "nocrop": "fallow", "fallowland": "fallow", "bare": "fallow", "parti": "fallow", "nocropfallow": "fallow",
}


def normalise_crop(name):
    """Map a free-text crop name to a catalogue key, or None if unknown."""
    if name is None:
        return None
    key = str(name).strip().lower().replace("-", " ").replace("/", " ")
    compact = key.replace(" ", "").replace("_", "")
    if key.replace(" ", "_") in CROPS:
        return key.replace(" ", "_")
    if compact in ALIASES:
        return ALIASES[compact]
    for k in CROPS:
        if compact == k.replace("_", ""):
            return k
    return None


def kind(crop):
    """'field', 'tree' or 'wetland'."""
    return CROPS.get(crop, {}).get("kind", "field")


def kc_values(crop):
    return CROPS.get(crop, CROPS["fallow"])["kc"]
