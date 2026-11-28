import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useLang } from "../i18n/index.jsx";
import { api } from "../lib/api.js";
import "../i18n/accuracy_strings.js";
import { MapIcon, Pin } from "../components/Icons.jsx";
import "../i18n/district_strings.js";

const KEY = "kd_area";                      // last state + district, remembered on the phone
const SELECT = {
  width: "100%", minHeight: 64, padding: "10px 14px", borderRadius: 16, border: "2px solid var(--line)",
  background: "#fff", color: "var(--ink)", fontSize: "1.2rem", fontFamily: "inherit", fontWeight: 600,
};
const LABEL = { display: "block", margin: "18px 0 6px", fontWeight: 700, fontSize: "1.1rem", color: "var(--leaf-dark)" };

function remembered() {
  try { return JSON.parse(localStorage.getItem(KEY) || "{}"); } catch { return {}; }
}

// Step 1 of checking a field: the farmer picks the state and district, the map then opens on that district.
export default function DistrictPick() {
  const { t } = useLang();
  const nav = useNavigate();
  const [list, setList] = useState(null);       // {state: [districts]}
  const [noData, setNoData] = useState(false);
  const [state, setState] = useState(() => remembered().state || "");
  const [district, setDistrict] = useState(() => remembered().district || "");
  const [busy, setBusy] = useState(null);       // null | "district" | "gps"
  const [msg, setMsg] = useState(null);
  const [cover, setCover] = useState(null);     // can the app name crops here by itself?

  useEffect(() => {
    setCover(null);
    if (!state || !district) return;
    let live = true;
    api.coverage(state, district).then((c) => live && setCover(c.crop_detection)).catch(() => {});
    return () => { live = false; };
  }, [state, district]);

  useEffect(() => {
    api.districts().then((d) => setList(d.states)).catch(() => setNoData(true));
  }, []);

  const states = list ? Object.keys(list) : [];
  const districts = list && list[state] ? list[state] : [];

  const go = () => {
    setMsg(null);
    setBusy("district");
    try { localStorage.setItem(KEY, JSON.stringify({ state, district })); } catch { /* ignore */ }
    api.districtLocation(state, district)
      .then((p) => {
        const q = new URLSearchParams({ lat: p.lat.toFixed(5), lon: p.lon.toFixed(5), zoom: "11", state, district });
        nav(`/map?${q.toString()}`);
      })
      .catch(() => { setBusy(null); setMsg(t("ui.district_not_found")); });
  };

  const gps = () => {
    setMsg(null);
    if (!("geolocation" in navigator)) { setMsg(t("ui.location_denied")); return; }
    setBusy("gps");
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const q = new URLSearchParams({ lat: pos.coords.latitude.toFixed(6), lon: pos.coords.longitude.toFixed(6) });
        if (state && district) { q.set("state", state); q.set("district", district); }
        nav(`/map?${q.toString()}`);
      },
      () => { setBusy(null); setMsg(t("ui.location_denied")); },
      { enableHighAccuracy: true, timeout: 15000, maximumAge: 60000 }
    );
  };

  return (
    <main className="farmer-page">
      <h1 style={{ fontSize: "1.7rem", margin: "6px 0 4px", color: "var(--leaf-dark)" }}>{t("ui.where_field")}</h1>

      {noData ? (
        <div className="banner warn" role="status">{t("ui.no_district_data")}</div>
      ) : (
        <>
          <label style={LABEL} htmlFor="kd-state">{t("ui.choose_state")}</label>
          <select id="kd-state" style={SELECT} value={state} disabled={!list}
                  onChange={(e) => { setState(e.target.value); setDistrict(""); }}>
            <option value="">{list ? t("ui.pick_state") : "…"}</option>
            {states.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>

          <label style={LABEL} htmlFor="kd-district">{t("ui.choose_district")}</label>
          <select id="kd-district" style={SELECT} value={district} disabled={!districts.length}
                  onChange={(e) => setDistrict(e.target.value)}>
            <option value="">{t("ui.pick_district")}</option>
            {districts.map((d) => <option key={d} value={d}>{d}</option>)}
          </select>

          {cover === "available" && <p className="cover-ok">✓ {t("ui.detect_ok")}</p>}
          {cover === "coming_soon" && (
            <div className="soon" role="status">
              <strong>⏳ {t("ui.detect_soon_title")}</strong>
              <p>{t("ui.detect_soon_text")}</p>
            </div>
          )}

          <div className="big-actions" style={{ marginTop: 24 }}>
            <button className="big-btn primary" onClick={go} disabled={!state || !district || busy}>
              <span className="big-icon"><MapIcon size={40} /></span>
              <span>{busy === "district" ? t("ui.finding_district") : t("ui.show_district")}</span>
            </button>
          </div>
        </>
      )}

      <div className="big-actions" style={{ marginTop: 16 }}>
        <button className="big-btn secondary" onClick={gps} disabled={busy}>
          <span className="big-icon"><Pin size={40} /></span>
          <span>{busy === "gps" ? t("ui.finding_location") : t("ui.use_gps")}</span>
        </button>
      </div>

      {msg && (
        <div className="banner info" role="alert">
          {msg}
          <button className="inline-btn" onClick={() => nav("/map")}>{t("ui.pick_on_map")}</button>
        </div>
      )}
    </main>
  );
}
