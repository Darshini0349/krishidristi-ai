// KrishiDrishti service worker: lets the app install on phones and open without network.
// Pages and files: network first, saved copy when offline. Field data (/api) is never cached here.
const CACHE = "kd-v3";

self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (event) => event.waitUntil(self.clients.claim()));

self.addEventListener("fetch", (event) => {
  const req = event.request;
  const url = new URL(req.url);
  if (req.method !== "GET" || url.origin !== self.location.origin || url.pathname.startsWith("/api/")) return;
  event.respondWith(
    fetch(req)
      .then((res) => {
        if (res.ok) {
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put(req, copy));
        }
        return res;
      })
      .catch(() => caches.match(req).then((hit) => hit || caches.match("/")))
  );
});

// Daily irrigation alerts for officers (Web Push from the KrishiDrishti server)
self.addEventListener("push", (event) => {
  let msg = { title: "KrishiDrishti", body: "", url: "/officer" };
  try { msg = { ...msg, ...event.data.json() }; } catch { /* plain text */ }
  event.waitUntil(self.registration.showNotification(msg.title, {
    body: msg.body, tag: msg.tag || "kd-alert", renotify: true,
    icon: "/icons/icon-192.png", badge: "/icons/icon-192.png", data: { url: msg.url || "/officer" },
  }));
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const url = event.notification.data?.url || "/";
  event.waitUntil(self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((list) => {
    const open = list.find((c) => "navigate" in c);
    if (!open) return self.clients.openWindow(url);
    return open.navigate(url).then((c) => (c || open).focus()).catch(() => self.clients.openWindow(url));
  }));
});
