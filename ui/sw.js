/* The app shell is cached so the interface opens instantly and survives a
   dropped connection. The API is never cached: a citation that came from an
   old response is worse than no answer. */
const CACHE = 'electra-shell-v10';
const SHELL = [
  '/', '/ui/app.css', '/ui/app.js', '/ui/icon-192.png', '/ui/icon-512.png',
  '/ui/manifest.webmanifest'
];

self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(CACHE).then((cache) => cache.addAll(SHELL))
    .then(() => self.skipWaiting()));
});

self.addEventListener('activate', (event) => {
  event.waitUntil(caches.keys().then((keys) => Promise.all(
    keys.filter((key) => key !== CACHE).map((key) => caches.delete(key))))
    .then(() => self.clients.claim()));
});

self.addEventListener('fetch', (event) => {
  const request = event.request;
  if (request.method !== 'GET') return;
  const url = new URL(request.url);
  if (url.pathname.startsWith('/api/')) return;      // always live
  event.respondWith(
    caches.match(request).then((cached) => cached || fetch(request)
      .then((response) => {
        if (response.ok && url.origin === self.location.origin) {
          const copy = response.clone();
          caches.open(CACHE).then((cache) => cache.put(request, copy));
        }
        return response;
      })
      .catch(() => cached))
  );
});
