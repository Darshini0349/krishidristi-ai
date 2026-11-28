import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useMeta } from "../App.jsx";
import { useLang } from "../i18n/index.jsx";
import { myFields } from "../lib/api.js";
import { MapIcon, Pin } from "../components/Icons.jsx";
import "../i18n/district_strings.js";
import "../i18n/accuracy_strings.js";

function fieldLink(f) {
  const p = new URLSearchParams({ lat: f.lat, lon: f.lon });
  if (f.outline) p.set("outline", f.outline);
  if (f.chosen && f.crop) p.set("crop", f.crop);
  return `/field?${p.toString()}`;
}

export default function Home() {
  const { t } = useLang();
  const { meta, metaError } = useMeta();
  const nav = useNavigate();
  const [locating, setLocating] = useState(false);
  const [msg, setMsg] = useState(null);
  const [fields, setFields] = useState(myFields.list());
  const notReady = metaError || (meta && !meta.ready.model);

  const locate = () => {
    setMsg(null);
    if (!("geolocation" in navigator)) {
      setMsg(t("ui.location_denied"));
      return;
    }
    setLocating(true);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLocating(false);
        // open the map at the farmer's location so they can mark the corners of the field
        nav(`/map?lat=${pos.coords.latitude.toFixed(6)}&lon=${pos.coords.longitude.toFixed(6)}`);
      },
      () => {
        setLocating(false);
        setMsg(t("ui.location_denied"));
      },
      { enableHighAccuracy: true, timeout: 15000, maximumAge: 60000 }
    );
  };

  return (
    <main className="farmer-page">
      {notReady && <div className="banner warn" role="status">{t("ui.not_ready")}</div>}

      <div className="big-actions">
        {/* step 1: state and district, step 2: mark the field on the map */}
        <button className="big-btn primary" onClick={() => nav("/area")}>
          <span className="big-icon"><MapIcon size={40} /></span>
          <span>{t("ui.check_my_field")}</span>
        </button>
        <button className="big-btn secondary" onClick={locate} disabled={locating}>
          <span className="big-icon"><Pin size={40} /></span>
          <span>{locating ? t("ui.finding_location") : t("ui.use_gps")}</span>
        </button>
      </div>

      {msg && (
        <div className="banner info" role="alert">
          {msg}
          <button className="inline-btn" onClick={() => nav("/map")}>{t("ui.pick_on_map")}</button>
        </div>
      )}

      {fields.length > 0 && (
        <section className="my-fields">
          <h2>{t("ui.my_fields")}</h2>
          <ul>
            {fields.map((f, n) => (
              <li key={f.id}>
                <Link className="field-chip" to={fieldLink(f)}>
                  <span className="field-emoji" aria-hidden="true">{f.emoji || "🌱"}</span>
                  <span className="field-text">
                    <strong>{t("ui.field_n", { n: fields.length - n })}</strong>
                    <small>{f.crop ? t(`crops.${f.crop}`) : ""}</small>
                  </span>
                </Link>
                <button className="remove-btn" onClick={() => { myFields.remove(f.id); setFields(myFields.list()); }}>
                  {t("ui.delete")}
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}

      <footer className="farmer-foot">
        <Link to="/officer/accuracy">{t("ui.accuracy_link")}</Link>
        <span aria-hidden="true"> · </span>
        <Link to="/officer">{t("ui.officer")}</Link>
      </footer>
    </main>
  );
}
