"""SQLite: farmer feedback on the detected crop (becomes new ground truth)."""
import csv
import json
import sqlite3
from datetime import datetime

import config


def _conn():
    config.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(config.DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init():
    with _conn() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT, lat REAL, lon REAL, predicted TEXT, actual TEXT,
            correct INTEGER, language TEXT, created_at TEXT)""")
    init_more()


def add(lat, lon, predicted, actual, language):
    with _conn() as con:
        cur = con.execute(
            "INSERT INTO feedback (lat, lon, predicted, actual, correct, language, created_at) VALUES (?,?,?,?,?,?,?)",
            (lat, lon, predicted, actual, int(predicted == actual), language, datetime.now().isoformat(timespec="seconds")))
        return cur.lastrowid


def all_rows():
    with _conn() as con:
        return [dict(r) for r in con.execute("SELECT * FROM feedback ORDER BY id DESC").fetchall()]


def export_labels():
    """Write farmer-confirmed crops as a label file the pipeline picks up next time."""
    rows = all_rows()
    out = config.LABELS_DIR / "farmer_feedback.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "lat", "lon", "crop", "date"])
        for r in rows:
            w.writerow([f"fb_{r['id']}", r["lat"], r["lon"], r["actual"], r["created_at"][:10]])
    return out, len(rows)


# ------------------------------------------------------------------ field checks (officer view)
CHECK_COLS = ["lat", "lon", "day", "state", "district", "village", "crop", "crop_source", "stage", "stress_class",
              "stress", "water_status", "water", "apply_mm", "deficit_mm", "wait_rain", "area_acres", "created_at",
              "outline", "rain_3d", "days_to_next", "auto"]
NEW_COLS = {"outline": "TEXT", "rain_3d": "REAL", "days_to_next": "INTEGER", "auto": "INTEGER"}


def init_more():
    with _conn() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS checks (
            lat REAL, lon REAL, day TEXT, state TEXT, district TEXT, village TEXT,
            crop TEXT, crop_source TEXT, stage TEXT, stress_class INTEGER, stress TEXT,
            water_status INTEGER, water TEXT, apply_mm REAL, deficit_mm REAL, wait_rain INTEGER,
            area_acres REAL, created_at TEXT, PRIMARY KEY (lat, lon, day))""")
        have = {r["name"] for r in con.execute("PRAGMA table_info(checks)").fetchall()}
        for col, kind in NEW_COLS.items():          # tables made by the first version get the new columns
            if col not in have:
                con.execute(f"ALTER TABLE checks ADD COLUMN {col} {kind}")
        con.execute("CREATE INDEX IF NOT EXISTS checks_district ON checks (state, district)")
        con.execute("""CREATE TABLE IF NOT EXISTS advice_feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT, lat REAL, lon REAL, crop TEXT, stress TEXT, water TEXT,
            helpful INTEGER, language TEXT, created_at TEXT)""")
        con.execute("""CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT, state TEXT, district TEXT, day TEXT, title TEXT, body TEXT,
            detail TEXT, sent INTEGER, created_at TEXT)""")
        con.execute("""CREATE TABLE IF NOT EXISTS farmer_subs (
            endpoint TEXT, lat REAL, lon REAL, sub TEXT, outline TEXT, crop TEXT, crop_source TEXT, language TEXT,
            name TEXT, url TEXT, state TEXT, district TEXT, village TEXT, last_day TEXT, last_advice TEXT,
            created_at TEXT, PRIMARY KEY (endpoint, lat, lon))""")
        con.execute("""CREATE TABLE IF NOT EXISTS push_subs (
            endpoint TEXT PRIMARY KEY, sub TEXT, state TEXT, district TEXT, created_at TEXT)""")


def log_check(out, state, district, village=None, outline=None, auto=False):
    """One row per field per day (the latest check of the day wins). Only the field spot is kept, no names."""
    w, s = out.get("water", {}), out.get("stress", {})
    loc = out.get("location", {})
    acres = (out.get("field") or {}).get("acres")
    row = {
        "lat": round(loc["lat"], 4), "lon": round(loc["lon"], 4), "day": datetime.now().date().isoformat(),
        "state": state, "district": district, "village": village or (out.get("place") or {}).get("village"),
        "crop": out["crop"]["key"], "crop_source": out["crop"].get("source"), "stage": out.get("stage", {}).get("name"),
        "stress_class": s.get("class"), "stress": s.get("name"), "water_status": w.get("status"),
        "water": w.get("name"), "apply_mm": w.get("apply_mm"), "deficit_mm": w.get("deficit_mm"),
        "wait_rain": int(bool(w.get("wait_for_rain"))), "area_acres": acres,
        "created_at": datetime.now().isoformat(timespec="seconds"), "outline": outline,
        "rain_3d": (out.get("forecast") or {}).get("rain_3d"), "days_to_next": w.get("days_to_next"), "auto": int(auto),
    }
    with _conn() as con:
        con.execute(f"INSERT OR REPLACE INTO checks ({','.join(CHECK_COLS)}) VALUES ({','.join('?' * len(CHECK_COLS))})",
                    [row[c] for c in CHECK_COLS])


def check_districts():
    with _conn() as con:
        return [dict(r) for r in con.execute(
            "SELECT state, district, COUNT(DISTINCT lat || ',' || lon) AS fields, MAX(day) AS last_day "
            "FROM checks WHERE district IS NOT NULL GROUP BY state, district ORDER BY fields DESC").fetchall()]


def checks_for(state, district, since):
    """Latest check of every field in a district since a date."""
    with _conn() as con:
        rows = con.execute(
            "SELECT * FROM checks WHERE lower(state) = lower(?) AND lower(district) = lower(?) AND day >= ? "
            "ORDER BY day DESC, created_at DESC", (state, district, since)).fetchall()
    seen, out = set(), []
    for r in rows:
        key = (r["lat"], r["lon"])
        if key not in seen:
            seen.add(key)
            out.append(dict(r))
    return out


def add_advice_feedback(lat, lon, crop, stress, water, helpful, language):
    with _conn() as con:
        cur = con.execute(
            "INSERT INTO advice_feedback (lat, lon, crop, stress, water, helpful, language, created_at) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (lat, lon, crop, stress, water, int(helpful), language, datetime.now().isoformat(timespec="seconds")))
        return cur.lastrowid


def advice_rows():
    with _conn() as con:
        return [dict(r) for r in con.execute("SELECT * FROM advice_feedback ORDER BY id DESC").fetchall()]


def checks_count():
    with _conn() as con:
        r = con.execute("SELECT COUNT(*) AS n, COUNT(DISTINCT lat || ',' || lon) AS fields, "
                        "COUNT(DISTINCT district) AS districts FROM checks").fetchone()
        return dict(r)


# ------------------------------------------------------------------ irrigation alerts for officers
def add_alert(state, district, day, title, body, detail, sent):
    with _conn() as con:
        cur = con.execute("INSERT INTO alerts (state, district, day, title, body, detail, sent, created_at) "
                          "VALUES (?,?,?,?,?,?,?,?)", (state, district, day, title, body, json.dumps(detail), sent,
                                                       datetime.now().isoformat(timespec="seconds")))
        return cur.lastrowid


def alerts_for(state, district, limit=20):
    with _conn() as con:
        rows = con.execute("SELECT * FROM alerts WHERE lower(state) = lower(?) AND lower(district) = lower(?) "
                           "ORDER BY id DESC LIMIT ?", (state, district, limit)).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["detail"] = json.loads(d["detail"] or "{}")
        out.append(d)
    return out


def add_sub(sub, state, district):
    with _conn() as con:
        con.execute("INSERT OR REPLACE INTO push_subs VALUES (?,?,?,?,?)",
                    (sub["endpoint"], json.dumps(sub), state, district, datetime.now().isoformat(timespec="seconds")))


def remove_sub(endpoint):
    with _conn() as con:
        con.execute("DELETE FROM push_subs WHERE endpoint = ?", (endpoint,))


def subs(state=None, district=None):
    with _conn() as con:
        if state is None:
            rows = con.execute("SELECT * FROM push_subs").fetchall()
        else:
            rows = con.execute("SELECT * FROM push_subs WHERE lower(state) = lower(?) AND lower(district) = lower(?)",
                               (state, district)).fetchall()
    return [dict(r) for r in rows]


# ------------------------------------------------------------------ farmer: daily water message for one field
def add_farmer_sub(sub, lat, lon, outline, crop, crop_source, language, name, url, state, district, village):
    with _conn() as con:
        con.execute("INSERT OR REPLACE INTO farmer_subs VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (sub["endpoint"], round(lat, 5), round(lon, 5), json.dumps(sub), outline, crop, crop_source,
                     language, name, url, state, district, village, None, None,
                     datetime.now().isoformat(timespec="seconds")))


def remove_farmer_sub(endpoint, lat=None, lon=None):
    with _conn() as con:
        if lat is None:
            con.execute("DELETE FROM farmer_subs WHERE endpoint = ?", (endpoint,))
        else:
            con.execute("DELETE FROM farmer_subs WHERE endpoint = ? AND lat = ? AND lon = ?",
                        (endpoint, round(lat, 5), round(lon, 5)))


def farmer_subs(endpoint=None):
    with _conn() as con:
        if endpoint is None:
            rows = con.execute("SELECT * FROM farmer_subs").fetchall()
        else:
            rows = con.execute("SELECT * FROM farmer_subs WHERE endpoint = ?", (endpoint,)).fetchall()
    return [dict(r) for r in rows]


def farmer_sent(endpoint, lat, lon, day, advice):
    with _conn() as con:
        con.execute("UPDATE farmer_subs SET last_day = ?, last_advice = ? WHERE endpoint = ? AND lat = ? AND lon = ?",
                    (day, advice, endpoint, lat, lon))
