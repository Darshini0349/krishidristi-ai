import { useCallback, useEffect, useState } from "react";
import { api } from "../lib/api.js";
import { getSubscription, workerReady } from "../lib/push.js";

const DEVICE_KEY = "kd_alert_district";
const fmtDay = (iso) => (iso ? new Date(`${iso}T00:00:00`).toLocaleDateString("en-IN", { day: "numeric", month: "short", weekday: "short" }) : "–");

function litres(v) {
  if (!v) return "–";
  if (v >= 1e5) return `${(v / 1e5).toLocaleString("en-IN", { maximumFractionDigits: 1 })} lakh L`;
  return `${Math.round(v).toLocaleString("en-IN")} L`;
}

// Daily irrigation alert for the officer's district: latest summary, villages, and phone / browser notifications
export default function AlertsCard({ state, district }) {
  const [data, setData] = useState(null);
  const [device, setDevice] = useState(() => {
    try { return JSON.parse(localStorage.getItem(DEVICE_KEY)) || null; } catch { return null; }
  });
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  const [waiting, setWaiting] = useState(false);     // "Make today's alert now" was pressed

  const load = useCallback(() => api.officerAlerts(state, district).then(setData).catch(() => setData(null)), [state, district]);
  useEffect(() => { setData(null); load(); }, [load]);
  useEffect(() => {                       // while today's alert is being made, look again every few seconds
    if (!data?.running) return undefined;
    const id = setTimeout(load, 4000);
    return () => clearTimeout(id);
  }, [data, load]);
  useEffect(() => {                       // the run finished: say what happened
    if (!waiting || !data || data.running) return;
    setWaiting(false);
    if (data.last_run && data.last_run.fields === 0) {
      setMsg(`No fields to check: no farmer checked a field in ${district} in the last 60 days. Check a few fields in the farmer app first.`);
    } else if (data.alerts?.length) {
      setMsg("Today's alert is ready.");
    } else {
      setMsg("Could not make the alert. Look at the server terminal for errors.");
    }
  }, [data, waiting, district]);

  const here = device && device.state === state && device.district === district;

  const turnOn = async () => {
    setBusy(true); setMsg("");
    try {
      const sub = await getSubscription();
      await api.pushSubscribe({ sub: sub.toJSON(), state, district });
      const d = { state, district, endpoint: sub.endpoint };
      localStorage.setItem(DEVICE_KEY, JSON.stringify(d));
      setDevice(d);
      setMsg(`This device will get the ${district} alert every morning.`);
      load();
    } catch (e) { setMsg(e.message); }
    setBusy(false);
  };
  const turnOff = async () => {
    setBusy(true); setMsg("");
    try {
      const reg = await workerReady();
      const sub = await reg.pushManager.getSubscription();
      // the same phone may also get farmer field messages: keep the subscription, only stop the district alert
      if (sub) await api.pushUnsubscribe(sub.endpoint);
    } catch { /* already off */ }
    localStorage.removeItem(DEVICE_KEY);
    setDevice(null); setMsg("Alerts turned off on this device."); setBusy(false);
    load();
  };
  const test = () => {
    setMsg("");
    api.pushTest(device.endpoint).then(() => setMsg("Test sent. It should appear in a few seconds."))
      .catch((e) => setMsg(e.message));
  };
  const runNow = () => {
    setMsg("Checking every field with today's weather. This takes a few minutes for many fields…");
    setWaiting(true);
    api.officerAlertsRun(state, district).then(() => setTimeout(load, 1500))
      .catch((e) => { setWaiting(false); setMsg(e.message); });
  };

  const latest = data?.alerts?.[0];
  const villages = latest?.detail?.villages || [];

  return (
    <section className="o-card alerts">
      <div className="o-head">
        <h2>Daily irrigation alert <small>{district}, every morning at {data?.hour ?? 6}:00</small></h2>
        <div className="o-actions">
          {here ? (
            <>
              <span className="tag ok">Alerts on for this device</span>
              <button className="o-btn ghost" onClick={test}>Send test</button>
              <button className="o-btn ghost" onClick={turnOff} disabled={busy}>Turn off</button>
            </>
          ) : (
            <button className="o-btn" onClick={turnOn} disabled={busy}>{busy ? "Turning on…" : "Turn on alerts on this device"}</button>
          )}
          <button className="o-btn ghost" onClick={runNow} disabled={data?.running}>{data?.running ? "Making today's alert…" : "Make today's alert now"}</button>
        </div>
      </div>
      {device && !here && <p className="muted">This device gets alerts for {device.district}. Turning on here moves them to {district}.</p>}
      {msg && <p className="o-note">{msg}</p>}

      {!latest && !data?.running && (
        <p className="muted">
          No alert yet. Every morning each field farmers checked in the last 60 days is checked again with that day's
          weather and rain forecast, and the officer gets one message: where to irrigate today, where to wait for rain,
          and when the next fields will need water.
        </p>
      )}
      {latest && (
        <>
          <div className={`alert-box ${latest.detail.irrigate_today ? "go" : latest.detail.wait_rain ? "wait" : "ok"}`}>
            <small>{fmtDay(latest.day)} · {latest.detail.fields} fields{latest.sent ? ` · sent to ${latest.sent} device${latest.sent > 1 ? "s" : ""}` : ""}</small>
            <strong>{latest.title}</strong>
            {latest.body.split("\n").map((l) => <span key={l}>{l}</span>)}
          </div>
          <table className="o-table left">
            <thead><tr><th>Village</th><th>Irrigate today</th><th>Do not irrigate (rain coming)</th><th>Next irrigation</th><th>Water today</th></tr></thead>
            <tbody>
              {villages.map((v) => (
                <tr key={v.village}>
                  <th>{v.village}</th>
                  <td>{v.today ? <span className="tag bad">{v.today} field{v.today > 1 ? "s" : ""}{v.urgent ? `, ${v.urgent} urgent` : ""}</span> : "–"}</td>
                  <td>{v.wait ? <span className="tag info">{v.wait} field{v.wait > 1 ? "s" : ""}, ~{v.rain} mm</span> : "–"}</td>
                  <td>{v.next ? fmtDay(v.next) : "–"}</td>
                  <td>{litres(v.litres)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {latest.detail.failed > 0 && <p className="muted">{latest.detail.failed} field(s) could not be checked today (no satellite or weather data).</p>}
        </>
      )}
      <p className="muted small">
        The server (your PC, or the online app) must be running in the morning for the alert to go out.
        {data ? ` Devices getting ${district} alerts: ${data.followers}.` : ""}
      </p>
    </section>
  );
}
