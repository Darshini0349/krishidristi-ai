import { useEffect, useMemo, useState } from "react";
import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../lib/api.js";
import DistrictMap from "../components/DistrictMap.jsx";
import AlertsCard from "../components/AlertsCard.jsx";

const KEY = "kd_officer_district";
const nice = (k) => String(k || "–").replace(/_/g, " ").replace(/^\w/, (c) => c.toUpperCase());
const fmt = (v, d = 0) => (v === null || v === undefined ? "–" : Number(v).toLocaleString("en-IN", { maximumFractionDigits: d }));

const STRESS = [
  ["none", "Healthy", "#2e9e44"], ["mild", "Mild stress", "#f2c12e"], ["moderate", "Moderate stress", "#ec7a24"],
  ["severe", "Severe stress", "#c6282b"], ["other", "Not checked (trees, ponds)", "#8a8f87"],
];
const WATER = [
  ["none", "No water needed", "#2e9e44"], ["soon", "Water in a few days", "#f2c12e"], ["now", "Water now", "#ec7a24"],
  ["urgent", "Water urgently", "#c6282b"], ["rain", "Rain coming, wait", "#2f7fd1"], ["other", "Not checked", "#8a8f87"],
];
const CONDITION_NAMES = { much_worse: "Much less green than usual", worse: "Less green than usual", normal: "About usual", better: "Greener than usual" };

const colorMap = (rows) => Object.fromEntries(rows.map(([k, , c]) => [k, c]));
const STRESS_COLOR = colorMap(STRESS);
const WATER_COLOR = colorMap(WATER);
const waterKey = (f) => (f.wait_rain ? "rain" : WATER_COLOR[f.water] ? f.water : "other");
const stressKey = (f) => (STRESS_COLOR[f.stress] ? f.stress : "other");

function litres(v) {
  if (!v) return "–";
  if (v >= 1e7) return `${fmt(v / 1e7, 1)} crore litres`;
  if (v >= 1e5) return `${fmt(v / 1e5, 1)} lakh litres`;
  return `${fmt(v)} litres`;
}

function downloadCsv(report) {
  const cols = ["day", "village", "lat", "lon", "crop", "crop_source", "stage", "stress", "water", "wait_rain", "apply_mm", "deficit_mm", "area_acres"];
  const esc = (v) => (v === null || v === undefined ? "" : /[",\n]/.test(String(v)) ? `"${String(v).replace(/"/g, '""')}"` : v);
  const text = [cols.join(","), ...report.fields.map((f) => cols.map((c) => esc(f[c])).join(","))].join("\n");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text], { type: "text/csv" }));
  a.download = `krishidrishti_${report.district}_${report.since}.csv`.replace(/\s+/g, "_");
  a.click();
  URL.revokeObjectURL(a.href);
}

export default function OfficerDistrict() {
  const [choices, setChoices] = useState(null);
  const [pick, setPick] = useState(() => {
    try { return JSON.parse(localStorage.getItem(KEY)) || null; } catch { return null; }
  });
  const [days, setDays] = useState(30);
  const [report, setReport] = useState(null);
  const [error, setError] = useState(null);
  const [colorBy, setColorBy] = useState("water");
  const [satellite, setSatellite] = useState(true);
  const [layer, setLayer] = useState(null);
  const [layerState, setLayerState] = useState("off");    // off | loading | on | error
  const [layerMsg, setLayerMsg] = useState("");
  const [opacity, setOpacity] = useState(0.75);
  const [stats, setStats] = useState(null);
  const [statsState, setStatsState] = useState("off");
  const [statsMsg, setStatsMsg] = useState("");

  useEffect(() => {
    api.officerDistricts().then((c) => {
      setChoices(c);
      setPick((p) => {
        if (p && c.states[p.state]?.includes(p.district)) return p;
        if (c.checked.length) return { state: c.checked[0].state, district: c.checked[0].district };
        const st = c.states.Karnataka ? "Karnataka" : Object.keys(c.states)[0];
        return st ? { state: st, district: c.states[st][0] } : null;
      });
    }).catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    if (!pick) return;
    try { localStorage.setItem(KEY, JSON.stringify(pick)); } catch { /* ignore */ }
    setReport(null);
    setLayer(null); setLayerState("off"); setLayerMsg("");
    setStats(null); setStatsState("off"); setStatsMsg("");
    api.officerDistrict(pick.state, pick.district, days).then(setReport).catch((e) => setError(e.message));
  }, [pick, days]);

  const showLayer = () => {
    setLayerState("loading");
    setLayerMsg("");
    api.officerLayer(pick.state, pick.district)
      .then((l) => { setLayer(l); setLayerState("on"); })
      .catch((e) => { setLayerState("error"); setLayerMsg(e.message); });
  };
  const countStats = () => {
    setStatsState("loading");
    setStatsMsg("");
    api.officerLayerStats(pick.state, pick.district)
      .then((s) => { setStats(s); setStatsState("on"); })
      .catch((e) => { setStatsState("error"); setStatsMsg(e.message); });
  };

  const bounds = report?.location?.bounds || null;
  const center = useMemo(() => (report?.location ? [report.location.lat, report.location.lon] : null), [report]);
  const fields = report?.fields || [];
  const needWater = fields.filter((f) => (f.water === "now" || f.water === "urgent") && !f.wait_rain).length;
  const stressed = fields.filter((f) => f.stress === "moderate" || f.stress === "severe").length;
  const legend = colorBy === "water" ? WATER : STRESS;
  const colorOf = (f) => (colorBy === "water" ? WATER_COLOR[waterKey(f)] : STRESS_COLOR[stressKey(f)]);
  const COND_COLORS = ["#c6282b", "#ec7a24", "#f1e7b6", "#2e9e44"];
  const statRows = stats ? Object.entries(stats.hectares).map(([k, v], i) => ({ key: k, name: CONDITION_NAMES[k], ha: v, color: COND_COLORS[i] })) : [];
  const states = choices ? Object.keys(choices.states).sort() : [];

  return (
    <>
      <section className="o-card o-pick">
        <label>State
          <select value={pick?.state || ""} onChange={(e) => setPick({ state: e.target.value, district: choices.states[e.target.value][0] })}>
            {states.map((s) => <option key={s}>{s}</option>)}
          </select>
        </label>
        <label>District
          <select value={pick?.district || ""} onChange={(e) => setPick({ ...pick, district: e.target.value })}>
            {(choices?.states[pick?.state] || []).map((d) => <option key={d}>{d}</option>)}
          </select>
        </label>
        <label>Checks from the last
          <select value={days} onChange={(e) => setDays(Number(e.target.value))}>
            {[7, 30, 90, 365].map((d) => <option key={d} value={d}>{d} days</option>)}
          </select>
        </label>
        {pick && (
          <a className="o-btn" href={api.reportUrl(pick.state, pick.district, days)} download>Download PDF report</a>
        )}
        {choices?.checked?.length > 0 && (
          <p className="muted">Districts with checked fields: {choices.checked.slice(0, 6).map((c) => `${c.district} (${c.fields})`).join(", ")}</p>
        )}
      </section>

      {error && <p className="o-error">{error}</p>}

      {report && (
        <section className="o-stats">
          <div className="o-card"><small>Fields checked by farmers</small><strong>{fields.length}</strong><span>last {days} days</span></div>
          <div className="o-card tone-warn"><small>Need water now</small><strong>{needWater}</strong><span>no rain coming</span></div>
          <div className="o-card tone-bad"><small>Crop under stress</small><strong>{stressed}</strong><span>moderate or severe</span></div>
          <div className="o-card"><small>Water these fields need</small><strong className="mid">{litres(report.litres_needed)}</strong><span>fields with a marked outline</span></div>
        </section>
      )}

      {pick && <AlertsCard state={pick.state} district={pick.district} />}

      {pick && (
        <section className="o-grid">
          <div className="o-card map-card">
            <div className="o-tabs" role="tablist" aria-label="Colour the fields by">
              <button role="tab" aria-selected={colorBy === "water"} className={colorBy === "water" ? "on" : ""} onClick={() => setColorBy("water")}>Water need</button>
              <button role="tab" aria-selected={colorBy === "stress"} className={colorBy === "stress" ? "on" : ""} onClick={() => setColorBy("stress")}>Crop health</button>
              <button className={satellite ? "" : "on"} onClick={() => setSatellite((s) => !s)}>{satellite ? "Street map" : "Satellite photo"}</button>
              {layerState === "on" && (
                <label className="o-opacity">Layer
                  <input type="range" min={0.2} max={1} step={0.05} value={opacity} onChange={(e) => setOpacity(Number(e.target.value))} />
                </label>
              )}
            </div>
            <DistrictMap bounds={bounds} center={center} layer={layerState === "on" ? layer : null} layerOpacity={opacity}
                         fields={fields} colorOf={colorOf} satellite={satellite}
                         popup={(f) => (
                           <div className="o-pop">
                             <strong>{f.village || "Field"}</strong> · {f.day}<br />
                             {nice(f.crop)}{f.crop_source === "farmer" ? " (farmer said)" : " (satellite guess)"}<br />
                             Health: {nice(f.stress)} · Stage: {nice(f.stage)}<br />
                             Water: {f.wait_rain ? "rain coming" : nice(f.water)}{f.apply_mm > 0 && !f.wait_rain ? `, ${fmt(f.apply_mm)} mm` : ""}
                           </div>
                         )} />
            <ul className="o-legend">
              {legend.map(([k, name, col]) => <li key={k}><i style={{ background: col, borderRadius: "50%" }} />{name}</li>)}
            </ul>
            {layerState === "on" && (
              <ul className="o-legend">
                {layer.classes.map((k, i) => <li key={k}><i style={{ background: layer.colors[i] }} />{CONDITION_NAMES[k]}</li>)}
              </ul>
            )}
          </div>

          <aside className="o-card side">
            <h2>Crop condition of all farmland</h2>
            <p className="muted">
              The dots are only fields that farmers checked. This satellite layer covers every farm in the district:
              greenness of the last 20 days (Sentinel-2) compared with the same 20 days in earlier years, on land that
              Dynamic World marks as crops.
            </p>
            {layerState !== "on" && (
              <button className="o-btn" onClick={showLayer} disabled={layerState === "loading"}>
                {layerState === "loading" ? "Making the layer… (up to a minute)" : "Show crop condition"}
              </button>
            )}
            {layerState === "on" && <p className="muted">Photos from {layer.start} to {layer.end}{layer.region === "box" ? " (district boundary not found, showing a box around it)" : ""}.</p>}
            {layerState === "error" && <p className="o-error">{layerMsg}</p>}

            <h3>How much farmland is in each condition</h3>
            {statsState !== "on" && (
              <button className="o-btn ghost" onClick={countStats} disabled={statsState === "loading"}>
                {statsState === "loading" ? "Counting… (can take 1–2 minutes)" : "Count hectares"}
              </button>
            )}
            {statsState === "error" && <p className="o-error">{statsMsg}</p>}
            {statsState === "on" && (
              <>
                <div className="chart">
                  <ResponsiveContainer width="100%" height={170}>
                    <BarChart data={statRows} layout="vertical" margin={{ left: 10, right: 16 }}>
                      <XAxis type="number" tick={{ fontSize: 11 }} />
                      <YAxis type="category" dataKey="name" tick={{ fontSize: 11 }} width={150} />
                      <Tooltip formatter={(v) => [`${fmt(v)} ha`, "Farmland"]} />
                      <Bar dataKey="ha" isAnimationActive={false} radius={[0, 3, 3, 0]}>
                        {statRows.map((r) => <Cell key={r.key} fill={r.color} stroke="#c9cfc4" />)}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
                <p className="muted">
                  {fmt(stats.seen_ha)} of {fmt(stats.farm_ha)} ha of farmland had a clear photo
                  {stats.seen_share !== null && ` (${Math.round(stats.seen_share * 100)}%)`}. Clouds hide the rest.
                </p>
              </>
            )}
            <p className="o-note">
              Read it with care: a field sown later than in earlier years also looks "less green than usual".
              Use it to decide where to visit first, not as a final verdict.
            </p>
          </aside>
        </section>
      )}

      {report && fields.length === 0 && (
        <section className="o-card">
          <h2>No checked fields yet</h2>
          <p className="muted">
            No farmer in {report.district} checked a field in the last {days} days. Fields show up here as soon as
            farmers use the app. The satellite layer above still works for the whole district.
          </p>
        </section>
      )}

      {report && fields.length > 0 && (
        <section className="o-grid three">
          <div className="o-card">
            <h2>Villages to visit first</h2>
            <table className="o-table">
              <thead><tr><th>Village</th><th>Fields</th><th>Need water</th><th>Stressed</th></tr></thead>
              <tbody>
                {report.villages.slice(0, 15).map((v) => (
                  <tr key={v.village}><th>{v.village}</th><td>{v.fields}</td><td>{v.need_water}</td><td>{v.stressed}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="o-card">
            <h2>Water advice given</h2>
            <table className="o-table">
              <tbody>
                {WATER.filter(([k]) => k !== "rain").map(([k, name, col]) => (
                  <tr key={k}><th><i className="sw" style={{ background: col }} />{name}</th><td>{report.water[k] || 0}</td></tr>
                ))}
              </tbody>
            </table>
            <h3>Crop health</h3>
            <table className="o-table">
              <tbody>
                {STRESS.map(([k, name, col]) => (
                  <tr key={k}><th><i className="sw" style={{ background: col }} />{name}</th><td>{report.stress[k] || 0}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="o-card">
            <h2>Crops in checked fields</h2>
            <table className="o-table">
              <thead><tr><th>Crop</th><th>Fields</th></tr></thead>
              <tbody>
                {report.crops.map((c) => <tr key={c.crop}><th>{nice(c.crop)}</th><td>{c.fields}</td></tr>)}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {report && fields.length > 0 && (
        <section className="o-card">
          <div className="o-head">
            <h2>All checked fields <small>latest check of each field</small></h2>
            <button className="o-btn ghost" onClick={() => downloadCsv(report)}>Download CSV</button>
          </div>
          <div className="cm-wrap">
            <table className="o-table left">
              <thead><tr><th>Date</th><th>Village</th><th>Crop</th><th>Stage</th><th>Health</th><th>Water</th><th>Apply (mm)</th><th>Acres</th></tr></thead>
              <tbody>
                {fields.slice(0, 200).map((f) => (
                  <tr key={`${f.lat},${f.lon}`}>
                    <td>{f.day}</td><td>{f.village || "–"}</td><td>{nice(f.crop)}</td><td>{nice(f.stage)}</td>
                    <td><i className="sw" style={{ background: STRESS_COLOR[stressKey(f)] }} />{nice(f.stress)}</td>
                    <td><i className="sw" style={{ background: WATER_COLOR[waterKey(f)] }} />{f.wait_rain ? "Rain coming" : nice(f.water)}</td>
                    <td>{f.wait_rain ? "–" : fmt(f.apply_mm)}</td><td>{fmt(f.area_acres, 2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="muted">Only the field spot is stored, no farmer names or phone numbers.</p>
        </section>
      )}
    </>
  );
}
