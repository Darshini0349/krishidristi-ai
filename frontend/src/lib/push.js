// Phone / browser notifications (Web Push) shared by the officer alerts and the farmer's daily water message.
import { api } from "./api.js";

function keyBytes(b64) {
  const pad = "=".repeat((4 - (b64.length % 4)) % 4);
  const raw = atob((b64 + pad).replace(/-/g, "+").replace(/_/g, "/"));
  return Uint8Array.from(raw, (c) => c.charCodeAt(0));
}

// Errors carry a code so each page can show its own (translated) text.
export class PushError extends Error {
  constructor(code, message) { super(message); this.code = code; }
}

export async function workerReady() {
  if (!("serviceWorker" in navigator) || !("PushManager" in window) || !("Notification" in window)) {
    throw new PushError("unsupported", "This browser cannot get notifications.");
  }
  if (!window.isSecureContext) {
    throw new PushError("https", "Notifications need https or localhost. Open the app with the tunnel link or http://localhost:8000.");
  }
  const timeout = new Promise((_, no) => setTimeout(() => no(new PushError("not_installed",
    "App not installed yet: open the built app at http://localhost:8000 (not the :5173 dev page).")), 6000));
  return Promise.race([navigator.serviceWorker.ready, timeout]);
}

// -> PushSubscription (asks for permission first)
export async function getSubscription() {
  const reg = await workerReady();
  if ((await Notification.requestPermission()) !== "granted") {
    throw new PushError("blocked", "Notifications are blocked. Allow them in the browser settings for this site.");
  }
  const existing = await reg.pushManager.getSubscription();
  if (existing) return existing;
  const { key } = await api.pushKey();
  return reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: keyBytes(key) });
}

export async function currentSubscription() {
  try { return await (await workerReady()).pushManager.getSubscription(); } catch { return null; }
}
