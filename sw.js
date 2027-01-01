/**
 * Pride World City — Lightweight Offline & App-Shell Service Worker
 * Network-first for HTML navigations, stale-while-revalidate for static assets,
 * and network-only bypass for /api/ and /cdn-cgi/ endpoints.
 */

const CACHE_NAME = "pwc-shell-v20270101";
const CORE_SHELL = [
  "/",
  "/articles",
  "/faq",
  "/ai-facts.json",
  "/css/style.min.css?v=20261202f",
  "/css/masterplan.min.css?v=20261202f",
  "/js/analytics.min.js?v=20261203a",
  "/js/gemini-advisor.min.js?v=20261220a",
  "/site.webmanifest",
  "/404.html"
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) =>
      Promise.allSettled(CORE_SHELL.map((url) => cache.add(url)))
    )
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(
        keys
          .filter((key) => key !== CACHE_NAME)
          .map((key) => caches.delete(key))
      )
    )
  );
  self.clients.claim();
});

self.addEventListener("fetch", (event) => {
  const { request } = event;
  if (request.method !== "GET") return;

  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname.startsWith("/api/") || url.pathname.startsWith("/cdn-cgi/")) return;

  // Network-first for HTML navigations so content updates appear immediately
  if (request.mode === "navigate") {
    event.respondWith(
      fetch(request)
        .then((response) => {
          if (response && response.ok) {
            const copy = response.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(request, copy));
          }
          return response;
        })
        .catch(() =>
          caches.match(request).then((cached) => cached || caches.match("/404.html"))
        )
    );
    return;
  }

  // Stale-while-revalidate for static assets
  if (/\.(?:css|js|webp|jpe?g|png|svg|woff2|ico|json)$/i.test(url.pathname)) {
    event.respondWith(
      caches.match(request, { ignoreSearch: true }).then((cached) => {
        const networkFetch = fetch(request)
          .then((response) => {
            if (response && response.ok) {
              const copy = response.clone();
              caches.open(CACHE_NAME).then((cache) => cache.put(request, copy));
            }
            return response;
          })
          .catch(() => cached);

        return cached || networkFetch;
      })
    );
  }
});
