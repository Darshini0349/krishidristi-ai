"""
Daily irrigation alerts for agriculture officers.

Every morning (ALERT_HOUR, India time) each district that an officer follows is re-checked:
  1. every field farmers checked in the last FIELD_DAYS days is analysed again with today's weather and rain
     forecast (satellite data is reused within its 8-day period, so this is quick after the first field)
  2. the fields are grouped by village: irrigate today / wait, rain is coming / next irrigation on a date
  3. the summary is saved (the dashboard shows it) and sent as a phone / browser notification (Web Push)

Web Push needs no account or paid service: the server makes its own key pair once (outputs/push_key.pem,
kept out of git) and the officer's browser gives a subscription address when they press "Turn on alerts".
Notifications only work when the app is opened over https or on localhost (not over a plain http Wi-Fi address).
"""
import base64
import datetime as dt
import json
import threading
import time
from zoneinfo import ZoneInfo

import config
from api import db, geo, live
from api.store import NotReady
from core import notify_text

IST = ZoneInfo("Asia/Kolkata")
ALERT_HOUR = getattr(config, "ALERT_HOUR", 6)          # 6 AM: before farmers start irrigating
FIELD_DAYS = 60                                        # fields checked in the last 60 days are followed
MAX_FIELDS = 300                                       # per district per day
KEY_FILE = config.OUTPUT_DIR / "push_key.pem"
CONTACT = getattr(config, "PUSH_CONTACT", "mailto:alerts@krishidrishti.example")
_state = {"running": set(), "thread": None, "lock": threading.Lock(), "last": {}}


# ------------------------------------------------------------------ Web Push keys
def _key():
    """The server's VAPID key pair (made once). -> public key in the form browsers want."""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    if KEY_FILE.exists():
        priv = serialization.load_pem_private_key(KEY_FILE.read_bytes(), password=None)
    else:
        priv = ec.generate_private_key(ec.SECP256R1())
        KEY_FILE.parent.mkdir(parents=True, exist_ok=True)
        KEY_FILE.write_bytes(priv.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                                serialization.NoEncryption()))
    raw = priv.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def public_key():
    return _key()


def _push(sub_row, payload):
    """-> True if delivered. Subscriptions the browser has dropped (404/410) are deleted."""
    try:
        from pywebpush import WebPushException, webpush
    except ImportError:
        return False
    _key()
    try:
        webpush(subscription_info=json.loads(sub_row["sub"]), data=json.dumps(payload),
                vapid_private_key=str(KEY_FILE), vapid_claims={"sub": CONTACT}, ttl=12 * 3600)
        return True
    except WebPushException as exc:
        code = getattr(exc.response, "status_code", None)
        if code in (404, 410):                       # the phone dropped this address: forget it everywhere
            db.remove_sub(sub_row["endpoint"])
            db.remove_farmer_sub(sub_row["endpoint"])
        return False
    except Exception:  # noqa: BLE001 - network problems: try again tomorrow
        return False


# ------------------------------------------------------------------ re-check the fields
def _recheck(store, row):
    """Today's report for a field the farmer checked before (same crop, same outline)."""
    shape = None
    lat, lon = row["lat"], row["lon"]
    if row.get("outline"):
        try:
            shape = geo.parse_outline(row["outline"])
            lat, lon = shape["lat"], shape["lon"]
        except geo.FieldError:
            shape = None
    out = None
    try:
        out = store.field(lat, lon, row["crop"], shape, True)
    except (NotReady, KeyError):
        out = None
    if out is None:
        out = live.field(lat, lon, row["crop"], shape, True)
    if out.get("needs_crop") or out.get("not_farm") or "crop" not in out:
        return None
    out["crop"]["source"] = row.get("crop_source") or out["crop"].get("source")
    out["field"] = geo.field_info(shape)
    return out


def _fmt_day(d):
    return f"{d.day} {d.strftime('%b')}"


def summarise(state, district, fields, today):
    """Group today's field results by village -> (title, body, detail)."""
    villages = {}
    for f in fields:
        v = f["village"] or "Other"
        row = villages.setdefault(v, {"village": v, "fields": 0, "today": 0, "urgent": 0, "wait": 0, "rain": 0,
                                      "next": None, "litres": 0.0})
        row["fields"] += 1
        water = f["water"]
        if f["wait_rain"]:
            row["wait"] += 1
            row["rain"] = max(row["rain"], round(f["rain_3d"] or 0))
        elif water in ("now", "urgent"):
            row["today"] += 1
            row["urgent"] += int(water == "urgent")
            if f["area_acres"] and f["apply_mm"]:
                row["litres"] += f["apply_mm"] * 4046.86 * f["area_acres"]
        elif water in ("soon", "none") and f["days_to_next"] is not None:
            nxt = today + dt.timedelta(days=max(int(f["days_to_next"]), 1))
            row["next"] = min(row["next"], nxt) if row["next"] else nxt
    rows = sorted(villages.values(), key=lambda r: (-r["urgent"], -r["today"], -r["wait"], r["village"]))
    for r in rows:
        r["litres"] = round(r["litres"], -2)
        r["next"] = r["next"].isoformat() if r["next"] else None
    today_v = [r for r in rows if r["today"]]
    wait_v = sorted((r for r in rows if r["wait"]), key=lambda r: -r["wait"])
    n_today = sum(r["today"] for r in rows)
    n_wait = sum(r["wait"] for r in rows)
    if today_v:
        title = f"{district}: irrigate today in {len(today_v)} village{'s' if len(today_v) > 1 else ''}"
    elif n_wait:
        title = f"{district}: do not irrigate today, rain is coming"
    else:
        title = f"{district}: no irrigation needed today"
    lines = []
    if today_v:
        lines.append("Irrigate today: " + ", ".join(f"{r['village']} ({r['today']})" for r in today_v[:5])
                     + (" ..." if len(today_v) > 5 else ""))
    if n_wait:
        rain = max(r["rain"] for r in rows)
        lines.append(f"Do not irrigate {n_wait} field{'s' if n_wait > 1 else ''}, about {rain} mm rain in 3 days: "
                     + ", ".join(f"{r['village']} ({r['wait']})" for r in wait_v[:4]) + (" ..." if len(wait_v) > 4 else ""))
    later = sorted((r for r in rows if r["next"] and not r["today"]), key=lambda r: r["next"])
    if later:
        lines.append("Next: " + ", ".join(f"{r['village']} on {_fmt_day(dt.date.fromisoformat(r['next']))}"
                                          for r in later[:3]))
    detail = {"villages": rows, "fields": len(fields), "irrigate_today": n_today, "wait_rain": n_wait,
              "litres_today": round(sum(r["litres"] for r in rows), -3)}
    return title, "\n".join(lines) or "All checked fields have enough water.", detail


def run_district(store, state, district, today=None, send=True):
    """Re-check every followed field of a district, save the alert and notify the officers who follow it."""
    today = today or dt.datetime.now(IST).date()
    key = (state.lower(), district.lower())
    with _state["lock"]:
        if key in _state["running"]:
            return None
        _state["running"].add(key)
    try:
        since = (today - dt.timedelta(days=FIELD_DAYS)).isoformat()
        rows = db.checks_for(state, district, since)[:MAX_FIELDS]
        fields, failed = [], 0
        for row in rows:
            if row["day"] == today.isoformat():            # already checked today (by the farmer or earlier run)
                fields.append(row)
                continue
            try:
                out = _recheck(store, row)
            except Exception:  # noqa: BLE001 - one bad field must not stop the district
                out = None
            if out is None:
                failed += 1
                continue
            db.log_check(out, state, district, row["village"], row.get("outline"), auto=True)
            fields.append({**row, "water": out["water"].get("name"), "wait_rain": int(bool(out["water"].get("wait_for_rain"))),
                           "apply_mm": out["water"].get("apply_mm"), "days_to_next": out["water"].get("days_to_next"),
                           "rain_3d": (out.get("forecast") or {}).get("rain_3d"),
                           "area_acres": (out.get("field") or {}).get("acres") or row["area_acres"]})
        _state["last"][key] = {"day": today.isoformat(), "fields": len(fields), "failed": failed}
        if not fields:
            return None
        title, body, detail = summarise(state, district, fields, today)
        detail["failed"] = failed
        sent = 0
        if send:
            payload = {"title": title, "body": body, "url": "/officer", "tag": f"kd-{district}"}
            sent = sum(_push(s, payload) for s in db.subs(state, district))
        alert_id = db.add_alert(state, district, today.isoformat(), title, body, detail, sent)
        return {"id": alert_id, "title": title, "body": body, "detail": detail, "sent": sent}
    finally:
        with _state["lock"]:
            _state["running"].discard(key)


def run_in_background(store, state, district):
    threading.Thread(target=run_district, args=(store, state, district), daemon=True).start()


def last_run(state, district):
    return _state["last"].get((state.lower(), district.lower()))


def is_running(state, district):
    return (state.lower(), district.lower()) in _state["running"]


# ------------------------------------------------------------------ farmers: one message per followed field
def run_farmers(store, today=None, only=None, force=False):
    """Re-check every field a farmer follows and send the water message in their language.
    A message goes out when the farmer must act (water now / urgent / wait for rain) or the advice changed.
    only: limit to these subscription rows. force: send even if nothing changed (first message after turning on)."""
    today = today or dt.datetime.now(IST).date()
    rows = only if only is not None else db.farmer_subs()
    done, sent = {}, 0
    for r in rows:
        if not force and r["last_day"] == today.isoformat():
            continue
        key = (r["lat"], r["lon"], r["crop"], r["outline"])
        if key not in done:
            try:
                out = _recheck(store, r)
            except Exception:  # noqa: BLE001
                out = None
            done[key] = out
            if out is not None and r["district"]:
                try:
                    db.log_check(out, r["state"], r["district"], r["village"], r["outline"], auto=True)
                except Exception:  # noqa: BLE001
                    pass
        out = done[key]
        if out is None:
            continue
        advice, lines = notify_text.message(out["water"], r["language"])
        if advice is None:
            continue
        if force or advice in notify_text.ACTION or advice != r["last_advice"]:
            payload = {"title": r["name"] or "KrishiDrishti", "body": "\n".join(lines), "url": r["url"] or "/",
                       "tag": f"kd-field-{r['lat']},{r['lon']}"}
            if _push({"endpoint": r["endpoint"], "sub": r["sub"]}, payload):
                sent += 1
        db.farmer_sent(r["endpoint"], r["lat"], r["lon"], today.isoformat(), advice)
    return sent


def farmer_first_message(store, row):
    """Send today's message right after the farmer turns it on (in the background: the check can take a while)."""
    threading.Thread(target=run_farmers, args=(store,), kwargs={"only": [row], "force": True}, daemon=True).start()


# ------------------------------------------------------------------ every morning
def _followed():
    return sorted({(s["state"], s["district"]) for s in db.subs()})


def _loop(store):
    done = None
    while True:
        now = dt.datetime.now(IST)
        if now.hour >= ALERT_HOUR and done != now.date():
            for state, district in _followed():
                last = db.alerts_for(state, district, 1)
                if last and last[0]["day"] == now.date().isoformat():
                    continue                                  # already sent today (e.g. the server restarted)
                try:
                    run_district(store, state, district, now.date())
                except Exception:  # noqa: BLE001 - keep the daily loop alive
                    pass
            try:
                run_farmers(store, now.date())
            except Exception:  # noqa: BLE001
                pass
            done = now.date()
        time.sleep(600)


def start(store):
    """Start the morning loop once (called when the server starts). The PC / server must be running at that time."""
    if _state["thread"] is None:
        _state["thread"] = threading.Thread(target=_loop, args=(store,), daemon=True)
        _state["thread"].start()
