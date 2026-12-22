// Service worker del visor: guarda en el navegador los archivos que llevan versión (?v=<huella>, la que pone armar-raiz.sh) y los
// sirve desde ahí en las visitas siguientes. Una versión nueva cambia la huella y la URL, así que nunca sirve algo viejo; al guardar
// la versión nueva de un archivo borra la anterior. La página (index.html) va siempre primero a la red y solo usa lo guardado si
// no hay conexión o el servidor responde con un error (5xx). Una respuesta de error nunca se guarda encima de la copia buena.
// Lo de otros sitios (letras de Google, Open-Meteo, los partes de Albrook) no pasa por aquí.
const CACHE = 'e106-archivos-2', ANTERIOR = 'e106-archivos';

self.addEventListener('install', () => self.skipWaiting());
// al cambiar de nombre se pasa lo bueno de la caché anterior (así nadie vuelve a bajar el modelo) y se borra
self.addEventListener('activate', (e) => e.waitUntil((async () => {
  if (await caches.has(ANTERIOR)) {
    const a = await caches.open(ANTERIOR), k = await caches.open(CACHE);
    for (const req of await a.keys()) { const r = await a.match(req); if (r && r.status === 200 && !(await k.match(req))) await k.put(req, r); }
    await caches.delete(ANTERIOR);
  }
  await self.clients.claim();
})()));

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;
  if (req.mode === 'navigate') {
    e.respondWith((async () => {
      const k = await caches.open(CACHE);
      let r = null; try { r = await fetch(req); } catch (err) { /* sin conexión */ }
      if (r && r.status === 200) { const c = r.clone(); e.waitUntil(k.put(url.pathname, c).catch(() => {})); return r; }
      if (r && r.status < 500) return r;                     // 404 y redirecciones: tal cual, sin guardar
      return (await k.match(url.pathname)) ?? r ?? Response.error();
    })());
    return;
  }
  if (!url.searchParams.has('v')) return;
  e.respondWith(caches.open(CACHE).then(async (k) => {
    const guardado = await k.match(req);
    if (guardado) return guardado;
    const r = await fetch(req);
    if (r.ok && r.status === 200) {
      for (const viejo of await k.keys()) {                 // otra versión del mismo archivo: fuera
        const u = new URL(viejo.url);
        if (u.pathname === url.pathname && u.search !== url.search) k.delete(viejo);
      }
      k.put(req, r.clone());
    }
    return r;
  }));
});
