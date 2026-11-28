"""
Farmer advice as language-independent codes + numbers. The app turns each code into a short
sentence (and speech) in the farmer's language, so every language gets the same advice.
"""
from core.crops import CROPS
from core.water import litres_per_acre

STAGE_TIP = {0: "tip_pre_sowing", 1: "tip_initial", 2: "tip_development", 3: "tip_mid", 4: "tip_late", 5: "tip_harvested"}


def build(crop, confidence, stage, stress_cls, status, gross_mm, days_to_next, rain_mm, smi, min_conf):
    items = []
    flooded = CROPS.get(crop, {}).get("flooded", False)
    if crop == "fallow" or stage < 0:
        items.append({"code": "not_cropped", "level": "info"})
        return items
    if confidence < min_conf:
        items.append({"code": "crop_uncertain", "level": "info"})

    cm = round(gross_mm / 10.0, 1)
    litres = round(litres_per_acre(gross_mm), -2)
    if status == 3:
        items.append({"code": "irrigate_urgent", "level": "danger", "cm": cm, "litres": litres})
    elif status == 2:
        items.append({"code": "irrigate_now", "level": "warn", "cm": cm, "litres": litres})
    elif status == 1:
        items.append({"code": "irrigate_soon", "level": "warn", "cm": cm, "litres": litres, "days": int(days_to_next)})
    elif status == 0:
        if rain_mm is not None and rain_mm >= 20:
            items.append({"code": "no_irrigation_rain", "level": "ok", "rain": round(rain_mm)})
        else:
            items.append({"code": "no_irrigation", "level": "ok", "days": int(days_to_next)})

    if stress_cls == 3:
        items.append({"code": "stress_severe", "level": "danger"})
    elif stress_cls == 2:
        items.append({"code": "stress_moderate", "level": "warn"})
    elif stress_cls == 1:
        items.append({"code": "stress_mild", "level": "info"})
    elif stress_cls == 0:
        items.append({"code": "stress_none", "level": "ok"})

    if not flooded and smi is not None and smi > 0.9 and (rain_mm or 0) > 50:
        items.append({"code": "drain_water", "level": "warn"})
    if flooded and stage in (1, 2, 3):
        items.append({"code": "tip_rice_water", "level": "info"})
    items.append({"code": STAGE_TIP.get(int(stage), "tip_mid"), "level": "info"})
    return items
