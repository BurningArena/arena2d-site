/* Service worker фан-сайта Arena 2D: работа без сети.
   Страницы — сначала сеть, при её отсутствии — сохранённая копия.
   Стили, скрипты, данные, шрифты и картинки — из кэша с фоновым обновлением.
   После установки в фоне сохраняются все страницы из sitemap.xml (около 3 МБ),
   чтобы справочник открывался без интернета. Чтобы сбросить кэш у всех, увеличьте VERSION. */
var VERSION = 'a2d-v7';
var PAGES = VERSION + '-pages', ASSETS = VERSION + '-assets';
var CORE = ['/', '/offline/', '/mobs/', '/items/', '/locations/', '/tools/', '/news/', '/map/',
  '/gde-dobyt/', '/kogo-bit/', '/sravnenie/', '/remesla/', '/redkaya-dobycha/', '/recepty/', '/umeniya/'];
var CORE_ASSETS = ['/assets/site.css?v=2', '/assets/fonts.css', '/assets/fonts-map.css', '/assets/db.json?v=3',
  '/favicon.svg', '/favicon.png', '/icons/icon-192.png'];

self.addEventListener('install', function (e) {
  e.waitUntil(Promise.all([
    caches.open(PAGES).then(function (c) { return c.addAll(CORE); }),
    caches.open(ASSETS).then(function (c) { return c.addAll(CORE_ASSETS); })
  ]).then(function () { return self.skipWaiting(); }));
});

self.addEventListener('activate', function (e) {
  e.waitUntil(caches.keys().then(function (keys) {
    return Promise.all(keys.filter(function (k) { return k.indexOf(VERSION) !== 0; }).map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }).then(warm));
});

/* фоновое сохранение всех страниц справочника по sitemap.xml */
function warm() {
  return fetch('/sitemap.xml', { cache: 'no-store' }).then(function (r) { return r.text(); }).then(function (xml) {
    var urls = (xml.match(/<loc>[^<]+<\/loc>/g) || []).map(function (s) { return new URL(s.slice(5, -6)).pathname; });
    return caches.open(PAGES).then(function (c) {
      var i = 0;
      function next() {
        if (i >= urls.length) return Promise.resolve();
        var batch = urls.slice(i, i += 6);
        return Promise.all(batch.map(function (u) {
          return c.match(u).then(function (hit) { return hit || fetch(u).then(function (r) { if (r.ok) return c.put(u, r); }); }).catch(function () {});
        })).then(next);
      }
      return next();
    });
  }).catch(function () {});
}

function isAsset(url) {
  return /^\/(assets|icons|img\/mobs)\//.test(url.pathname) || /\.(css|js|json|woff2|png|svg|jpg|webp)$/.test(url.pathname);
}

self.addEventListener('fetch', function (e) {
  var req = e.request;
  if (req.method !== 'GET') return;
  var url = new URL(req.url);
  if (url.origin !== location.origin) return;           // форум, Метрика и прочие сайты — без вмешательства
  if (url.pathname === '/sw.js' || url.pathname.indexOf('/img/og/') === 0) return;

  if (req.mode === 'navigate') {
    var key = url.pathname;                              // без ?source=pwa и прочих параметров
    e.respondWith(fetch(req).then(function (r) {
      if (r.ok) { var copy = r.clone(); caches.open(PAGES).then(function (c) { c.put(key, copy); }); }
      return r;
    }).catch(function () {
      return caches.match(key, { ignoreSearch: true }).then(function (hit) { return hit || caches.match('/offline/'); });
    }));
    return;
  }

  if (isAsset(url)) {
    e.respondWith(caches.open(ASSETS).then(function (c) {
      return c.match(req).then(function (hit) {
        var net = fetch(req).then(function (r) { if (r.ok) c.put(req, r.clone()); return r; }).catch(function () { return hit || Response.error(); });
        return hit || net;
      });
    }));
  }
});
