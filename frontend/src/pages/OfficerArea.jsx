import { useEffect, useMemo, useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useMeta } from "../App.jsx";
import { api } from "../lib/api.js";
import AreaMap from "../components/AreaMap.jsx";

const LAYERS = [
  { key: "crop", label: "Crop type" },
  { key: "stage", label: "Growth stage" },
  { key: "stress", label: "Moisture stress" },
  { key: "irrigation", label: "Irrigation advisory" },
];
const LEGENDS = {
  stage: [["Before sowing", "#d9c8a9"], ["Initial", "#c7e59b"], ["Development", "#7cc16b"], ["Mid-season", "#2e8b3d"], ["Late", "#d9a33b"], ["Harvested", "#9c7a54"]],
  stress: [["No stress", "#2e9e44"], ["Mild", "#f2c12e"], ["Moderate", "#ec7a24"], ["Severe", "#c6282b"]],
  irrigation: [["Not needed", "#cfe8c9"], ["Within 3 days", "#8ec5f2"], ["Now", "#2f7fd1"], ["Urgent", "#0b2f75"]],
};
const STATUS_NAMES = ["Not needed", "Within 3 days", "Now", "Urgent"];
const STRESS_NAMES = ["None", "Mild", "Moderate", "Severe"];
const SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"];
const nice = (k) => k.replace(/_/g, " ").replace(/^\w/, (c) => c.toUpperCase());
const fmt = (v, d = 1) => (v === null || v === undefined ? "–" : Number(v).toLocaleString("en-IN", { maximumFractionDigits: d }));

function Setup() {
  return (
    <section className="o-card">
      <h2>Finish the setup to see maps</h2>
      <ol className="setup">
        <li>Put crop labels in <code>datasets/labels/</code> and run <code>python run_pipeline.py labels</code>.</li>
        <li>Upload <code>datasets/processed/labels_for_gee.csv</code> to Earth Engine and run <code>gee/krishidrishti_export.js</code>.</li>
        <li>Put the exported files in <code>datasets/gee/</code> and set the season names in <code>backend/config.py</code>.</li>
        <li>Run <code>python run_pipeline.py all</code>, then press Reload here.</li>
      </ol>
    </section>
  );
}

// The pilot-area maps made by the training pipeline (python run_pipeline.py all)
export default function OfficerArea() {
  const { meta, refresh } = useMeta();
  const [layer, setLayer] = useState("crop");
  const [opacity, setOpacity] = useState(0.75);
  const [summary, setSummary] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [picked, setPicked] = useState(null);
  const [field, setField] = useState(null);
  const [fieldErr, setFieldErr] = useState(null);
  const [feedback, setFeedback] = useState([]);
  const [exportMsg, setExportMsg] = useState("");
  const [stamp, setStamp] = useState(Date.now());

  const load = () => {
    api.summary().then(setSummary).catch(() => setSummary(null));
    api.metrics().then(setMetrics).catch(() => setMetrics(null));
    api.feedbackList().then(setFeedback).catch(() => {});
  };
  useEffect(load, []);

  const pick = (p) => {
    setPicked(p);
    setField(null);
    setFieldErr(null);
    api.field(p.lat, p.lon).then(setField).catch((e) => setFieldErr(e.status === 404 ? "Outside the mapped area" : e.message));
  };

  const reload = async () => {
    await api.reload();
    await refresh();
    setStamp(Date.now());
    load();
  };

  const classes = meta?.classes || [];
  const colors = meta?.crop_colors || {};
  const legend = layer === "crop" ? classes.map((c) => [nice(c), colors[c]]) : LEGENDS[layer];
  const adv = meta?.periods?.[meta?.advisory_period];
  const best = metrics ? metrics.models[metrics.best_model] : null;

  const timeline = useMemo(() => {
    if (!summary || !meta?.periods) return [];
    return meta.periods.map((p, t) => {
      const row = { date: p.start.slice(5) };
      ["none", "mild", "moderate", "severe"].forEach((k) => {
        row[k] = Math.round((summary.stress_timeline[k][t] * summary.pixel_area_m2) / 1e4);
      });
      classes.forEach((c) => { row[c] = summary.ndvi_by_crop[c]?.[t]; });
      return row;
    });
  }, [summary, meta, classes]);

  const fieldRows = field ? field.series.dates.map((d, i) => ({
    date: d.slice(5), ndvi: field.series.ndvi[i], stress: field.series.stress[i], deficit: field.series.deficit[i], rain: field.series.rain[i],
  })) : [];

  return (
    <>
      <section className="o-sub">
        <p>
          {meta?.season ? `Season ${meta.season}` : "No season mapped yet"}
          {adv && `, advisory for 8 days from ${adv.start}`}
          {meta?.best_model && `, model ${nice(meta.best_model.name)}: accuracy ${(meta.best_model.overall_accuracy * 100).toFixed(1)}%, kappa ${meta.best_model.kappa.toFixed(2)}`}
        </p>
        <button className="o-btn" onClick={reload}>Reload results</button>
      </section>

      {!meta?.ready?.maps && <Setup />}

      {meta?.ready?.maps && (
        <section className="o-grid">
          <div className="o-card map-card">
            <div className="o-tabs" role="tablist">
              {LAYERS.map((l) => (
                <button key={l.key} role="tab" aria-selected={layer === l.key} className={layer === l.key ? "on" : ""} onClick={() => setLayer(l.key)}>
                  {l.label}
                </button>
              ))}
              <label className="o-opacity">Opacity
                <input type="range" min={0.2} max={1} step={0.05} value={opacity} onChange={(e) => setOpacity(Number(e.target.value))} />
              </label>
            </div>
            <AreaMap bounds={meta.bounds} layerUrl={`${api.layerUrl(layer)}&s=${stamp}`} opacity={opacity} picked={picked} onPick={pick} className="officer-map" />
            <ul className="o-legend">
              {legend.map(([name, col]) => <li key={name}><i style={{ background: col }} />{name}</li>)}
            </ul>
          </div>

          <aside className="o-card side">
            {!picked && <p className="muted">Click a field on the map to see its full analysis.</p>}
            {fieldErr && <p className="o-error">{fieldErr}</p>}
            {field && (
              <>
                <h2>{field.crop.emoji} {nice(field.crop.key)} <small>{Math.round(field.crop.confidence * 100)}% sure</small></h2>
                <dl className="o-facts">
                  <div><dt>Other candidates</dt><dd>{field.crop.top3.slice(1).map((c) => `${nice(c.key)} ${c.p}%`).join(", ")}</dd></div>
                  <div><dt>Growth stage</dt><dd>{nice(field.stage.name)} (sown ~{field.stage.sos || "–"}, peak ~{field.stage.peak || "–"})</dd></div>
                  <div><dt>Moisture stress</dt><dd>{nice(field.stress.name)} (score {fmt(field.stress.score, 2)}; VCI {field.stress.vci}, WCI {field.stress.wci}, SMI {field.stress.smi})</dd></div>
                  <div><dt>8-day crop need (ETc)</dt><dd>{fmt(field.water.crop_need_mm)} mm, rain {fmt(field.water.rain_mm)} mm</dd></div>
                  <div><dt>Water deficit</dt><dd>{fmt(field.water.deficit_mm)} mm</dd></div>
                  <div><dt>Irrigation</dt><dd>{nice(field.water.name)}{field.water.apply_mm > 0 && `: apply ${fmt(field.water.apply_mm)} mm (${fmt(field.water.litres_per_acre, 0)} L/acre)`}</dd></div>
                  <div><dt>Next crop</dt><dd>{field.next_crops.map((c) => nice(c.crop)).join(", ")}</dd></div>
                </dl>
                <div className="chart">
                  <ResponsiveContainer width="100%" height={190}>
                    <LineChart data={fieldRows} margin={{ top: 6, right: 6, bottom: 0, left: -18 }}>
                      <CartesianGrid strokeDasharray="2 4" stroke="#dfe4dc" vertical={false} />
                      <XAxis dataKey="date" tick={{ fontSize: 11 }} minTickGap={24} />
                      <YAxis domain={[0, 1]} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Legend itemSorter={null} wrapperStyle={{ fontSize: 12 }} />
                      <Line dataKey="ndvi" name="NDVI" stroke={SERIES[0]} strokeWidth={2} dot={false} isAnimationActive={false} />
                      <Line dataKey="stress" name="Stress score" stroke={SERIES[1]} strokeWidth={2} dot={false} isAnimationActive={false} connectNulls />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
                <div className="chart">
                  <ResponsiveContainer width="100%" height={170}>
                    <BarChart data={fieldRows} margin={{ top: 6, right: 6, bottom: 0, left: -18 }}>
                      <CartesianGrid strokeDasharray="2 4" stroke="#dfe4dc" vertical={false} />
                      <XAxis dataKey="date" tick={{ fontSize: 11 }} minTickGap={24} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Legend itemSorter={null} wrapperStyle={{ fontSize: 12 }} />
                      <Bar dataKey="rain" name="Rain (mm)" fill={SERIES[0]} isAnimationActive={false} />
                      <Bar dataKey="deficit" name="Deficit (mm)" fill={SERIES[1]} isAnimationActive={false} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </>
            )}
          </aside>
        </section>
      )}

      {summary && (
        <section className="o-grid three">
          <div className="o-card">
            <h2>Crop area</h2>
            <table className="o-table">
              <thead><tr><th>Crop</th><th>Hectares</th><th>Severe + moderate stress (ha)</th></tr></thead>
              <tbody>
                {classes.map((c) => (
                  <tr key={c}>
                    <th><i className="sw" style={{ background: colors[c] }} />{nice(c)}</th>
                    <td>{fmt(summary.crop_area_ha[c])}</td>
                    <td>{fmt((summary.stress_area_ha[c]?.["2"] || 0) + (summary.stress_area_ha[c]?.["3"] || 0))}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="o-card">
            <h2>Irrigation planning, next 8 days</h2>
            <p className="big-number">{fmt(summary.water_needed_m3 / 1000, 1)} <small>thousand m³ of water needed</small></p>
            <p className="muted">Average crop water deficit {fmt(summary.mean_deficit_mm)} mm. Application efficiency is set in config.py.</p>
            <table className="o-table">
              <thead><tr><th>Status</th><th>Hectares</th></tr></thead>
              <tbody>
                {STATUS_NAMES.map((n, k) => (
                  <tr key={n}><th><i className="sw" style={{ background: LEGENDS.irrigation[k][1] }} />{n}</th>
                    <td>{fmt(classes.reduce((s, c) => s + (summary.irrigation_area_ha[c]?.[String(k)] || 0), 0))}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="o-card">
            <h2>Moisture stress over the season (ha)</h2>
            <div className="chart">
              <ResponsiveContainer width="100%" height={230}>
                <LineChart data={timeline} margin={{ top: 6, right: 6, bottom: 0, left: 0 }}>
                  <CartesianGrid strokeDasharray="2 4" stroke="#dfe4dc" vertical={false} />
                  <XAxis dataKey="date" tick={{ fontSize: 11 }} minTickGap={24} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend itemSorter={null} wrapperStyle={{ fontSize: 12 }} />
                  {["none", "mild", "moderate", "severe"].map((k, i) => (
                    <Line key={k} dataKey={k} name={STRESS_NAMES[i]} stroke={LEGENDS.stress[i][1]} strokeWidth={2} dot={false} isAnimationActive={false} />
                  ))}
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </section>
      )}

      {summary && (
        <section className="o-card">
          <h2>Average NDVI by crop</h2>
          <div className="chart">
            <ResponsiveContainer width="100%" height={250}>
              <LineChart data={timeline} margin={{ top: 6, right: 6, bottom: 0, left: -10 }}>
                <CartesianGrid strokeDasharray="2 4" stroke="#dfe4dc" vertical={false} />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} minTickGap={24} />
                <YAxis domain={[0, 1]} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend itemSorter={null} wrapperStyle={{ fontSize: 12 }} />
                {classes.map((c) => <Line key={c} dataKey={c} name={nice(c)} stroke={colors[c]} strokeWidth={2} dot={false} isAnimationActive={false} />)}
              </LineChart>
            </ResponsiveContainer>
          </div>
        </section>
      )}

      {metrics && best?.confusion_matrix && metrics.classes && (
        <section className="o-grid two">
          <div className="o-card">
            <h2>Crop classification accuracy</h2>
            <p className="muted">Spatially separated test fields from season {metrics.train_season} ({best?.n_test} fields). Target: overall accuracy above 85%.</p>
            <table className="o-table">
              <thead><tr><th>Model</th><th>Overall accuracy</th><th>Kappa</th><th>Macro F1</th><th>Train time</th></tr></thead>
              <tbody>
                {Object.entries(metrics.models).map(([k, m]) => (
                  <tr key={k} className={k === metrics.best_model ? "best" : ""}>
                    <th>{nice(k)}{k === metrics.best_model && " (used)"}</th>
                    <td>{(m.overall_accuracy * 100).toFixed(1)}%</td><td>{m.kappa.toFixed(3)}</td><td>{m.macro_f1.toFixed(3)}</td><td>{m.train_seconds}s</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <h3>Per crop ({nice(metrics.best_model)})</h3>
            <table className="o-table">
              <thead><tr><th>Crop</th><th>Precision</th><th>Recall</th><th>F1</th><th>Test fields</th></tr></thead>
              <tbody>
                {Object.entries(best.per_class).map(([c, r]) => (
                  <tr key={c}><th>{nice(c)}</th><td>{r.precision.toFixed(2)}</td><td>{r.recall.toFixed(2)}</td><td>{r["f1-score"].toFixed(2)}</td><td>{r.support}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="o-card">
            <h2>Confusion matrix</h2>
            <p className="muted">Rows: true crop. Columns: predicted crop.</p>
            <div className="cm-wrap">
              <table className="cm">
                <thead><tr><th />{metrics.classes.map((c) => <th key={c} title={nice(c)}>{nice(c).slice(0, 6)}</th>)}</tr></thead>
                <tbody>
                  {best.confusion_matrix.map((row, i) => {
                    const total = row.reduce((a, b) => a + b, 0) || 1;
                    return (
                      <tr key={i}>
                        <th>{nice(metrics.classes[i])}</th>
                        {row.map((v, j) => {
                          const share = v / total;
                          return <td key={j} style={{ background: `rgba(${i === j ? "46,139,61" : "198,40,43"}, ${Math.min(0.85, share)})`, color: share > 0.5 ? "#fff" : "inherit" }}>{v}</td>;
                        })}
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
            {metrics.models.random_forest?.top_features && (
              <>
                <h3>Most useful features (Random Forest)</h3>
                <div className="chart">
                  <ResponsiveContainer width="100%" height={260}>
                    <BarChart data={metrics.models.random_forest.top_features.slice(0, 12)} layout="vertical" margin={{ left: 40, right: 10 }}>
                      <XAxis type="number" tick={{ fontSize: 11 }} />
                      <YAxis type="category" dataKey="feature" tick={{ fontSize: 11 }} width={100} />
                      <Tooltip />
                      <Bar dataKey="importance" fill={SERIES[0]} radius={[0, 3, 3, 0]} isAnimationActive={false} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </>
            )}
          </div>
        </section>
      )}

      <section className="o-card">
        <h2>Farmer feedback on detected crops</h2>
        <p className="muted">
          Farmers confirm or correct the crop in the app. Add these to the training labels and retrain to improve the model.
        </p>
        <div className="o-actions">
          <button className="o-btn" disabled={!feedback.length}
                  onClick={() => api.exportFeedback().then((r) => setExportMsg(`Saved ${r.rows} rows to ${r.file}`))}>
            Add feedback to training labels
          </button>
          {exportMsg && <span className="muted">{exportMsg}</span>}
        </div>
        {feedback.length === 0 ? <p className="muted">No feedback yet.</p> : (
          <table className="o-table">
            <thead><tr><th>Date</th><th>Location</th><th>Predicted</th><th>Farmer says</th><th>Language</th></tr></thead>
            <tbody>
              {feedback.slice(0, 50).map((f) => (
                <tr key={f.id} className={f.correct ? "" : "wrong"}>
                  <td>{f.created_at.slice(0, 10)}</td><td>{f.lat.toFixed(4)}, {f.lon.toFixed(4)}</td>
                  <td>{nice(f.predicted)}</td><td>{nice(f.actual)}</td><td>{f.language}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </>
  );
}
