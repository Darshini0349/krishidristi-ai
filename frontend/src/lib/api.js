const BASE = import.meta.env.VITE_API_URL || "";

export class ApiError extends Error {
  constructor(status, detail) {
    super(detail);
    this.status = status;
  }
}

async function request(path, options = {}) {
  let res;
  try {
    res = await fetch(`${BASE}${path}`, { headers: { "Content-Type": "application/json" }, ...options });
  } catch {
    throw new ApiError(0, "offline");
  }
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const b = await res.json();
      detail = typeof b.detail === "string" ? b.detail : JSON.stringify(b.detail);
    } catch { /* not JSON */ }
    throw new ApiError(res.status, detail);
  }
  return res.json();
}

const qs = (p) => new URLSearchParams(p).toString();

export const api = {
  meta: () => request("/api/meta"),
  // opts: { crop, outline: "lat,lon;lat,lon;...", lang, force, state, district }
  field: (lat, lon, opts = {}) => {
    const p = { lat, lon, lang: opts.lang || "en" };
    if (opts.crop) p.crop = opts.crop;
    if (opts.outline) p.outline = opts.outline;
    if (opts.force) p.force = "true";
    if (opts.state) p.state = opts.state;
    if (opts.district) p.district = opts.district;
    return request(`/api/field?${qs(p)}`);
  },
  // Place name: our server first (it caches); if that fails, ask OpenStreetMap directly from the phone
  place: async (lat, lon, lang = "en") => {
    try {
      const p = await request(`/api/place?${qs({ lat: lat.toFixed(4), lon: lon.toFixed(4), lang })}`);
      if (p && Object.keys(p).length) return p;
    } catch { /* fall through */ }
    const url = `https://nominatim.openstreetmap.org/reverse?${qs({ lat, lon, format: "jsonv2", zoom: 14, addressdetails: 1, "accept-language": `${lang},en` })}`;
    const res = await fetch(url);
    if (!res.ok) throw new ApiError(res.status, "place lookup failed");
    const a = (await res.json()).address || {};
    return {
      village: a.village || a.hamlet || a.town || a.city || a.suburb || a.neighbourhood || a.locality,
      subdistrict: a.county || a.subdistrict || a.municipality,
      district: a.state_district || a.district,
      state: a.state,
    };
  },
  districts: () => request("/api/districts"),
  districtLocation: (state, name) => request(`/api/district_location?${qs({ state, name })}`),
  summary: () => request("/api/summary"),
  metrics: () => request("/api/metrics"),
  feedback: (body) => request("/api/feedback", { method: "POST", body: JSON.stringify(body) }),
  feedbackList: () => request("/api/feedback"),
  exportFeedback: () => request("/api/feedback/export", { method: "POST" }),
  reload: () => request("/api/reload", { method: "POST" }),
  coverage: (state, name) => request(`/api/coverage?${qs({ state, name })}`),
  adviceFeedback: (body) => request("/api/advice_feedback", { method: "POST", body: JSON.stringify(body) }),
  accuracy: () => request("/api/accuracy"),
  officerDistricts: () => request("/api/officer/districts"),
  officerDistrict: (state, district, days = 30) => request(`/api/officer/district?${qs({ state, district, days })}`),
  officerLayer: (state, district) => request(`/api/officer/district_layer?${qs({ state, district })}`),
  reportUrl: (state, district, days = 30) => `${BASE}/api/officer/report.pdf?${qs({ state, district, days })}`,
  officerAlerts: (state, district) => request(`/api/officer/alerts?${qs({ state, district })}`),
  officerAlertsRun: (state, district) => request(`/api/officer/alerts/run?${qs({ state, district })}`, { method: "POST" }),
  pushKey: () => request("/api/push/key"),
  pushSubscribe: (body) => request("/api/push/subscribe", { method: "POST", body: JSON.stringify(body) }),
  pushUnsubscribe: (endpoint) => request("/api/push/unsubscribe", { method: "POST", body: JSON.stringify({ endpoint }) }),
  farmerSubscribe: (body) => request("/api/push/farmer_subscribe", { method: "POST", body: JSON.stringify(body) }),
  farmerUnsubscribe: (endpoint, lat, lon) => request("/api/push/farmer_unsubscribe", { method: "POST", body: JSON.stringify({ endpoint, lat, lon }) }),
  pushTest: (endpoint) => request("/api/push/test", { method: "POST", body: JSON.stringify({ endpoint }) }),
  officerLayerStats: (state, district) => request(`/api/officer/district_layer_stats?${qs({ state, district })}`),
  layerUrl: (name) => `${BASE}/api/layer/${name}.png?v=${Date.now()}`,
};

// Saved fields live on the phone
const FIELDS_KEY = "kd_fields";
export const myFields = {
  list() {
    try { return JSON.parse(localStorage.getItem(FIELDS_KEY) || "[]"); } catch { return []; }
  },
  add(f) {
    const all = myFields.list().filter((x) => !(Math.abs(x.lat - f.lat) < 1e-5 && Math.abs(x.lon - f.lon) < 1e-5));
    all.unshift({ ...f, id: Date.now() });
    try { localStorage.setItem(FIELDS_KEY, JSON.stringify(all.slice(0, 12))); } catch { /* storage full */ }
  },
  remove(id) {
    try { localStorage.setItem(FIELDS_KEY, JSON.stringify(myFields.list().filter((x) => x.id !== id))); } catch { /* ignore */ }
  },
};
