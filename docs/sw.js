// Deliberately does not cache price data: alerts and quotes should not become stale.
const CACHE = 'boersenradar-ui-v1';
const ASSETS = ['./', './index.html', './styles.css', './app.js', './manifest.webmanifest', './icons/icon-192.png'];
self.addEventListener('install', (event) => {event.waitUntil(caches.open(CACHE).then(cache=>cache.addAll(ASSETS)).then(()=>self.skipWaiting()));});
self.addEventListener('activate', (event) => {event.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim()));});
self.addEventListener('fetch', (event) => {
  if(event.request.method!=='GET') return;
  const url=new URL(event.request.url);
  if(url.pathname.endsWith('data.json')||url.pathname.endsWith('demo.json')) return;
  if(url.origin!==self.location.origin) return;
  event.respondWith(fetch(event.request).catch(()=>caches.match(event.request)));
});
