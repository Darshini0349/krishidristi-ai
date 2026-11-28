"""
Which crops are grown in each district, from the government's district crop statistics (see prepare_districts.py).

Used to (1) let the farmer pick their state and district, (2) show the district's common crops first, and
(3) favour next crops that really grow in that district and season.
"""
import difflib
import json
import re

import config

FILE = config.PROCESSED_DIR / "district_crops.json"

# New and old official names (the statistics use the name of their year; maps use today's name)
RENAMED = {
    "mysuru": "mysore", "bengaluru": "bangalore", "bengaluruurban": "bangaloreurban", "bengalururural": "bangalorerural",
    "belagavi": "belgaum", "kalaburagi": "gulbarga", "vijayapura": "bijapur", "shivamogga": "shimoga",
    "tumakuru": "tumkur", "ballari": "bellary", "chikkamagaluru": "chikmagalur", "chamarajanagara": "chamarajanagar",
    "dakshinakannada": "dakshinkannad", "uttarakannada": "uttarkannad", "hosapete": "bellary",
    "gurugram": "gurgaon", "nuh": "mewat", "prayagraj": "allahabad", "ayodhya": "faizabad",
    "puducherry": "pondicherry", "kanniyakumari": "kanyakumari", "thoothukudi": "tuticorin",
    "kalaburgi": "gulbarga", "mumbaisuburban": "mumbai", "sripottisriramulunellore": "nellore",
    "spsrnellore": "nellore", "ysr": "cuddapah", "kadapa": "cuddapah", "anantapuramu": "anantapur",
    "odisha": "orissa", "uttarakhand": "uttaranchal",
}
_state = {"data": None}


def _key(s):
    s = re.sub(r"\b(district|dist|zila|zilla)\b", "", str(s or "").lower())
    k = re.sub(r"[^a-z]", "", s)
    return RENAMED.get(k, k)


def data():
    if _state["data"] is None:
        try:
            _state["data"] = json.loads(FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            _state["data"] = False
    return _state["data"] or None


def reload():
    _state["data"] = None


def listing():
    """{state: [district, ...]} for the picker, or None when the table has not been prepared."""
    d = data()
    if not d:
        return None
    return {s: sorted(ds) for s, ds in sorted(d["states"].items())}


def _match(name, options):
    keys = {_key(o): o for o in options}
    k = _key(name)
    if not k:
        return None
    if k in keys:
        return keys[k]
    close = difflib.get_close_matches(k, list(keys), n=1, cutoff=0.82)
    return keys[close[0]] if close else None


def find(state, district):
    """-> {"state", "district", "seasons": {season: {crop: {share, ha}}}} or None. State may be None."""
    d = data()
    if not d or not district:
        return None
    states = d["states"]
    pool = [s for s in [_match(state, states)] if s] if state else []
    for s in pool or list(states):
        hit = _match(district, states[s])
        if hit:
            return {"state": s, "district": hit, "seasons": states[s][hit]}
    return None


def season_now(month):
    """The season whose crops are in the ground (or being sown) in this month."""
    return "kharif" if 6 <= month <= 10 else "rabi" if (month >= 11 or month <= 3) else "summer"


def common(entry, seasons, n=8):
    """Most common crops of the district in the given seasons -> [{"crop", "share" (0-100), "season"}]."""
    best = {}
    for s in seasons:
        for crop, v in (entry["seasons"].get(s) or {}).items():
            if crop not in best or v["share"] * 100 > best[crop]["share"]:
                best[crop] = {"crop": crop, "share": round(v["share"] * 100, 1), "season": s}
    return sorted(best.values(), key=lambda c: -c["share"])[:n]


def local_shares(entry):
    """{season: {crop: share 0-1}} for the next-crop scoring."""
    return {s: {c: v["share"] for c, v in crops.items()} for s, crops in entry["seasons"].items()}
