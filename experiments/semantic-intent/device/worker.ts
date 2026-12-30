/** Dedicated-worker RPC. User request text never enters errors, progress or logs. */
import{createBrowserDeviceAssetStorage,ensureDeviceAssets,validateDeviceAssetManifest,type DeviceAssetsReady,type DeviceAssetStorage,type DeviceAssetTrust}from'./assets.js';
import{DEVICE_ONNX_RUNTIME,loadDeviceScorer,type DeviceOrt}from'./onnx-backend.js';
import{prepareDevicePacket,packDevicePacket,selectDeviceFields}from'./protocol.js';
interface Scorer{encode(text:string):Promise<number[]>;score(input:{tokens:number[];queryPositions:number[];valid:boolean[]},signal?:AbortSignal):Promise<{scores:number[];backend:'webgpu';actualForwards:1}>;dispose():Promise<void>}
export interface DeviceManifestCache{get(input:{artifactBaseUrl:string;manifestSha256:string},signal:AbortSignal):Promise<Uint8Array|null>;put(input:{artifactBaseUrl:string;manifestSha256:string},bytes:Uint8Array,signal:AbortSignal):Promise<void>}
export interface DeviceWorkerDependencies{manifestCache?:DeviceManifestCache;fetch:typeof fetch;storage:()=>DeviceAssetStorage;ensureAssets?:typeof ensureDeviceAssets;validateManifest?:typeof validateDeviceAssetManifest;loadScorer?:(assets:DeviceAssetsReady,signal:AbortSignal,onInvalidate:()=>void)=>Promise<Scorer>;post:(message:unknown)=>void;now?:()=>number}
interface Prepare{artifactBaseUrl:string;manifestSha256:string;runtime?:typeof DEVICE_ONNX_RUNTIME}
function record(v:unknown):Record<string,unknown>{if(!v||typeof v!=='object'||Array.isArray(v))throw Error('invalid-input');return v as Record<string,unknown>;}
function prepareInput(v:unknown):Prepare{const p=record(v);if(Object.keys(p).some(k=>!['artifactBaseUrl','manifestSha256','runtime'].includes(k))||typeof p.artifactBaseUrl!=='string'||p.artifactBaseUrl.length>2048||typeof p.manifestSha256!=='string'||!/^[a-f0-9]{64}$/u.test(p.manifestSha256))throw Error('invalid-input');const u=new URL(p.artifactBaseUrl);if(u.protocol!=='https:'||u.username||u.password||u.search||u.hash)throw Error('invalid-input');if(p.runtime&&(Object.entries(DEVICE_ONNX_RUNTIME).some(([k,v])=>record(p.runtime)[k]!==v)||Object.keys(record(p.runtime)).length!==3))throw Error('invalid-input');return{artifactBaseUrl:u.href.replace(/\/?$/u,'/'),manifestSha256:p.manifestSha256,runtime:DEVICE_ONNX_RUNTIME};}
async function limited<T>(work:(signal:AbortSignal)=>Promise<T>,ms:number):Promise<T>{const abort=new AbortController();let timer:ReturnType<typeof setTimeout>|undefined;try{return await Promise.race([work(abort.signal),new Promise<never>((_,reject)=>{timer=setTimeout(()=>{abort.abort();reject(Error('timeout'));},ms);})]);}finally{clearTimeout(timer);abort.abort();}}
async function readManifestResponse(response:Response):Promise<Uint8Array>{
 if(!response.ok||response.redirected||!response.body)throw Error('unavailable');const length=response.headers.get('content-length');if(length!==null&&(!/^\d+$/u.test(length)||Number(length)>1048576))throw Error('invalid-input');
 const reader=response.body.getReader();const chunks:Uint8Array[]=[];let total=0;try{while(true){const{done,value}=await reader.read();if(done)break;total+=value.byteLength;if(total>1048576)throw Error('invalid-input');chunks.push(value);}}finally{await reader.cancel().catch(()=>{});reader.releaseLock();}
 const output=new Uint8Array(total);let at=0;for(const chunk of chunks){output.set(chunk,at);at+=chunk.length;}return output;
}
/** Model metadata only. Exact request history never enters this namespace. */
export function createWorkerManifestCache(caches:CacheStorage,origin:string):DeviceManifestCache{
 const base=new URL(origin);if(base.protocol!=='https:'||base.username||base.password||base.search||base.hash)throw Error('invalid-input');
 const url=(input:{artifactBaseUrl:string;manifestSha256:string})=>{const p=prepareInput(input);return new URL(`/__device_manifest_cache_v1/${p.manifestSha256}/${encodeURIComponent(p.artifactBaseUrl)}`,base.origin).href;};
 return{
  async get(input,signal){signal.throwIfAborted();const response=await(await caches.open('semantic-device-manifests-v1')).match(url(input));signal.throwIfAborted();if(!response)return null;const bytes=await readManifestResponse(response);signal.throwIfAborted();return bytes;},
  async put(input,bytes,signal){signal.throwIfAborted();if(!bytes.length||bytes.length>1048576)throw Error('invalid-input');await(await caches.open('semantic-device-manifests-v1')).put(url(input),new Response(new Uint8Array(bytes).buffer,{headers:{'content-length':String(bytes.length)}}));signal.throwIfAborted();}
 };
}
export function createDeviceWorkerHandler(deps:DeviceWorkerDependencies){
 let inspected:{key:string;bytes:Uint8Array;manifest:Awaited<ReturnType<typeof validateDeviceAssetManifest>>['manifest']}|undefined;
 let assets:DeviceAssetsReady|undefined;let scorer:Scorer|undefined;let busy=false;let invalidated=false;
 const now=deps.now??(()=>performance.now());
 const invalidate=()=>{invalidated=true;deps.post({type:'invalidated'});};
 async function manifest(input:Prepare){const key=JSON.stringify(input);if(inspected?.key===key)return inspected;
  return limited(async signal=>{
   const trust:DeviceAssetTrust={sha256:input.manifestSha256,runtime:DEVICE_ONNX_RUNTIME};
   const cached=await deps.manifestCache?.get(input,signal);
   if(cached){const bytes=new Uint8Array(cached);const verified=await(deps.validateManifest??validateDeviceAssetManifest)(bytes,trust);inspected={key,bytes,manifest:verified.manifest};return inspected;}
   const response=await deps.fetch(new URL('manifest.json',input.artifactBaseUrl),{signal,credentials:'omit',redirect:'error',cache:'no-store'});
   const bytes=await readManifestResponse(response);const verified=await(deps.validateManifest??validateDeviceAssetManifest)(bytes,trust);signal.throwIfAborted();
   await deps.manifestCache?.put(input,new Uint8Array(bytes),signal);signal.throwIfAborted();
   inspected={key,bytes,manifest:verified.manifest};return inspected;
  },30000);
 }
 return async function handle(message:unknown):Promise<{id:string;ok:boolean;value?:unknown;code?:string}>{
  let id='invalid';try{const m=record(message);if(typeof m.id!=='string'||!m.id||m.id.length>128||Object.keys(m).some(k=>!['id','method','input'].includes(k)))throw Error('invalid-input');id=m.id;if(busy)throw Error('busy');busy=true;
   try{
    if(m.method==='inspect'||m.method==='prepare'){
     const input=prepareInput(m.input),checked=await manifest(input);
     if(m.method==='prepare'){if(scorer)await scorer.dispose();scorer=undefined;assets=undefined;assets=await(deps.ensureAssets??ensureDeviceAssets)(checked.bytes,{sha256:input.manifestSha256,runtime:DEVICE_ONNX_RUNTIME},{storage:deps.storage(),fetch:deps.fetch,baseUrl:input.artifactBaseUrl,timeoutMs:1800000,onProgress:p=>deps.post({type:'progress',verifiedBytes:p.verifiedBytes,totalBytes:p.totalBytes})});}
     return{id,ok:true,value:{totalBytes:checked.manifest.totalBytes,modelId:checked.manifest.modelId,revision:checked.manifest.revision}};
    }
    if(m.method==='load'){
     if(!assets||invalidated)throw Error('unavailable');if(scorer)await scorer.dispose();scorer=undefined;
     scorer=await limited(signal=>(deps.loadScorer??loadBrowserDeviceScorer)(assets!,signal,invalidate),60000).catch(error=>{invalidate();throw error;});return{id,ok:true,value:{backend:'webgpu',loaded:true,confidence:null}};
    }
    if(m.method==='score'){
     const started=now(),input=record(m.input);if(!scorer||invalidated)throw Error('unavailable');if(Object.keys(input).some(k=>!['packet','text','budgetMs'].includes(k))||typeof input.text!=='string'||typeof input.budgetMs!=='number'||!Number.isFinite(input.budgetMs)||input.budgetMs<=0||input.budgetMs>250)throw Error('invalid-input');
     const packet=prepareDevicePacket(input.packet,input.text,input.budgetMs);const check=()=>{if(now()-started>=packet.budgetMs){invalidate();throw Error('timeout');}};check();
     const result=await limited(async signal=>{const packed=await packDevicePacket(packet,text=>scorer!.encode(text),check);check();const output=await scorer!.score(packed,signal);check();if(output.backend!=='webgpu'||output.actualForwards!==1)throw Error('unavailable');const selected=selectDeviceFields(packet,output.scores);check();return{selected,backend:output.backend,actualForwards:output.actualForwards,confidence:null,inputTokens:packed.tokens.length,contextTokens:packed.contextTokens,elapsedMs:now()-started};},Math.max(1,packet.budgetMs-(now()-started))).catch(error=>{invalidate();throw error;});check();return{id,ok:true,value:result};
    }
    throw Error('invalid-input');
   }finally{busy=false;}
  }catch(error){const message=error instanceof Error?error.message:'';const code=message.includes('unresolved-tie')?'unresolved':message.includes('timeout')||message.includes('deadline')?'timeout':message==='busy'?'busy':message==='invalid-input'||message.startsWith('device-protocol:')?'invalid-input':'unavailable';return{id,ok:false,code};}
 };
}
/** Configure installed ORT before session creation; never infer paths from its chunk URL. */
export function configureDeviceWorkerRuntime(ort:unknown,workerUrl:string):void{
 const url=new URL(workerUrl);if(url.protocol!=='https:'||url.username||url.password||url.search||url.hash)throw Error('unavailable');
 const wasm=record(record(record(ort).env).wasm);
 wasm.wasmPaths={wasm:new URL('./ort-wasm-simd-threaded.asyncify.wasm',url).href,mjs:new URL('./ort-wasm-simd-threaded.asyncify.mjs',url).href};
}
export async function loadBrowserDeviceScorer(assets:DeviceAssetsReady,signal:AbortSignal,onInvalidate:()=>void):Promise<Awaited<ReturnType<typeof loadDeviceScorer>>>{
 const[{Tokenizer},ort]=await Promise.all([import('@huggingface/tokenizers'),import('onnxruntime-web/webgpu')]);
 configureDeviceWorkerRuntime(ort,globalThis.location.href);
 return loadDeviceScorer(assets,{signal,onInvalidate,loadOrt:async()=>ort as unknown as DeviceOrt,loadTokenizer:async(json,config)=>new Tokenizer(json as ConstructorParameters<typeof Tokenizer>[0],config as ConstructorParameters<typeof Tokenizer>[1])});
}
const workerGlobal=globalThis as unknown as{constructor:{name:string};caches:CacheStorage;location:{origin:string};postMessage:(m:unknown)=>void;addEventListener:(event:string,fn:(event:{data:unknown})=>void)=>void};
if(workerGlobal.constructor?.name==='DedicatedWorkerGlobalScope'){
 const handler=createDeviceWorkerHandler({fetch:globalThis.fetch.bind(globalThis),storage:()=>createBrowserDeviceAssetStorage(workerGlobal.caches,workerGlobal.location.origin),post:m=>workerGlobal.postMessage(m),manifestCache:createWorkerManifestCache(workerGlobal.caches,workerGlobal.location.origin)});
 workerGlobal.addEventListener('message',event=>{void handler(event.data).then(reply=>workerGlobal.postMessage(reply));});
}
