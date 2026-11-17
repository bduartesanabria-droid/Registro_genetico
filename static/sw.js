self.addEventListener("install", (event) => {
  event.waitUntil(caches.open("herencia-v1").then((cache) => cache.addAll(["/", "/static/styles.css", "/static/app.js"])));
});

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);
  if (event.request.method !== "GET" || url.pathname.startsWith("/api/") || url.pathname.startsWith("/uploads/")) return;
  event.respondWith(
    caches.match(event.request).then((cached) => cached || fetch(event.request).then((response) => {
      const copy = response.clone();
      caches.open("herencia-v1").then((cache) => cache.put(event.request, copy));
      return response;
    }))
  );
});
