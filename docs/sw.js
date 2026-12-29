// Service worker di Basket Data.
// - Guscio dell'app (pagina, icone, manifest): dalla cache, aggiornato in background.
// - Dati (data/*.json): prima la rete, così si vedono sempre i numeri nuovi; offline l'ultima copia salvata.
// - Font di Google: dalla cache dopo il primo caricamento.
// Cambia VERSION quando modifichi index.html, per far aggiornare il guscio subito.
const VERSION = 'v28';
const SHELL = `shell-${VERSION}`;
const DATA = 'data';
const FONTS = 'fonts';
const SHELL_FILES = [
  './index.html',
  './sounds/retina.mp3',
  './manifest.webmanifest',
  './icons/icon-192.png',
  './icons/icon-512.png',
  './icons/apple-touch-icon.png',
  './icons/favicon-32.png',
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(SHELL).then((c) => c.addAll(SHELL_FILES))
      .then(() => caches.open(DATA)).then((c) => c.add('./data/league.json').catch(() => {}))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k.startsWith('shell-') && k !== SHELL).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

async function networkFirst(req) {
  const cache = await caches.open(DATA);
  try {
    const res = await fetch(req);
    if (res.ok) cache.put(req, res.clone());
    return res;
  } catch (e) {
    const hit = await cache.match(req);
    if (hit) return hit;
    throw e;
  }
}

async function staleWhileRevalidate(req, name) {
  const cache = await caches.open(name);
  const hit = await cache.match(req);
  const update = fetch(req).then((res) => {
    if (res.ok || res.type === 'opaque') cache.put(req, res.clone());
    return res;
  }).catch(() => hit);
  return hit || update;
}

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.hostname === 'fonts.googleapis.com' || url.hostname === 'fonts.gstatic.com') {
    event.respondWith(staleWhileRevalidate(req, FONTS));
    return;
  }
  if (url.origin !== self.location.origin) return;
  if ((url.pathname.includes('/data/') && url.pathname.endsWith('.json')) || url.pathname.endsWith('/config.js')) {
    event.respondWith(networkFirst(req));
    return;
  }
  if (req.mode === 'navigate') {
    event.respondWith(
      fetch(req).then((res) => {
        if (res.ok) {
          const copy = res.clone();
          caches.open(SHELL).then((c) => c.put('./index.html', copy));
        }
        return res;
      }).catch(() => caches.match('./index.html'))
    );
    return;
  }
  event.respondWith(staleWhileRevalidate(req, SHELL));
});
