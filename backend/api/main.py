"""
KrishiDrishti API.   uvicorn api.main:app --reload --port 8000   (docs: /docs)
"""
import datetime as dt
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import config
from api import alerts, db, geo, live, officer, places, report
from api.store import AREA, NotReady, Store
from core import district, rotation
from core.crops import CROPS

STATE = {}


@asynccontextmanager
async def lifespan(app):
    db.init()
    STATE["store"] = Store()
    alerts.start(STATE["store"])          # daily irrigation alerts for officers (every morning)
    yield


app = FastAPI(title="KrishiDrishti API", version="2.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


def store() -> Store:
    return STATE["store"]


@app.get("/api/meta")
def meta():
    s = store()
    m = s.meta or {}
    best = None
    if s.metrics:
        b = s.metrics["best_model"]
        best = {"name": b, **{k: s.metrics["models"][b][k] for k in ("overall_accuracy", "kappa", "macro_f1")}}
    return {
        "ready": s.ready, "languages": config.LANGUAGES,
        "season": m.get("season", config.CURRENT_SEASON), "season_type": m.get("season_type", config.CURRENT_SEASON_TYPE),
        "classes": m.get("classes", []), "crop_colors": m.get("crop_colors", {}),
        "bounds": m.get("bounds_latlon"), "periods": m.get("periods", []), "advisory_period": m.get("advisory_period"),
        "best_model": best, "districts_ready": district.data() is not None,
        "crops": {k: {"emoji": v["emoji"], "water": v["water"], "family": v["family"], "kind": v.get("kind", "field")}
                  for k, v in CROPS.items()},
    }


@app.get("/api/field")
def field(lat: float = Query(..., ge=-90, le=90), lon: float = Query(..., ge=-180, le=180),
          crop: str | None = Query(None, max_length=40), outline: str | None = Query(None, max_length=2000),
          lang: str = Query("en", max_length=5), force: bool = False,
          state: str | None = Query(None, max_length=80), district_name: str | None = Query(None, alias="district", max_length=80)):
    """
    One field: a point, or the outline the farmer drew ('lat,lon;lat,lon;...').
    Inside the exported map area the answer comes from the maps; anywhere else in India from live mode.
    force=true skips the 'this is not farmland' check after the farmer confirms it is their field.
    state/district: what the farmer chose; the district of the marked spot (from its place name) is used first.
    """
    if crop is not None and crop not in CROPS:
        raise HTTPException(400, "unknown crop")
    shape = None
    if outline:
        try:
            shape = geo.parse_outline(outline)
        except geo.FieldError as exc:
            raise HTTPException(400, str(exc))
        lat, lon = shape["lat"], shape["lon"]
    try:
        out = store().field(lat, lon, crop, shape, force)
    except (NotReady, KeyError):
        out = None
    if out is None:
        try:
            out = live.field(lat, lon, crop, shape, force)
        except live.LiveError as exc:
            raise HTTPException(503, str(exc))
        except KeyError as exc:
            raise HTTPException(404, str(exc).strip("'"))
    out["place"] = geo.place(lat, lon, lang)
    out["field"] = geo.field_info(shape)
    if not out.get("not_farm"):
        add_district(out, lat, lon, lang, state, district_name)
    log_check(out, lat, lon, lang, state, district_name, outline)
    return out


def log_check(out, lat, lon, lang, state, district_name, outline=None):
    """Remember the result for the officer's district view (finished reports only)."""
    if out.get("not_farm") or out.get("needs_crop") or "crop" not in out:
        return
    here = (out["place"] if lang == "en" else geo.place(lat, lon, "en")) or {}
    d = out.get("district")
    s, n = (d["state"], d["district"]) if d else (here.get("state") or state, here.get("district") or district_name)
    try:
        db.log_check(out, s, n, here.get("village"), outline)
    except Exception:  # noqa: BLE001 - the farmer's answer must not fail because of the log
        pass


def add_district(out, lat, lon, lang, state, district_name):
    """District crop statistics: common crops of the district, and next crops that really grow there."""
    if district.data() is None:
        return
    here = out["place"] if lang == "en" else geo.place(lat, lon, "en")
    entry = district.find(here.get("state"), here.get("district")) if here else None
    entry = entry or district.find(state, district_name)
    if entry is None:
        return
    day = out.get("advisory_date")
    month = dt.date.fromisoformat(day).month if day else dt.date.today().month
    now = district.season_now(month)
    before = {"kharif": "summer", "rabi": "kharif", "summer": "rabi"}[now]
    out["district"] = {"state": entry["state"], "district": entry["district"], "season": now,
                       "common": district.common(entry, [now, before]),
                       "source": district.data()["source"], "years": district.data()["years"]}
    if out.get("crop") and out.get("season_type"):
        out["next_crops"] = rotation.recommend(out["crop"]["key"], out["season_type"], out.get("water_short", False),
                                               local=district.local_shares(entry))


@app.get("/api/districts")
def districts():
    """{state: [district, ...]} from the government district crop statistics."""
    found = district.listing()
    if found is None:
        raise HTTPException(503, "District table not ready - run: python prepare_districts.py")
    return {"states": found}


@app.get("/api/district_location")
def district_location(state: str = Query(..., max_length=80), name: str = Query(..., max_length=80)):
    """Where a district is, so the map can fly there."""
    hit = places.district(state, name)
    if hit is None:
        raise HTTPException(404, "district not found on the map")
    return hit


@app.get("/api/coverage")
def coverage(state: str = Query(..., max_length=80), name: str = Query(..., max_length=80)):
    """Can the app name crops by itself in this district? (else the app says "coming soon")."""
    hit = places.district(state, name)
    if hit is None:
        return {"crop_detection": "unknown"}
    from karnataka import predict as karnataka_model
    ok = live._near_labels(hit["lat"], hit["lon"]) or karnataka_model.covers(hit["lat"], hit["lon"])
    return {"crop_detection": "available" if ok else "coming_soon"}


@app.get("/api/place")
def place_name(lat: float = Query(..., ge=-90, le=90), lon: float = Query(..., ge=-180, le=180),
               lang: str = Query("en", max_length=5)):
    """Village / sub-district / district / state for a point (shown on the map while marking the field)."""
    return geo.place(lat, lon, lang) or {}


@app.get("/api/layer/{name}.png")
def layer(name: str):
    if name not in ("crop", "stage", "stress", "irrigation"):
        raise HTTPException(404, "unknown layer")
    f = AREA / f"{name}.png"
    if not f.exists():
        raise HTTPException(503, "Maps are not ready yet - run: python run_pipeline.py map")
    return FileResponse(f, media_type="image/png", headers={"Cache-Control": "no-cache"})


@app.get("/api/summary")
def summary():
    if store().summary is None:
        raise HTTPException(503, "Maps are not ready yet - run: python run_pipeline.py map")
    return store().summary


@app.get("/api/metrics")
def metrics():
    if store().metrics is None:
        raise HTTPException(503, "No trained model yet - run: python run_pipeline.py train")
    return store().metrics


@app.get("/api/rotation")
def next_crop(crop: str, season: str = None, water_short: bool = False):
    if crop not in CROPS:
        raise HTTPException(404, "unknown crop")
    return rotation.recommend(crop, season or config.CURRENT_SEASON_TYPE, water_short)


class FeedbackIn(BaseModel):
    lat: float
    lon: float
    predicted: str = Field(..., max_length=40)
    actual: str = Field(..., max_length=40)
    language: str = Field("en", max_length=5)


@app.post("/api/feedback")
def feedback(body: FeedbackIn):
    if body.actual not in CROPS:
        raise HTTPException(400, "unknown crop")
    return {"id": db.add(body.lat, body.lon, body.predicted, body.actual, body.language)}


@app.get("/api/feedback")
def feedback_list():
    return db.all_rows()


@app.post("/api/feedback/export")
def feedback_export():
    path, n = db.export_labels()
    return {"file": str(path), "rows": n}


class AdviceFeedbackIn(BaseModel):
    lat: float
    lon: float
    crop: str = Field(..., max_length=40)
    stress: str = Field("", max_length=20)
    water: str = Field("", max_length=20)
    helpful: bool
    language: str = Field("en", max_length=5)


@app.post("/api/advice_feedback")
def advice_feedback(body: AdviceFeedbackIn):
    """The farmer says whether the water / health advice matched what they see in the field."""
    return {"id": db.add_advice_feedback(body.lat, body.lon, body.crop, body.stress, body.water, body.helpful,
                                         body.language)}


# ------------------------------------------------------------------ accuracy (how often is it right?)
@app.get("/api/accuracy")
def accuracy():
    out = {"model": None, "training_area": None, "crop_feedback": None, "advice_feedback": None,
           "checks": db.checks_count(), "near_km": live.MAX_LABEL_KM}
    m = store().metrics
    if m:
        b = m["best_model"]
        best = m["models"][b]
        out["model"] = {
            "name": b, "season": m.get("train_season"), "n_test": best["n_test"],
            "overall_accuracy": best["overall_accuracy"], "kappa": best["kappa"], "macro_f1": best["macro_f1"],
            "per_crop": [{"crop": c, "f1": r["f1-score"], "precision": r["precision"], "recall": r["recall"],
                          "fields": int(r["support"])} for c, r in best["per_class"].items()],
            "all_models": {k: v["overall_accuracy"] for k, v in m["models"].items()},
        }
    labels = config.PROCESSED_DIR / "labels_clean.csv"
    if labels.exists():
        import pandas as pd
        df = pd.read_csv(labels)
        sample = df.sample(min(len(df), 1500), random_state=0)
        out["training_area"] = {
            "fields": int(len(df)), "sources": sorted(df["source"].dropna().unique().tolist()) if "source" in df else [],
            "bounds": [[float(df.lat.min()), float(df.lon.min())], [float(df.lat.max()), float(df.lon.max())]],
            "points": [[round(a, 3), round(b, 3)] for a, b in zip(sample.lat, sample.lon)]}
    rows = [r for r in db.all_rows() if r["predicted"] not in ("unknown", "", None)]
    if rows:
        per = {}
        for r in rows:
            p = per.setdefault(r["predicted"], {"crop": r["predicted"], "answers": 0, "right": 0})
            p["answers"] += 1
            p["right"] += int(r["correct"])
        out["crop_feedback"] = {"answers": len(rows), "right": sum(r["correct"] for r in rows),
                                "per_crop": sorted(per.values(), key=lambda x: -x["answers"])}
    try:                                         # add-on: Karnataka models (backend/karnataka)
        from karnataka import predict as karnataka_model
        out["karnataka"] = karnataka_model.summary()
    except Exception:  # noqa: BLE001
        out["karnataka"] = None
    adv = db.advice_rows()
    if adv:
        per = {}
        for r in adv:
            p = per.setdefault(r["water"] or "unknown", {"water": r["water"] or "unknown", "answers": 0, "helpful": 0})
            p["answers"] += 1
            p["helpful"] += int(r["helpful"])
        out["advice_feedback"] = {"answers": len(adv), "helpful": sum(r["helpful"] for r in adv),
                                  "per_water": sorted(per.values(), key=lambda x: -x["answers"])}
    return out


# ------------------------------------------------------------------ officer: one district
@app.get("/api/officer/districts")
def officer_districts():
    return officer.district_choices()


@app.get("/api/officer/district")
def officer_district(state: str = Query(..., max_length=80), district_name: str = Query(..., alias="district", max_length=80),
                     days: int = Query(30, ge=1, le=365)):
    return officer.district_report(state, district_name, days)


@app.get("/api/officer/district_layer")
def officer_layer(state: str = Query(..., max_length=80), district_name: str = Query(..., alias="district", max_length=80)):
    try:
        return officer.district_layer(state, district_name)
    except live.LiveError as exc:
        raise HTTPException(503, str(exc))
    except LookupError as exc:
        raise HTTPException(404, str(exc))
    except Exception as exc:  # noqa: BLE001 - Earth Engine errors
        raise HTTPException(502, f"Satellite layer failed: {str(exc)[:200]}")


@app.get("/api/officer/district_layer_stats")
def officer_layer_stats(state: str = Query(..., max_length=80), district_name: str = Query(..., alias="district", max_length=80)):
    try:
        return officer.district_layer_stats(state, district_name)
    except live.LiveError as exc:
        raise HTTPException(503, str(exc))
    except LookupError as exc:
        raise HTTPException(404, str(exc))
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(502, f"Satellite numbers failed: {str(exc)[:200]}")


# ------------------------------------------------------------------ officer: daily irrigation alerts
class SubIn(BaseModel):
    sub: dict
    state: str = Field(..., max_length=80)
    district: str = Field(..., max_length=80)


class EndpointIn(BaseModel):
    endpoint: str = Field(..., max_length=1000)


@app.get("/api/push/key")
def push_key():
    return {"key": alerts.public_key()}


@app.post("/api/push/subscribe")
def push_subscribe(body: SubIn):
    if not str(body.sub.get("endpoint", "")).startswith("https://"):
        raise HTTPException(400, "bad subscription")
    db.add_sub(body.sub, body.state, body.district)
    return {"ok": True}


@app.post("/api/push/unsubscribe")
def push_unsubscribe(body: EndpointIn):
    db.remove_sub(body.endpoint)
    return {"ok": True}


@app.post("/api/push/test")
def push_test(body: EndpointIn):
    row = next((s for s in db.subs() if s["endpoint"] == body.endpoint), None)
    if row is None:
        raise HTTPException(404, "alerts are not turned on in this browser")
    ok = alerts._push(row, {"title": "KrishiDrishti test", "body": f"Alerts for {row['district']} are working.",
                            "url": "/officer", "tag": "kd-test"})
    if not ok:
        raise HTTPException(502, "could not deliver - check the internet connection")
    return {"ok": True}


class FarmerSubIn(BaseModel):
    sub: dict
    lat: float = Field(..., ge=-90, le=90)
    lon: float = Field(..., ge=-180, le=180)
    outline: str | None = Field(None, max_length=4000)
    crop: str = Field(..., max_length=40)
    crop_source: str = Field("farmer", max_length=20)
    language: str = Field("en", max_length=5)
    name: str = Field("", max_length=80)
    url: str = Field("/", max_length=4500)


class FarmerOffIn(BaseModel):
    endpoint: str = Field(..., max_length=1000)
    lat: float
    lon: float


@app.post("/api/push/farmer_subscribe")
def farmer_subscribe(body: FarmerSubIn):
    """Daily water message for one field, in the farmer's language. The first message is sent right away."""
    if not str(body.sub.get("endpoint", "")).startswith("https://"):
        raise HTTPException(400, "bad subscription")
    if not body.url.startswith("/"):
        raise HTTPException(400, "bad link")
    here = geo.place(body.lat, body.lon, "en") or {}
    d = None
    try:
        from core import district as district_data
        d = district_data.find(here.get("state"), here.get("district"))
    except Exception:  # noqa: BLE001
        d = None
    state = d["state"] if d else here.get("state")
    dist = d["district"] if d else here.get("district")
    db.add_farmer_sub(body.sub, body.lat, body.lon, body.outline, body.crop, body.crop_source, body.language,
                      body.name, body.url, state, dist, here.get("village"))
    row = next(r for r in db.farmer_subs(body.sub["endpoint"])
               if r["lat"] == round(body.lat, 5) and r["lon"] == round(body.lon, 5))
    alerts.farmer_first_message(store(), row)
    return {"ok": True}


@app.post("/api/push/farmer_unsubscribe")
def farmer_unsubscribe(body: FarmerOffIn):
    db.remove_farmer_sub(body.endpoint, body.lat, body.lon)
    return {"ok": True}


@app.get("/api/officer/alerts")
def officer_alerts(state: str = Query(..., max_length=80), district_name: str = Query(..., alias="district", max_length=80)):
    return {"alerts": db.alerts_for(state, district_name), "running": alerts.is_running(state, district_name),
            "followers": len(db.subs(state, district_name)), "hour": alerts.ALERT_HOUR,
            "last_run": alerts.last_run(state, district_name)}


@app.get("/api/officer/report.pdf")
def officer_report(state: str = Query(..., max_length=80), district_name: str = Query(..., alias="district", max_length=80),
                   days: int = Query(30, ge=1, le=365)):
    """Printable district report for the officer."""
    from fastapi.responses import Response
    pdf = report.district_pdf(state, district_name, days)
    name = f"KrishiDrishti_{district_name}_{dt.date.today().isoformat()}.pdf".replace(" ", "_")
    return Response(pdf, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{name}"'})


@app.post("/api/officer/alerts/run")
def officer_alerts_run(state: str = Query(..., max_length=80), district_name: str = Query(..., alias="district", max_length=80)):
    """Make today's alert now (it is also made every morning by itself)."""
    alerts.run_in_background(store(), state, district_name)
    return {"started": True}


@app.post("/api/reload")
def reload():
    store().reload()
    district.reload()
    return {"ready": store().ready}


DIST = config.ROOT / "frontend" / "dist"
if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        f = DIST / path
        if path and f.is_file():
            return FileResponse(f)
        return FileResponse(DIST / "index.html")
