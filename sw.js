/* Makes the site work without signal. Page and lists: newest version from the
   network, or the saved copy if the network fails or takes over 3 seconds.
   Fonts and icons: saved copy first; raise the number in CACHE if they change. */
const CACHE = "shopping-v1";
const CORE = ["./", "lists.json", "manifest.webmanifest", "icons/icon.svg", "fonts/atkinson-400.woff2", "fonts/atkinson-700.woff2", "fonts/fraunces.woff2"];

self.addEventListener("install", e => {
  self.skipWaiting();
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(CORE.map(u => new Request(u, {cache: "reload"})))));
});
self.addEventListener("activate", e => e.waitUntil((async () => {
  // Other sites on the same github.io address share this storage: only remove our own.
  for (const k of await caches.keys()) if (k.startsWith("shopping-") && k !== CACHE) await caches.delete(k);
  await self.clients.claim();
})()));
self.addEventListener("fetch", e => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.origin !== location.origin) return;
  const key = e.request.mode === "navigate" ? new URL("./", self.registration.scope).href : u.origin + u.pathname;
  const save = async r => { if (r.ok) await (await caches.open(CACHE)).put(key, r.clone()); return r; };
  const saved = () => caches.open(CACHE).then(c => c.match(key));
  if (/\/(fonts|icons)\//.test(u.pathname)){
    e.respondWith(saved().then(r => r || fetch(e.request).then(save)));
    return;
  }
  const net = fetch(e.request.mode === "navigate" ? key : e.request, {cache: "no-cache"}).then(save);
  e.waitUntil(net.catch(() => {}));
  e.respondWith((async () => {
    const slow = new Promise(r => setTimeout(r, 3000));
    const first = await Promise.race([net.catch(() => null), slow]);
    return (first && first.ok && first) || (await saved()) || net;
  })());
});
