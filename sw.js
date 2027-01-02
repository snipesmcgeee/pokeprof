// PokeProf without internet (DESIGN.md "Playing Without Internet"). The site always comes first; the kept copy is
// only for when it can't be reached. To switch this off in an emergency, publish a version of this file that deletes
// its caches and calls self.registration.unregister(): deleting the file isn't enough.
const PAGE = new URL('pokeprof.html', self.registration.scope).href;
const ICONS = ['manifest.webmanifest', 'icon-180.png', 'icon-192.png', 'icon-512.png', 'icon-tab.png'];
const PICTURES = 'pokeprof-pictures', GAME = 'pokeprof-game-', WAIT_MS = 6000;
const ASSETS = '/pokeprof-assets/';

self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));

// The page asks for this once the game has started. Everything goes in first and the page last, so a version that
// has its page is complete; only then do the older ones go.
async function keep(version, files) {
  const name = GAME + version, cache = await caches.open(name);
  if (await cache.match(PAGE)) return;
  const page = await fetch(PAGE, { cache: 'no-cache' });
  if (!page.ok || !(await page.clone().text()).includes("GAME_VERSION = '" + version + "'")) return;
  await cache.addAll([...files, ...ICONS].map(f => new URL(f, self.registration.scope).href));
  await cache.put(PAGE, page);
  for (const k of await caches.keys()) if (k.startsWith(GAME) && k !== name) await caches.delete(k);
}
self.addEventListener('message', e => {
  if (e.data && e.data.keep) e.waitUntil(keep(String(e.data.keep), e.data.files || []).catch(() => {}));
});

async function kept(url) {
  for (const k of (await caches.keys()).filter(k => k.startsWith(GAME))) {
    const r = await (await caches.open(k)).match(url);
    if (r) return r;
  }
  return null;
}
// The site, skipping the browser's own 10-minute copy; the kept file if that fails or takes too long.
async function siteFirst(url) {
  const site = fetch(url, { cache: 'no-cache' });
  site.catch(() => {});
  try {
    const r = await Promise.race([site, new Promise((_, no) => setTimeout(() => no(new Error('slow')), WAIT_MS))]);
    if (r.ok) return r;
    return (await kept(url)) || r;
  } catch (e) {
    return (await kept(url)) || site;
  }
}
async function picture(request) {
  const cache = await caches.open(PICTURES), hit = await cache.match(request.url);
  if (hit) return hit;
  const r = await fetch(request.url);
  if (r.ok) cache.put(request.url, r.clone());
  return r;
}
self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.origin !== self.location.origin) return; // Google and Firebase: never touched
  const scope = new URL(self.registration.scope).pathname;
  if (url.pathname.startsWith(ASSETS)) { e.respondWith(picture(e.request)); return; }
  if (!url.pathname.startsWith(scope)) return;
  if (url.href.split(/[?#]/)[0] === PAGE) { e.respondWith(siteFirst(PAGE)); return; }
  const file = url.pathname.slice(scope.length);
  if (/^[a-z]+\.js$/.test(file) && url.search || ICONS.includes(file)) e.respondWith(siteFirst(url.href));
});
