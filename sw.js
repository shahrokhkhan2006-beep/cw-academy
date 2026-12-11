const CACHE = 'cw-academy-v2';
const ASSETS = ['./', './index.html', './manifest.json', './icon.svg'];
self.addEventListener('install', e => e.waitUntil(caches.open(CACHE).then(c => c.addAll(ASSETS))));
self.addEventListener('fetch', e => {
  if (e.request.url.includes('daily_feed.json')) return e.respondWith(fetch(e.request));
  e.respondWith(caches.match(e.request).then(r => r || fetch(e.request)));
});
