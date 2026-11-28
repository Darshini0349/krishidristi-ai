"""
Report changes for plantations (coconut, arecanut, banana, mango, coffee) and pond crops (singhara, makhana).

  trees    green all year: no growth stages from the greenness curve, no crop-health score (it is calibrated on
           seasonal field crops), no rotation. The water balance still applies (steady Kc), with basin watering tips.
  wetland  grown in standing water: no irrigation advice, no crop-health score, no rotation.
"""
from core.crops import kind


def adjust(report, crop):
    k = kind(crop)
    report["crop"]["kind"] = k
    if k == "field":
        return report
    report["next_crops"] = []
    report["stress"] = {"class": -1, "name": "not_checked", "score": None, "vci": None, "wci": None,
                        "smi": report["stress"].get("smi")}
    advice = [a for a in report["advice"]
              if not a["code"].startswith(("stress_", "tip_")) and a["code"] != "drain_water"]
    if k == "tree":
        advice.append({"code": "tip_trees", "level": "info"})
    else:
        report["water"] = {**report["water"], "status": -1, "name": "pond", "deficit_mm": None, "apply_mm": 0,
                           "apply_cm": 0, "litres_per_acre": 0, "litres_field": None, "days_to_next": 0}
        advice = [a for a in advice if not a["code"].startswith(("irrigate", "no_irrigation"))]
        advice.insert(0, {"code": "pond_crop", "level": "info"})
    report["advice"] = advice
    return report
