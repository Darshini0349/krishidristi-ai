import { useEffect, useState } from "react";
import { CircleMarker, MapContainer, Rectangle, TileLayer } from "react-leaflet";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../lib/api.js";

const nice = (k) => String(k || "–").replace(/_/g, " ").replace(/^\w/, (c) => c.toUpperCase());
const pct = (v) => (v === null || v === undefined ? "–" : `${Math.round(v * 100)}%`);
const FEW = 30;   // fewer answers than this: too few to judge
const KARNATAKA = [[12.3, 76.6], [12.97, 77.6], [15.85, 74.5], [17.3, 76.8], [14.2, 75.9]];   // Mysuru, Bengaluru, Belagavi, Kalaburagi, Davangere

function km([a, b], [c, d]) {
  const r = Math.PI / 180;
  const x = Math.sin(((c - a) * r) / 2) ** 2 + Math.cos(a * r) * Math.cos(c * r) * Math.sin(((d - b) * r) / 2) ** 2;
  return 12742 * Math.asin(Math.sqrt(x));
}

// What each part of the app does and how far it has been checked. Kept honest on purpose.
const PARTS = [
  { part: "Crop type", how: "Machine-learning model on 6 months of Sentinel-2 photos and Sentinel-1 radar", status: "tested",
    note: "Tested on fields kept apart from training (see below). Used only near the training fields; everywhere else the farmer picks the crop." },
  { part: "Is it farmland?", how: "Google Dynamic World land cover + greenness check", status: "outside",
    note: "Dynamic World is a published, tested product. Not tested again by us." },
  { part: "Growth stage", how: "Shape of the field's greenness curve (sowing, peak, harvest)", status: "not_yet",
    note: "Not yet compared with field visits." },
  { part: "Crop health (moisture stress)", how: "Greenness and leaf water compared with normal for the crop and stage, plus soil water balance", status: "farmers",
    note: "Not yet compared with soil-moisture measurements. Farmers' answers below are the first check." },
  { part: "Water advice", how: "FAO-56 crop water method (crop need minus useful rain), Open-Meteo weather", status: "farmers",
    note: "Standard method used by irrigation departments. Farmers' answers below show if it fits real fields." },
  { part: "Rain forecast", how: "Open-Meteo 7-day forecast", status: "outside",
    note: "Taken from the weather service as it is." },
];
const STATUS = {
  tested: ["Tested", "ok"], outside: ["From a tested source", "info"], farmers: ["Being checked by farmers", "warn"],
  not_yet: ["Not tested yet", "bad"],
};

function Bigs({ items }) {
  return (
    <div className="o-stats inline">
      {items.map(([label, value, sub]) => (
        <div className="o-card" key={label}><small>{label}</small><strong>{value}</strong>{sub && <span>{sub}</span>}</div>
      ))}
    </div>
  );
}

export default function Accuracy() {
  const [a, setA] = useState(null);
  const [error, setError] = useState(null);
  useEffect(() => { api.accuracy().then(setA).catch((e) => setError(e.message)); }, []);

  if (error) return <p className="o-error">{error}</p>;
  if (!a) return <p className="muted">Loading…</p>;
  const m = a.model;
  const cf = a.crop_feedback;
  const af = a.advice_feedback;

  return (
    <>
      <section className="o-card">
        <h2>How accurate is KrishiDrishti?</h2>
        <p>
          Every part of the app is listed here with how far it has been checked. Numbers come from real tests and
          real farmer answers, never from guesses. Where something has not been tested yet, it says so.
        </p>
        <table className="o-table parts">
          <thead><tr><th>Part</th><th>How it works</th><th>Checked?</th><th>Notes</th></tr></thead>
          <tbody>
            {PARTS.map((p) => (
              <tr key={p.part}>
                <th>{p.part}</th><td>{p.how}</td>
                <td><span className={`tag ${STATUS[p.status][1]}`}>{STATUS[p.status][0]}</span></td>
                <td>{p.note}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="o-grid two">
        <div className="o-card">
          <h2>Crop type model: test result</h2>
          {!m ? <p className="muted">No trained model found on this computer (outputs/metrics.json).</p> : (
            <>
              <p className="muted">
                {m.n_test} test fields from season {m.season}. Test fields come from different ~5 km blocks than the
                training fields, so the model never saw their area.
              </p>
              <Bigs items={[
                ["Right crop", pct(m.overall_accuracy), "of test fields"],
                ["Kappa", m.kappa.toFixed(2), "1 = perfect, 0 = chance"],
                ["Average F1", m.macro_f1.toFixed(2), "all crops weighted the same"],
              ]} />
              <h3>Per crop (F1: 1 = always right)</h3>
              <div className="chart">
                <ResponsiveContainer width="100%" height={Math.max(160, m.per_crop.length * 26)}>
                  <BarChart data={m.per_crop.map((c) => ({ ...c, name: nice(c.crop) }))} layout="vertical" margin={{ left: 10, right: 16 }}>
                    <CartesianGrid strokeDasharray="2 4" stroke="#dfe4dc" horizontal={false} />
                    <XAxis type="number" domain={[0, 1]} tick={{ fontSize: 11 }} />
                    <YAxis type="category" dataKey="name" tick={{ fontSize: 11 }} width={110} />
                    <Tooltip formatter={(v, k, item) => [`${v.toFixed(2)} (${item.payload.fields} test fields)`, "F1"]} />
                    <Bar dataKey="f1" fill="#2a78d6" isAnimationActive={false} radius={[0, 3, 3, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <p className="muted">
                Models compared: {Object.entries(m.all_models).map(([k, v]) => `${nice(k)} ${pct(v)}`).join(", ")}.
                The app uses {nice(m.name)}.
              </p>
            </>
          )}
        </div>

        <div className="o-card">
          <h2>Where the crop model was trained</h2>
          {!a.training_area ? <p className="muted">Training field list not found (datasets/processed/labels_clean.csv).</p> : (
            <>
              <p className="muted">
                {a.training_area.fields.toLocaleString("en-IN")} labelled fields
                {a.training_area.sources.length > 0 && ` (${a.training_area.sources.join(", ")})`}. The app only lets the
                model name the crop within {a.near_km} km of these fields. Everywhere else the farmer picks the crop and
                the app cross-checks it.
              </p>
              {(() => {
                const covered = KARNATAKA.filter((town) => a.training_area.points.some((p) => km(p, town) <= a.near_km)).length;
                return (
                  <p className={covered ? "" : "o-note"}>
                    Karnataka: {a.karnataka ? "covered by its own Karnataka model (see below)." : covered === 0 ? "not covered yet. Crop type comes from the farmer here." : covered === KARNATAKA.length ? "covered." : "partly covered."}
                  </p>
                );
              })()}
              <div className="area-map acc-map">
                <MapContainer bounds={a.training_area.bounds} boundsOptions={{ padding: [30, 30] }} preferCanvas className="leaflet-host">
                  <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" attribution="© OpenStreetMap contributors" />
                  <Rectangle bounds={a.training_area.bounds} pathOptions={{ color: "#1d2b1f", weight: 1, dashArray: "4 4", fill: false }} />
                  {a.training_area.points.map((p, i) => (
                    <CircleMarker key={i} center={p} radius={2} pathOptions={{ color: "#2e7d32", weight: 0, fillOpacity: 0.7 }} />
                  ))}
                </MapContainer>
              </div>
            </>
          )}
        </div>
      </section>

      {a.karnataka && (
        <section className="o-card">
          <h2>Karnataka crop model: test result</h2>
          <p className="muted">
            A separate model trained on the Karnataka Crop Survey (karnataka.data.gov.in), one per season. Test plots
            come from different ~5 km blocks than training plots. Mandya and Mysuru plots count double in training and
            are also tested on their own.
          </p>
          <div className="o-grid two">
            {Object.entries(a.karnataka).map(([season, k]) => (
              <div key={season}>
                <h3>{nice(season)} season <small className="muted">({k.years.join(", ")}, {k.plots.toLocaleString("en-IN")} plots, {nice(k.model)})</small></h3>
                <Bigs items={[
                  ["Whole state", pct(k.overall_accuracy), `${k.n_test} test plots, kappa ${k.kappa.toFixed(2)}`],
                  ["Mandya + Mysuru", k.focus ? pct(k.focus.overall_accuracy) : "–", k.focus ? `${k.focus.n_test} test plots, kappa ${k.focus.kappa.toFixed(2)}` : "too few test plots yet"],
                ]} />
                <table className="o-table">
                  <thead><tr><th>Crop</th><th>F1</th><th>Test plots</th></tr></thead>
                  <tbody>{k.per_crop.map((c) => <tr key={c.crop}><th>{nice(c.crop)}</th><td>{c.f1.toFixed(2)}</td><td>{c.fields}</td></tr>)}</tbody>
                </table>
              </div>
            ))}
          </div>
        </section>
      )}

      <section className="o-grid two">
        <div className="o-card">
          <h2>Farmers: "Is this your crop?"</h2>
          {!cf ? <p className="muted">No answers yet. Farmers answer this in the report when the app names their crop.</p> : (
            <>
              <Bigs items={[["Right crop", pct(cf.right / cf.answers), `${cf.right} of ${cf.answers} answers`]]} />
              {cf.answers < FEW && <p className="o-note">Only {cf.answers} answers so far. Wait for at least {FEW} before trusting this number.</p>}
              <table className="o-table">
                <thead><tr><th>App said</th><th>Answers</th><th>Right</th></tr></thead>
                <tbody>{cf.per_crop.map((r) => <tr key={r.crop}><th>{nice(r.crop)}</th><td>{r.answers}</td><td>{pct(r.right / r.answers)}</td></tr>)}</tbody>
              </table>
            </>
          )}
        </div>
        <div className="o-card">
          <h2>Farmers: "Does the advice match your field?"</h2>
          {!af ? <p className="muted">No answers yet. Farmers answer this under the water and health cards.</p> : (
            <>
              <Bigs items={[["Advice matched", pct(af.helpful / af.answers), `${af.helpful} of ${af.answers} answers`]]} />
              {af.answers < FEW && <p className="o-note">Only {af.answers} answers so far. Wait for at least {FEW} before trusting this number.</p>}
              <table className="o-table">
                <thead><tr><th>Water advice given</th><th>Answers</th><th>Matched</th></tr></thead>
                <tbody>{af.per_water.map((r) => <tr key={r.water}><th>{nice(r.water)}</th><td>{r.answers}</td><td>{pct(r.helpful / r.answers)}</td></tr>)}</tbody>
              </table>
            </>
          )}
        </div>
      </section>

      <section className="o-card">
        <h2>Use so far</h2>
        <p>
          {a.checks.fields.toLocaleString("en-IN")} fields checked in {a.checks.districts} district{a.checks.districts === 1 ? "" : "s"}.
        </p>
      </section>
    </>
  );
}
