import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { useMeta } from "../App.jsx";
import { useLang } from "../i18n/index.jsx";
import { api } from "../lib/api.js";
import AreaMap from "../components/AreaMap.jsx";
import { Check } from "../components/Icons.jsx";
import "../i18n/check_strings.js";

const M2_PER_ACRE = 4046.86;

// Shown just below the hint at the top of the map
const PLACE_STYLE = {
  position: "absolute", top: 58, left: "50%", transform: "translateX(-50%)", zIndex: 900, margin: 0,
  padding: "6px 16px", borderRadius: 999, background: "rgba(255, 255, 255, 0.94)", color: "#1d2b1f",
  fontWeight: 700, maxWidth: "92%", textAlign: "center", boxShadow: "0 2px 8px rgba(0, 0, 0, 0.25)",
};

const VIEW_BTN = {
  position: "absolute", top: 104, right: 12, zIndex: 900, padding: "8px 14px", borderRadius: 12, border: "none",
  background: "#ffffff", color: "#1d2b1f", fontWeight: 700, fontSize: "1rem", boxShadow: "0 2px 8px rgba(0, 0, 0, 0.3)",
  cursor: "pointer",
};

const placeText = (p) => (p ? [p.village, p.subdistrict, p.district, p.state].filter(Boolean).join(", ") : "");

// Area of a small lat/lon polygon in acres (flat-earth approximation, fine for one field)
function acres(points) {
  const lat0 = points.reduce((s, p) => s + p.lat, 0) / points.length;
  const kx = 111320 * Math.cos((lat0 * Math.PI) / 180);
  const ky = 110540;
  let sum = 0;
  points.forEach((p, i) => {
    const q = points[(i + 1) % points.length];
    sum += p.lon * kx * (q.lat * ky) - q.lon * kx * (p.lat * ky);
  });
  return Math.abs(sum) / 2 / M2_PER_ACRE;
}

// The farmer taps the corners of the field; the outline is sent with the field request.
export default function MapPick() {
  const { t, lang } = useLang();
  const { meta } = useMeta();
  const nav = useNavigate();
  const [params] = useSearchParams();
  const [corners, setCorners] = useState([]);
  const [satellite, setSatellite] = useState(true);   // satellite photo, or street map with village names
  const [focus, setFocus] = useState(() => (
    params.get("lat")
      ? { lat: Number(params.get("lat")), lon: Number(params.get("lon")), zoom: Number(params.get("zoom")) || 17 }
      : null
  ));
  const chosenState = params.get("state");         // from the state / district page
  const chosenDistrict = params.get("district");

  useEffect(() => {
    if (focus || !("geolocation" in navigator)) return;
    navigator.geolocation.getCurrentPosition(
      (pos) => setFocus({ lat: pos.coords.latitude, lon: pos.coords.longitude }),
      () => {},
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 300000 }
    );
  }, [focus]);

  // Name of the place: the first corner the farmer tapped, otherwise the middle of the map
  const [view, setView] = useState(null);
  const [place, setPlace] = useState("");
  const spot = corners[0] || (view && view.zoom >= 11 ? view : null) || focus;
  const spotKey = spot ? `${spot.lat.toFixed(3)},${spot.lon.toFixed(3)}` : "";

  useEffect(() => {
    if (!spot) return undefined;
    let alive = true;
    setPlace("…");
    const timer = setTimeout(() => {
      api.place(spot.lat, spot.lon, lang || "en")
        .then((p) => { if (alive) setPlace(placeText(p) || "?"); })
        .catch(() => { if (alive) setPlace("?"); });
    }, 500);
    return () => { alive = false; clearTimeout(timer); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [spotKey, lang]);

  const addCorner = (p) => setCorners((c) => (c.length >= 30 ? c : [...c, p]));
  const size = corners.length >= 3 ? acres(corners) : 0;

  const check = () => {
    const lat = corners.reduce((s, p) => s + p.lat, 0) / corners.length;
    const lon = corners.reduce((s, p) => s + p.lon, 0) / corners.length;
    const outline = corners.map((p) => `${p.lat.toFixed(6)},${p.lon.toFixed(6)}`).join(";");
    const q = new URLSearchParams({ lat: lat.toFixed(6), lon: lon.toFixed(6), outline });
    if (chosenState && chosenDistrict) { q.set("state", chosenState); q.set("district", chosenDistrict); }
    nav(`/field?${q.toString()}`);
  };

  return (
    <main className="map-page">
      <p className="map-hint" role="status">
        {corners.length === 0 ? t("ui.draw_hint") : t("ui.corners", { n: corners.length })}
        {size > 0 && ` · ${t("ui.acres_label", { acres: size.toFixed(2) })}`}
      </p>
      {place && <p style={PLACE_STYLE}>📍 {place}</p>}
      <button style={VIEW_BTN} onClick={() => setSatellite((v) => !v)}>
        {satellite ? `🗺️ ${t("ui.map_view")}` : `🛰️ ${t("ui.satellite_view")}`}
      </button>
      <AreaMap
        bounds={meta?.bounds}
        layerUrl={meta?.ready?.maps ? api.layerUrl("crop") : null}
        opacity={0.35}
        outline={corners}
        drawing
        satellite={satellite}
        onPick={addCorner}
        className="full"
        focus={focus}
        onCenter={setView}
      />
      <div className="map-cta">
        <div className="draw-tools">
          <button className="tool-btn" onClick={() => setCorners((c) => c.slice(0, -1))} disabled={!corners.length}>
            ↶ {t("ui.undo")}
          </button>
          <button className="tool-btn" onClick={() => setCorners([])} disabled={!corners.length}>
            ✕ {t("ui.clear")}
          </button>
        </div>
        <button className="big-btn primary" disabled={corners.length < 3} onClick={check}>
          <span className="big-icon"><Check size={36} /></span>
          <span>{corners.length < 3 ? t("ui.min_corners") : t("ui.check_this_field")}</span>
        </button>
      </div>
    </main>
  );
}
