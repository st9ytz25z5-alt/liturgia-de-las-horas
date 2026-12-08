const C='horas-v25',F=['./','./index.html','./manifest.webmanifest','./icon.svg'];
self.addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>c.addAll(F))));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==C).map(x=>caches.delete(x))))));
/* la app, primero la red; los textos, de la caché y se refrescan por detrás */
self.addEventListener('fetch',e=>{
 const u=new URL(e.request.url),data=u.pathname.includes('/data/');
 const net=()=>fetch(e.request).then(res=>{if(res.ok){const cp=res.clone();caches.open(C).then(c=>c.put(e.request,cp))}return res});
 e.respondWith(data?caches.match(e.request).then(r=>{const n=net().catch(()=>r);return r||n}):net().catch(()=>caches.match(e.request)));
});
