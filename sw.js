const CACHE_NAME='apnaemitra-v6';
const STATIC_ASSETS=['/apnaemitralogo.png','/manifest.json','/assets/tailwind.css','/assets/aem-v3.css','/assets/aem-ui.js','/assets/aem-data.js','/icons/icon-192.png','/icons/icon-512.png'];
self.addEventListener('install',event=>event.waitUntil((async()=>{
 const cache=await caches.open(CACHE_NAME);
 await cache.add('/offline.html');
 await Promise.allSettled(STATIC_ASSETS.map(p=>cache.add(p)));
 await self.skipWaiting();
})()));
self.addEventListener('activate',event=>event.waitUntil((async()=>{
 await Promise.all((await caches.keys()).filter(k=>k.startsWith('apnaemitra-')&&k!==CACHE_NAME).map(k=>caches.delete(k)));
 await self.clients.claim();
})()));
self.addEventListener('fetch',event=>{
 const url=new URL(event.request.url);
 if(event.request.method!=='GET'||url.origin!==self.location.origin||url.search)return;
 if(event.request.mode==='navigate'){
   if(['/admin.html','/editor.html'].includes(url.pathname))return;
   event.respondWith(fetch(event.request).catch(()=>caches.match('/offline.html')));
 } else if(STATIC_ASSETS.includes(url.pathname)){
   event.respondWith(fetch(event.request).then(async r=>{if(r.ok&&r.type==='basic'&&!r.redirected){try{await (await caches.open(CACHE_NAME)).put(event.request,r.clone())}catch{}}return r}).catch(async()=>await caches.match(event.request)||Response.error()));
 }
});
