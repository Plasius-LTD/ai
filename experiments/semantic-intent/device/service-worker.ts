/** Only built public app assets. Model bytes and private diagnostic data use separate stores. */
interface StaticAsset { path:string;bytes:number;sha256:string }
interface StaticConfiguration { cacheName:string;assets:readonly StaticAsset[] }
interface StaticEvent { request?:Request; waitUntil(work:Promise<unknown>):void;respondWith?(work:Promise<Response>):void }
interface StaticWorkerPort {location:{origin:string};caches:CacheStorage;fetch:typeof fetch;addEventListener(type:string,listener:(event:StaticEvent)=>void):void}
const PREFIX='device-static-v1-';
async function digest(bytes:Uint8Array){return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new Uint8Array(bytes).buffer)),v=>v.toString(16).padStart(2,'0')).join('');}
async function verified(response:Response,asset:StaticAsset,signal?:AbortSignal){
 if(!response.ok||response.redirected||!response.body)throw Error('Offline asset unavailable');
 const reader=response.body.getReader();const output=new Uint8Array(asset.bytes);let count=0;
 try{while(true){signal?.throwIfAborted();const part=await reader.read();signal?.throwIfAborted();if(part.done)break;if(count+part.value.length>asset.bytes)throw Error('Offline asset size');output.set(part.value,count);count+=part.value.length;}if(count!==asset.bytes||await digest(output)!==asset.sha256)throw Error('Offline asset integrity');return new Response(output.buffer,{headers:response.headers});}finally{void reader.cancel().catch(()=>{});reader.releaseLock();}
}
export function installDeviceStaticWorker(scope:StaticWorkerPort,configuration:StaticConfiguration){
 if(!/^device-static-v1-[a-z0-9-]{1,80}$/.test(configuration.cacheName)||!configuration.assets.length||configuration.assets.length>256)throw Error('Invalid static cache plan');
 const assets=new Map<string,StaticAsset>();let total=0;
 for(const asset of configuration.assets){if(!/^[a-zA-Z0-9_-][a-zA-Z0-9_./-]*\.(?:html|js|mjs|wasm|css|json)$/.test(asset.path)||asset.path.split('/').some(s=>!s||s==='..'||s==='.')||!Number.isSafeInteger(asset.bytes)||asset.bytes<1||asset.bytes>128*1024**2||!/^[a-f0-9]{64}$/.test(asset.sha256))throw Error('Invalid static asset');const url=new URL(asset.path,scope.location.origin+'/').href;if(assets.has(url))throw Error('Duplicate static asset');assets.set(url,Object.freeze({...asset}));total+=asset.bytes;}
 if(total>512*1024**2)throw Error('Static cache too large');const cacheName=configuration.cacheName;
 scope.addEventListener('install',event=>{event.waitUntil((async()=>{
  const abort=new AbortController();const timer=setTimeout(()=>abort.abort(),240_000);
  const work=(async()=>{const cache=await scope.caches.open(cacheName);for(const[url,asset]of assets){abort.signal.throwIfAborted();const response=await scope.fetch(url,{cache:'no-store',credentials:'omit',redirect:'error',signal:abort.signal});const checked=await verified(response,asset,abort.signal);abort.signal.throwIfAborted();await cache.put(url,checked);}})();
  let rejectAbort:()=>void=()=>{};const cancelled=new Promise<never>((_resolve,reject)=>{rejectAbort=()=>reject(Error('Offline install interrupted'));abort.signal.addEventListener('abort',rejectAbort,{once:true});});
  try{await Promise.race([work,cancelled]);}catch{await scope.caches.delete(cacheName);throw Error('Offline installation incomplete');}finally{clearTimeout(timer);abort.signal.removeEventListener('abort',rejectAbort);}
 })());});
 scope.addEventListener('activate',event=>{event.waitUntil((async()=>{for(const name of await scope.caches.keys())if(name.startsWith(PREFIX)&&name!==cacheName)await scope.caches.delete(name);})());});
 scope.addEventListener('fetch',event=>{
  const request=event.request;if(!request||request.method!=='GET')return;const url=new URL(request.url);if(url.origin!==scope.location.origin||url.search||url.hash)return;if(url.pathname==='/')url.pathname='/index.html';const asset=assets.get(url.href);if(!asset)return;
  event.respondWith?.((async()=>{try{const hit=await(await scope.caches.open(cacheName)).match(url.href);if(!hit)throw Error('Offline app incomplete');return await verified(hit,asset);}catch{return new Response('Offline app unavailable. Reconnect to install the complete app.',{status:503,headers:{'content-type':'text/plain','cache-control':'no-store'}});}})());
 });
}
