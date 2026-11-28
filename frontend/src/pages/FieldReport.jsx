import { useEffect, useMemo, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { Bar, CartesianGrid, ComposedChart, Legend, Line, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useMeta } from "../App.jsx";
import { useLang } from "../i18n/index.jsx";
import { api, myFields } from "../lib/api.js";
import { getSubscription, PushError } from "../lib/push.js";
import AreaMap from "../components/AreaMap.jsx";
import { Check, Cross, Drop, Leaf, MapIcon, Speaker, StageIcon, Star, Bell } from "../components/Icons.jsx";
import "../i18n/district_strings.js";
import "../i18n/forecast_strings.js";
import "../i18n/crops_more_strings.js";
import "../i18n/accuracy_strings.js";

const STAGE_ORDER = ["pre_sowing", "initial", "development", "mid", "late", "harvested"];
const WATER_TONE = { "-1": "na", 0: "ok", 1: "soon", 2: "now", 3: "urgent" };
const STRESS_TONE = { "-1": "na", 0: "ok", 1: "mild", 2: "moderate", 3: "severe" };
const CARD_CODES = new Set(["irrigate_urgent", "irrigate_now", "irrigate_soon", "no_irrigation", "no_irrigation_rain",
  "wait_for_rain", "stress_none", "stress_mild", "stress_moderate", "stress_severe"]);
const FIELD_ERRORS = new Set(["field_too_big", "field_too_small", "bad_field"]);

function fmtDate(iso, lang) {
  try {
    return new Date(`${iso}T00:00:00`).toLocaleDateString(`${lang}-IN`, { day: "numeric", month: "long", year: "numeric" });
  } catch {
    return iso;
  }
}

function parseOutline(text) {
  if (!text) return null;
  const pts = text.split(";").map((pair) => pair.split(",").map(Number)).filter((p) => p.length === 2 && p.every(Number.isFinite));
  return pts.length >= 3 ? pts.map(([lat, lon]) => ({ lat, lon })) : null;
}

// Place name, field size and a small satellite map of the field
function FieldHeader({ place, acres, outline, point, t }) {
  const name = place ? [place.village, place.subdistrict, place.district].filter(Boolean).join(", ") : "";
  return (
    <section className="field-head">
      {(name || acres) && (
        <p className="place-line">
          📍 {name}
          {acres ? <span className="field-size">{t("ui.acres_label", { acres })}</span> : null}
        </p>
      )}
      <AreaMap className="mini" outline={outline} fitOutline={Boolean(outline)} picked={outline ? null : point}
               focus={outline ? null : point} interactive={false} />
    </section>
  );
}

// Rain expected over the next 7 days (live mode)
function RainStrip({ fc, lang, t }) {
  if (!fc?.days?.length) return null;
  let dayName;
  try {
    const fmt = new Intl.DateTimeFormat(`${lang}-IN`, { weekday: "short" });
    dayName = (d) => fmt.format(new Date(`${d}T12:00:00`));
  } catch {
    dayName = (d) => d.slice(5);
  }
  return (
    <section className="card" style={{ padding: "12px 14px" }}>
      <h2 className="card-label" style={{ margin: "0 0 8px" }}>🌧️ {t("ui.rain_forecast")}</h2>
      <div style={{ display: "grid", gridTemplateColumns: `repeat(${fc.days.length}, 1fr)`, gap: 4, textAlign: "center" }}>
        {fc.days.map((d, i) => {
          const r = d.rain || 0;
          const level = r >= 20 ? 3 : r >= 5 ? 2 : r >= 1 ? 1 : 0;
          return (
            <div key={d.date} style={{ padding: "6px 0", borderRadius: 12, background: level ? `rgba(31,111,197,${0.1 + level * 0.12})` : "transparent" }}>
              <div style={{ fontSize: "0.85rem", fontWeight: 700 }}>{i === 0 ? t("ui.today") : dayName(d.date)}</div>
              <div style={{ fontSize: "1.3rem", lineHeight: 1.4 }} aria-hidden="true">{["☀️", "🌦️", "🌧️", "⛈️"][level]}</div>
              <div style={{ fontSize: "0.85rem", fontWeight: 600 }}>{r >= 1 ? `${Math.round(r)} mm` : "–"}</div>
            </div>
          );
        })}
      </div>
    </section>
  );
}

// Crops most grown in the farmer's district (government crop statistics)
function DistrictCrops({ info, t }) {
  if (!info || !info.common?.length) return null;
  return (
    <section className="card" style={{ padding: "12px 16px" }}>
      <h2 className="card-label" style={{ margin: "0 0 6px" }}>🏘️ {t("ui.district_common", { district: info.district })}</h2>
      {[...new Set(info.common.map((c) => c.season))].map((season) => (
        <p key={season} style={{ margin: "0 0 4px", fontWeight: 600 }}>
          <span style={{ color: "var(--leaf-dark)" }}>{t(`seasons.${season}`)}: </span>
          {info.common.filter((c) => c.season === season).slice(0, 4)
            .map((c) => `${t(`crops.${c.crop}`)} ${Math.round(c.share)}%`).join(" · ")}
        </p>
      ))}
      <small style={{ color: "var(--muted)" }}>{t("ui.district_source", { years: info.years })}</small>
    </section>
  );
}

// Crop tiles in a useful order: the model's guesses, then the district's common crops, then the rest
function cropOrder(first, info, all) {
  const order = [...first, ...((info?.common || []).map((c) => c.crop)), ...all];
  return order.filter((k, i) => order.indexOf(k) === i && all.includes(k));
}

// No crop model covers this place yet: say so plainly instead of guessing
function ComingSoon({ t, small }) {
  return (
    <div className={`soon${small ? " small" : ""}`} role="status">
      <strong>⏳ {t("ui.detect_soon_title")}</strong>
      <p>{t("ui.detect_soon_text")}</p>
    </div>
  );
}

// What the satellite says about the crop name
function CheckBadge({ check, t, onChange }) {
  if (!check) return null;
  const reason = (r) => t(`check.${r.code}`, {
    crop: r.crop ? t(`crops.${r.crop}`) : "", other: r.other ? t(`crops.${r.other}`) : "",
  });
  if (check.verdict === "match") return <p className="check ok">✓ {t("check.ok")}</p>;
  return (
    <div className={`check ${check.verdict === "mismatch" ? "bad" : "maybe"}`} role="status">
      <strong>{check.verdict === "mismatch" ? "⚠ " : "? "}{t(check.verdict === "mismatch" ? "check.title_mismatch" : "check.title_unsure")}</strong>
      {check.reasons.map((r, i) => <p key={i}>{reason(r)}</p>)}
      {check.verdict === "mismatch" && <button className="pill" onClick={onChange}>{t("ui.change_crop")}</button>}
    </div>
  );
}

const ALERTS_KEY = "kd_field_alerts";
const alertList = () => { try { return JSON.parse(localStorage.getItem(ALERTS_KEY) || "[]"); } catch { return []; } };
const alertFor = (lat, lon) => alertList().find((a) => Math.abs(a.lat - lat) < 1e-5 && Math.abs(a.lon - lon) < 1e-5);

export default function FieldReport() {
  const { t, lang, speak, stopSpeaking, speaking } = useLang();
  const { meta } = useMeta();
  const [params, setParams] = useSearchParams();
  const nav = useNavigate();
  const lat = Number(params.get("lat"));
  const lon = Number(params.get("lon"));
  const chosen = params.get("crop");               // crop the farmer tapped
  const outlineText = params.get("outline");      // field corners the farmer marked
  const force = params.get("force") === "true";   // farmer confirmed it is a field
  const chosenState = params.get("state");        // state / district the farmer picked
  const chosenDistrict = params.get("district");
  const outline = useMemo(() => parseOutline(outlineText), [outlineText]);
  const point = useMemo(() => ({ lat, lon }), [lat, lon]);
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [slow, setSlow] = useState(false);
  const [step, setStep] = useState(0);            // loading message: field > satellite > weather > advice
  const [confirm, setConfirm] = useState("ask");   // ask | pick | done
  const [saved, setSaved] = useState(false);
  const [voiceNote, setVoiceNote] = useState(false);
  const [adviceAnswer, setAdviceAnswer] = useState(null);
  const [alertOn, setAlertOn] = useState(() => Boolean(alertFor(lat, lon)));
  const [alertBusy, setAlertBusy] = useState(false);
  const [alertMsg, setAlertMsg] = useState("");

  useEffect(() => {
    setData(null);
    setError(null);
    setSlow(false);
    setStep(0);
    setConfirm(chosen ? "done" : "ask");
    setAdviceAnswer(null);
    const timer = setTimeout(() => setSlow(true), 4000);
    const steps = setInterval(() => setStep((s) => Math.min(s + 1, 3)), 6000);
    api.field(lat, lon, { crop: chosen, outline: outlineText, lang, force, state: chosenState, district: chosenDistrict })
      .then(setData).catch((e) => setError(e)).finally(() => { clearTimeout(timer); clearInterval(steps); });
    return () => { clearTimeout(timer); clearInterval(steps); stopSpeaking(); };
  }, [lat, lon, chosen, outlineText, lang, force, chosenState, chosenDistrict, stopSpeaking]);

  const setParam = (key, value) => {
    const next = new URLSearchParams(params);
    next.set(key, value);
    setParams(next, { replace: true });
  };
  const markAgain = () => {
    const q = new URLSearchParams({ lat: lat.toFixed(6), lon: lon.toFixed(6) });
    if (chosenState && chosenDistrict) { q.set("state", chosenState); q.set("district", chosenDistrict); }
    nav(`/map?${q.toString()}`);
  };

  // the farmer tells us the crop: save it as a label and recompute the advice (it is still cross-checked)
  const pickCrop = (key, predicted) => {
    api.feedback({ lat, lon, predicted: predicted || "unknown", actual: key, language: lang }).catch(() => {});
    setParam("crop", key);
  };

  const water = data?.water;
  const waterHeadline = useMemo(() => {
    if (!water) return "";
    if (water.wait_for_rain) return t("water.wait_rain", { rain: water.rain_expected_mm });
    if (water.name === "soon" && water.days_to_next <= 0) return t("water.now");
    return t(`water.${water.name}`, { days: water.days_to_next });
  }, [water, t]);

  if (error) {
    const detail = error.message;
    const key = error.status === 400 && FIELD_ERRORS.has(detail) ? `ui.${detail}`
      : error.status === 404 ? "ui.outside_area" : error.status === 503 ? "ui.not_ready" : "ui.error";
    return (
      <main className="farmer-page">
        <div className="banner warn big" role="alert">{t(key)}</div>
        {error.status === 503 && <p className="err-detail">{detail}</p>}
        <button className="big-btn secondary" onClick={markAgain}>
          <span className="big-icon"><MapIcon size={40} /></span><span>{t("ui.mark_again")}</span>
        </button>
      </main>
    );
  }
  if (!data) {
    return (
      <main className="farmer-page center">
        <div className="sprout-loader" aria-hidden="true">🌱</div>
        <p className="loading-text" role="status">{t("ui.loading")}</p>
        {slow && <p className="loading-slow">{t(`ui.load_step_${step}`)}</p>}
        {slow && (
          <div aria-hidden="true" style={{ display: "flex", gap: 8, justifyContent: "center", marginTop: 8 }}>
            {[0, 1, 2, 3].map((k) => (
              <i key={k} style={{ width: 12, height: 12, borderRadius: 6, background: k <= step ? "var(--leaf)" : "var(--line)" }} />
            ))}
          </div>
        )}
      </main>
    );
  }

  const acres = data.field?.acres;
  const header = <FieldHeader place={data.place} acres={acres} outline={outline} point={point} t={t} />;

  if (data.not_farm) {
    return (
      <main className="farmer-page report">
        {header}
        <div className="banner warn big" role="alert">
          {t("ui.not_farm")}
          <p className="seen-as">{t("ui.seen_as", { what: t(`landcover.${data.landcover.top}`) })}</p>
          {["trees", "shrub_and_scrub"].includes(data.landcover.top) && <p className="seen-as">{t("ui.not_farm_trees_hint")}</p>}
          {["water", "flooded_vegetation"].includes(data.landcover.top) && <p className="seen-as">{t("ui.not_farm_water_hint")}</p>}
        </div>
        <button className="big-btn primary" onClick={markAgain}>
          <span className="big-icon"><MapIcon size={36} /></span><span>{t("ui.mark_again")}</span>
        </button>
        <button className="big-btn secondary" onClick={() => setParam("force", "true")}>
          <span className="big-icon"><Check size={32} /></span><span>{t("ui.still_my_field")}</span>
        </button>
      </main>
    );
  }

  if (data.needs_crop) {
    // under trees show plantation crops first, on water the pond crops
    const top = data.landcover?.top;
    const wantKind = ["trees", "shrub_and_scrub"].includes(top) ? "tree"
      : ["water", "flooded_vegetation"].includes(top) ? "wetland" : null;
    const kindFirst = wantKind ? Object.keys(meta?.crops || {}).filter((k) => meta.crops[k].kind === wantKind) : [];
    const keys = cropOrder([...kindFirst, ...data.top3.map((c) => c.key)], data.district, Object.keys(meta?.crops || {}));
    return (
      <main className="farmer-page report">
        {header}
        <section className="crop-picker">
          <h1>{t("ui.which_crop")}</h1>
          {data.crop_detection === "coming_soon" && <ComingSoon t={t} />}
          <p className="ask-why">{t("ui.ask_crop_why")}</p>
          <DistrictCrops info={data.district} t={t} />
          <div className="crop-grid">
            {keys.map((k) => (
              <button key={k} className="crop-tile" onClick={() => pickCrop(k, data.top3[0]?.key)}>
                <span aria-hidden="true">{meta.crops[k].emoji}</span>{t(`crops.${k}`)}
              </button>
            ))}
          </div>
        </section>
      </main>
    );
  }

  const crop = data.crop;
  const cropName = t(`crops.${crop.key}`);
  const tips = data.advice.filter((a) => !CARD_CODES.has(a.code));
  const stageIdx = STAGE_ORDER.indexOf(data.stage.name);
  const fromFarmer = crop.source === "farmer";
  const mismatch = data.check?.verdict === "mismatch";

  const speech = [
    `${t("ui.your_crop")}: ${cropName}.`,
    mismatch ? `${t("check.title_mismatch")}. ${data.check.reasons.map((r) => t(`check.${r.code}`, {
      crop: r.crop ? t(`crops.${r.crop}`) : "", other: r.other ? t(`crops.${r.other}`) : "" })).join(" ")}` : "",
    `${waterHeadline}.`,
    water.wait_for_rain && water.apply_cm > 0 ? `${t("water.if_no_rain")}` : "",
    water.apply_cm > 0 ? t("water.amount", { cm: water.apply_cm, litres: Math.round(water.litres_per_acre) }) + "." : "",
    water.litres_field && acres ? t("water.field_total", { acres, litres: Math.round(water.litres_field) }) + "." : "",
    data.forecast && !water.wait_for_rain && data.forecast.rain_3d >= 5
      ? `${t("ui.rain_next_days", { rain: Math.round(data.forecast.rain_3d) })}.` : "",
    `${t("ui.health")}: ${t(`stress.${data.stress.name}`)}.`,
    (crop.kind || "field") === "field" ? `${t("ui.stage")}: ${t(`stages.${data.stage.name}`)}.` : "",
    ...tips.map((a) => t(`advice.${a.code}`, a)),
    data.next_crops.length ? `${t("ui.next_crop")}: ${data.next_crops.map((c) => t(`crops.${c.crop}`)).join(", ")}.` : "",
  ].filter(Boolean).join(" ");

  const onListen = () => {
    if (speaking) { stopSpeaking(); return; }
    const hasVoice = speak(speech);
    setVoiceNote(!hasVoice);
  };

  const sendFeedback = (actual) => {
    api.feedback({ lat, lon, predicted: crop.key, actual, language: lang }).catch(() => {});
    setConfirm("done");
  };

  const turnAlertOn = async () => {
    setAlertBusy(true); setAlertMsg("");
    try {
      const sub = await getSubscription();
      const village = data.place?.village;
      await api.farmerSubscribe({
        sub: sub.toJSON(), lat, lon, outline: outlineText || null, crop: crop.key, crop_source: crop.source || "farmer",
        language: lang, name: `${crop.emoji || ""} ${t(`crops.${crop.key}`)}${village ? ` · ${village}` : ""}`.trim(),
        url: `${window.location.pathname}${window.location.search}`,
      });
      localStorage.setItem(ALERTS_KEY, JSON.stringify([{ lat, lon, endpoint: sub.endpoint },
        ...alertList().filter((a) => !(Math.abs(a.lat - lat) < 1e-5 && Math.abs(a.lon - lon) < 1e-5))]));
      setAlertOn(true);
      setAlertMsg(t("ui.alert_sent"));
    } catch (e) {
      const code = e instanceof PushError ? e.code : "other";
      setAlertMsg(t(`ui.alert_err_${code === "not_installed" ? "https" : code}`));
    }
    setAlertBusy(false);
  };
  const turnAlertOff = async () => {
    setAlertBusy(true);
    const a = alertFor(lat, lon);
    if (a) await api.farmerUnsubscribe(a.endpoint, lat, lon).catch(() => {});
    localStorage.setItem(ALERTS_KEY, JSON.stringify(alertList().filter((x) => x !== a && !(x.lat === lat && x.lon === lon))));
    setAlertOn(false); setAlertMsg(""); setAlertBusy(false);
  };

  const sendAdviceAnswer = (helpful) => {
    api.adviceFeedback({ lat, lon, crop: crop.key, stress: data.stress.name, water: water.name, helpful, language: lang })
      .catch(() => {});
    setAdviceAnswer(helpful);
  };

  const chartRows = data.series.dates.map((d, i) => ({
    date: d.slice(5), ndvi: data.series.ndvi[i], rain: data.series.rain[i], need: data.series.etc[i],
  }));

  return (
    <main className="farmer-page report">
      {header}
      <p className="report-date">{t("ui.date_label", { date: fmtDate(data.advisory_date, lang) })}</p>

      <section className="crop-hero">
        <div className="crop-emoji" aria-hidden="true">{crop.emoji}</div>
        <div>
          <small>{t("ui.your_crop")}</small>
          <h1>{cropName}</h1>
          {!crop.sure && <p className="unsure">{t("advice.crop_uncertain")}</p>}
        </div>
      </section>
      {data.crop_detection === "coming_soon" && data.check?.verdict !== "mismatch"
        ? <ComingSoon t={t} small />
        : <CheckBadge check={data.check} t={t} onChange={() => setConfirm("pick")} />}

      {!fromFarmer && confirm === "ask" && (
        <div className="confirm-row">
          <span>{t("ui.is_this_right")}</span>
          <button className="pill yes" onClick={() => sendFeedback(crop.key)}><Check size={22} /> {t("ui.yes")}</button>
          <button className="pill no" onClick={() => setConfirm("pick")}><Cross size={22} /> {t("ui.no")}</button>
        </div>
      )}
      {fromFarmer && confirm !== "pick" && !mismatch && (
        <button className="link-btn" onClick={() => setConfirm("pick")}>{t("ui.change_crop")}</button>
      )}
      {confirm === "pick" && (
        <section className="crop-picker">
          <h2>{t("ui.choose_crop")}</h2>
          <div className="crop-grid">
            {cropOrder([], data.district, Object.keys(meta?.crops || {})).map((k) => (
              <button key={k} className="crop-tile" onClick={() => (k === crop.key ? sendFeedback(k) : pickCrop(k, crop.key))}>
                <span aria-hidden="true">{meta.crops[k].emoji}</span>{t(`crops.${k}`)}
              </button>
            ))}
          </div>
        </section>
      )}
      {confirm === "done" && !fromFarmer && <p className="thanks" role="status">{t("ui.thanks")}</p>}

      <button className={`listen-btn ${speaking ? "on" : ""}`} onClick={onListen}>
        <Speaker size={34} off={speaking} /> {speaking ? t("ui.stop") : t("ui.listen")}
      </button>
      {voiceNote && <p className="voice-note">{t("ui.voice_missing")}</p>}

      <section className={`card water tone-${water.wait_for_rain ? "ok" : WATER_TONE[water.status]}`}>
        <h2 className="card-label"><Drop size={24} filled /> {t("ui.water")}</h2>
        <div className="drops" aria-hidden="true">
          {[1, 2, 3].map((k) => <Drop key={k} size={44} filled={water.status >= k} />)}
        </div>
        <p className="card-headline">{waterHeadline}</p>
        {water.wait_for_rain && water.apply_cm > 0 && <p className="card-detail">{t("water.if_no_rain")}</p>}
        {water.apply_cm > 0 && (
          <p className="card-detail">{t("water.amount", { cm: water.apply_cm, litres: Math.round(water.litres_per_acre) })}</p>
        )}
        {water.apply_cm > 0 && water.litres_field > 0 && acres && (
          <p className="card-detail strong">{t("water.field_total", { acres, litres: Math.round(water.litres_field) })}</p>
        )}
        {water.status === 0 && <p className="card-detail">{t("water.next", { days: water.days_to_next })}</p>}
      </section>

      <RainStrip fc={data.forecast} lang={lang} t={t} />

      <section className={`card health tone-${STRESS_TONE[data.stress.class]}`}>
        <h2 className="card-label"><Leaf size={24} /> {t("ui.health")}</h2>
        <div className="traffic" aria-hidden="true">
          <i className={data.stress.class === 0 ? "lit g" : ""} />
          <i className={data.stress.class === 1 || data.stress.class === 2 ? "lit y" : ""} />
          <i className={data.stress.class === 3 ? "lit r" : ""} />
        </div>
        <p className="card-headline">{t(`stress.${data.stress.name}`)}</p>
      </section>

      {water.status >= 0 && (
        adviceAnswer === null ? (
          <div className="confirm-row">
            <span>{t("ui.advice_match_q")}</span>
            <button className="pill yes" onClick={() => sendAdviceAnswer(true)}><Check size={22} /> {t("ui.yes")}</button>
            <button className="pill no" onClick={() => sendAdviceAnswer(false)}><Cross size={22} /> {t("ui.no")}</button>
          </div>
        ) : <p className="thanks" role="status">{t("ui.advice_match_thanks")}</p>
      )}

      {(crop.kind || "field") === "field" && <section className="card stage">
        <h2 className="card-label"><Leaf size={24} /> {t("ui.stage")}</h2>
        <ol className="stage-strip">
          {STAGE_ORDER.map((s, i) => (
            <li key={s} className={i === stageIdx ? "now" : i < stageIdx ? "done" : ""} aria-current={i === stageIdx ? "step" : undefined}>
              <StageIcon stage={s} size={38} />
            </li>
          ))}
        </ol>
        <p className="card-headline">{t(`stages.${data.stage.name}`)}</p>
      </section>}

      {tips.length > 0 && (
        <section className="card tips">
          <h2 className="card-label"><Star size={24} /> {t("ui.tips")}</h2>
          <ul>
            {tips.map((a) => <li key={a.code} className={`lvl-${a.level}`}>{t(`advice.${a.code}`, a)}</li>)}
          </ul>
        </section>
      )}

      <DistrictCrops info={data.district} t={t} />

      {data.next_crops.length > 0 && (
        <section className="card next">
          <h2 className="card-label"><Star size={24} /> {t("ui.next_crop")}</h2>
          <ul className="next-list">
            {data.next_crops.map((c) => (
              <li key={c.crop}>
                <span className="next-emoji" aria-hidden="true">{c.emoji}</span>
                <span className="next-text">
                  <strong>{t(`crops.${c.crop}`)}</strong>
                  <small>{t(`reasons.${c.reasons[0]}`, { district: data.district?.district || "" })}</small>
                  {c.share > 0 && data.district && (
                    <small>{t("ui.share_of_farms", { share: Math.round(c.share), district: data.district.district })}</small>
                  )}
                  <small className="need">
                    {[1, 2, 3].map((k) => <Drop key={k} size={16} filled={k <= { low: 1, medium: 2, high: 3 }[c.water]} />)}
                    {t(`need.${c.water}`)}, {t(`seasons.${c.season}`)}
                  </small>
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}

      {water.status >= 0 && (
        <section className="card alert-card">
          {alertOn ? (
            <>
              <p className="alert-on"><Bell size={26} on /> {t("ui.alert_on")}</p>
              <button className="link-btn" onClick={turnAlertOff} disabled={alertBusy}>{t("ui.alert_turn_off")}</button>
            </>
          ) : (
            <button className="big-btn secondary" onClick={turnAlertOn} disabled={alertBusy}>
              <span className="big-icon"><Bell size={32} /></span>
              <span>{t("ui.alert_turn_on")}</span>
            </button>
          )}
          <p className="card-detail">{alertMsg || t("ui.alert_note")}</p>
        </section>
      )}

      <button className="big-btn secondary save" disabled={saved}
              onClick={() => {
                myFields.add({ lat, lon, crop: crop.key, emoji: crop.emoji, chosen: fromFarmer, outline: outlineText || null });
                setSaved(true);
              }}>
        <span className="big-icon"><Star size={32} /></span>
        <span>{saved ? t("ui.saved") : t("ui.save_field")}</span>
      </button>

      <details className="more">
        <summary>{t("ui.more_details")}</summary>
        <h3>{t("ui.greenness")}</h3>
        <div className="chart">
          <ResponsiveContainer width="100%" height={180}>
            <ComposedChart data={chartRows} margin={{ top: 8, right: 8, bottom: 0, left: -18 }}>
              <CartesianGrid strokeDasharray="2 4" stroke="#d7dfd2" vertical={false} />
              <XAxis dataKey="date" tick={{ fontSize: 12 }} minTickGap={24} />
              <YAxis domain={[0, 1]} tick={{ fontSize: 12 }} />
              <Tooltip />
              <ReferenceLine x={data.advisory_date.slice(5)} stroke="#1d2b1f" strokeDasharray="3 3" />
              <Line dataKey="ndvi" name="NDVI" stroke="#2f7d32" strokeWidth={3} dot={false} isAnimationActive={false} />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
        <h3>{t("ui.water_need_vs_rain")}</h3>
        <div className="chart">
          <ResponsiveContainer width="100%" height={200}>
            <ComposedChart data={chartRows} margin={{ top: 8, right: 8, bottom: 0, left: -18 }}>
              <CartesianGrid strokeDasharray="2 4" stroke="#d7dfd2" vertical={false} />
              <XAxis dataKey="date" tick={{ fontSize: 12 }} minTickGap={24} />
              <YAxis tick={{ fontSize: 12 }} />
              <Tooltip />
              <Legend itemSorter={null} wrapperStyle={{ fontSize: 13 }} />
              <Bar dataKey="rain" name="🌧" fill="#1f6fc5" radius={[3, 3, 0, 0]} isAnimationActive={false} />
              <Line dataKey="need" name="🌱💧" stroke="#e67e22" strokeWidth={3} dot={false} isAnimationActive={false} />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      </details>
    </main>
  );
}
