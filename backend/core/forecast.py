"""
Rain forecast in the irrigation advice (live mode only - it needs today's forecast).

The water balance looks back at the last 8-day period. Before telling a farmer to irrigate, check the next days:
if enough rain is coming soon, waiting saves water, diesel / electricity and labour.

  wait_for_rain    irrigation is due ("soon" / "now") but the effective rain of the next 3 days covers most of it
  heavy_rain_ahead 50 mm or more in 3 days: keep field drains open (not for paddy, which is kept flooded)
  Urgent cases are never delayed - a crop already badly short of water should get water now.
"""
from core.crops import CROPS

EFFECTIVE = 0.8          # share of rain that reaches the roots (same as the water balance)
COVER = 0.6              # wait if the coming rain covers at least 60% of the water needed
HEAVY_MM = 50


def apply(report, days, crop):
    """days: [{"date", "rain", "tmax", "tmin"}, ...] from today on. Adds report["forecast"] and adjusts advice."""
    if not days:
        return report
    rain = [float(d["rain"]) if d.get("rain") is not None else 0.0 for d in days]
    rain_3d = round(sum(rain[:3]), 1)
    report["forecast"] = {"days": [{"date": d["date"], "rain": round(r, 1),
                                    "tmax": None if d.get("tmax") is None else round(float(d["tmax"])),
                                    "tmin": None if d.get("tmin") is None else round(float(d["tmin"]))}
                                   for d, r in zip(days, rain)],
                          "rain_3d": rain_3d, "rain_7d": round(sum(rain), 1)}
    water = report.get("water") or {}
    status = water.get("status", -1)
    need_mm = (water.get("deficit_mm") or 0) if status >= 1 else 0
    if status in (1, 2) and need_mm > 0 and EFFECTIVE * rain_3d >= COVER * need_mm:
        wettest = max(range(min(3, len(rain))), key=lambda i: rain[i])
        water["wait_for_rain"] = True
        water["rain_expected_mm"] = round(rain_3d)
        report["advice"] = [a for a in report["advice"] if a["code"] not in ("irrigate_soon", "irrigate_now")]
        report["advice"].insert(0, {"code": "wait_for_rain", "level": "ok", "rain": round(rain_3d), "days": wettest})
    elif rain_3d >= HEAVY_MM and not CROPS.get(crop, {}).get("flooded", False):
        report["advice"].insert(0, {"code": "heavy_rain_ahead", "level": "warn", "rain": round(rain_3d)})
    return report
