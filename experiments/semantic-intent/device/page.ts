/** Local-only diagnostic view. Controller injection keeps DOM tests model-free. */
import {createDeviceExamplePacket} from './protocol.js';
export interface DevicePageController {
 inspect(input:{artifactBaseUrl:string;manifestSha256:string}):Promise<{totalBytes:number;modelId:string;revision:string}>;
 prepare(input:{artifactBaseUrl:string;manifestSha256:string}):Promise<{totalBytes:number;modelId:string;revision:string}>;
 load():Promise<unknown>;
 request(input:{text:string;packet:unknown;expectedGoldFields?:Record<string,string>;recordHistory:boolean}):Promise<unknown>;
 feedback?(id:string,assessment:'correct'|'incorrect'|'unverified'):Promise<unknown>;
 cancel():unknown; history():Promise<unknown[]>;exportHistory():Promise<unknown>;exportAggregate():Promise<unknown>;clearHistory():Promise<unknown>;summary():Promise<unknown>;
}
interface ViewOptions { cacheApp?:()=>Promise<void>; download?:(name:string,value:unknown)=>void }
export function mountDevicePage(doc:Document,controller:DevicePageController,options:ViewOptions={}) {
 const element=(id:string)=>{const found=doc.getElementById(id);if(!found)throw Error('Diagnostic page incomplete');return found;};
 const input=(id:string)=>(element(id) as HTMLInputElement).value;
 if(input('packet').trim()==='{}'){(element('packet') as HTMLTextAreaElement).value=JSON.stringify(createDeviceExamplePacket(),null,2);if(!input('request-text'))(element('request-text') as HTMLTextAreaElement).value='Create a brief ball of heat near Mira.';}
 const show=(id:string,value:unknown)=>{element(id).textContent=typeof value==='string'?value:JSON.stringify(value,null,2);};
 let inspected:{artifactBaseUrl:string;manifestSha256:string}|null=null;
 let lastRequestId:string|null=null;
 let busy=false;const listeners:Array<()=>void>=[];
 const status=(value:string)=>show('status',value);
 const download=options.download??((name:string,value:unknown)=>{const url=URL.createObjectURL(new Blob([JSON.stringify(value,null,2)],{type:'application/json'}));const link=doc.createElement('a');link.href=url;link.download=name;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
 function bind(id:string,operation:()=>Promise<void>|void,interrupt=false){const node=element(id);const handler=async()=>{if(busy&&!interrupt)return;if(!interrupt){busy=true;element('status').setAttribute('aria-busy','true');}try{await operation();}catch{if(id==='run'){show('execution','failed / unavailable');show('semantic','unverified');show('deadline','not measured');show('result','No successful terminal result.');}status('Diagnostic failed or unavailable. No qualification or gameplay action was granted.');}finally{if(!interrupt){busy=false;element('status').setAttribute('aria-busy','false');}}};node.addEventListener('click',handler);listeners.push(()=>node.removeEventListener('click',handler));}
 bind('cache-app',async()=>{if(!options.cacheApp)throw Error('OFFLINE_UNAVAILABLE');status('Caching the diagnostic app and local runtime, not model weights or requests.');await options.cacheApp();status('App/runtime cached. Reload before testing offline; model readiness is separate.');});
 bind('prepare',async()=>{const artifactBaseUrl=input('artifact-base');const url=new URL(artifactBaseUrl);const manifestSha256=input('manifest-sha');if(url.protocol!=='https:'||url.username||url.password||url.search||url.hash||!url.pathname.endsWith('/')||!/^[a-f0-9]{64}$/.test(manifestSha256))throw Error('Invalid profile');(element('load') as HTMLButtonElement).disabled=true;const data=await controller.inspect({artifactBaseUrl,manifestSha256});inspected={artifactBaseUrl,manifestSha256};show('model-details',`${data.modelId} · ${data.revision}\n${data.totalBytes.toLocaleString('en-US')} bytes. Download is not yet authorized.`);(element('load') as HTMLButtonElement).disabled=false;show('load',`Download ${(data.totalBytes/1024**2).toFixed(1)} MiB, verify and load`);status('Manifest checked. Click Download to authorize transfer, verification and local model loading.');});
 for(const id of ['artifact-base','manifest-sha']){const node=element(id);const changed=()=>{inspected=null;(element('load') as HTMLButtonElement).disabled=true;};node.addEventListener('input',changed);listeners.push(()=>node.removeEventListener('input',changed));}
 bind('load',async()=>{if(!inspected||input('artifact-base')!==inspected.artifactBaseUrl||input('manifest-sha')!==inspected.manifestSha256)throw Error('Inspect release first');status('Downloading, verifying and loading locally. Model readiness is not accuracy qualification.');await controller.prepare(inspected);await controller.load();status('Model loaded locally; confidence remains unknown and unqualified.');});
 bind('run',async()=>{const text=input('request-text');if(!text.trim()||text.length>8192)throw Error('Empty request');const packetText=input('packet');const gold=input('gold').trim();if(packetText.length>1024*1024||gold.length>131072)throw Error('Input too large');const packet=JSON.parse(packetText) as unknown;const expectedGoldFields=gold?JSON.parse(gold) as Record<string,string>:undefined;if(expectedGoldFields!==undefined&&(!expectedGoldFields||Array.isArray(expectedGoldFields)||typeof expectedGoldFields!=='object'||Object.values(expectedGoldFields).some(v=>typeof v!=='string')))throw Error('Invalid expected fields');const result=await controller.request({text,packet,...(expectedGoldFields===undefined?{}:{expectedGoldFields}),recordHistory:(element('retain') as HTMLInputElement).checked}) as Record<string,unknown>;
 lastRequestId=result.execution==='succeeded'&&typeof result.requestId==='string'?result.requestId:null;for(const id of ['review-correct','review-incorrect','review-clear'])(element(id) as HTMLButtonElement).disabled=!lastRequestId||!controller.feedback;show('feedback','No posthoc assessment. Original output is preserved.');
 show('execution',result.execution??'unavailable');const semantic=result.semantic??'unverified';show('semantic',semantic==='unverified'?'unverified':`self-assessed ${String(semantic)} (user supplied)`);show('confidence','unknown / unqualified');const elapsed=result.elapsedMs;show('deadline',typeof elapsed==='number'?`${elapsed>=250?'failed':'within budget'} (${elapsed.toFixed(3)} ms)`:'not measured');show('result',result);status('Diagnostic completed. Execution, self-assessed semantics, deadline and qualification are separate.');show('summary',await controller.summary());});
 for(const [id,assessment]of [['review-correct','correct'],['review-incorrect','incorrect'],['review-clear','unverified']] as const)bind(id,async()=>{if(!lastRequestId||!controller.feedback)throw Error('No request to assess');await controller.feedback(lastRequestId,assessment);show('feedback',`User assessment: ${assessment}. This is not authoritative fixture accuracy.`);show('summary',await controller.summary());});
 bind('cancel',()=>{controller.cancel();status('Cancellation requested. Interrupted work is not successful execution.');},true);
 bind('history',async()=>{const rows=await controller.history();show('summary',`${rows.length} private local records. Use the separate export button to reveal their contents.`);status('Private history count inspected.');});
 bind('export-private',async()=>{download('device-private-history.json',await controller.exportHistory());status('Private export requested. Keep this file private; it may contain original requests and character context.');});
 bind('export-aggregate',async()=>{download('device-aggregate.json',await controller.exportAggregate());status('Text-free aggregate export requested. This does not qualify the model.');});
 bind('clear',async()=>{await controller.clearHistory();show('summary',await controller.summary());status('Private local history deleted. Previously exported files remain your responsibility.');});
 return()=>listeners.forEach(remove=>remove());
}
/** Explicit build entry calls this; importing the module performs no IO or inference. */
export async function startDevicePage(createController:()=>unknown|Promise<unknown>) {
 try {const controller=await createController();return mountDevicePage(document,controller as DevicePageController,{cacheApp:async()=>{
  if(!('serviceWorker' in navigator))throw Error('OFFLINE_UNAVAILABLE');
  const registration=await navigator.serviceWorker.register('./service-worker.js',{type:'module',scope:'./'});
  if(registration.active&&!registration.installing&&!registration.waiting)return;
  const worker=registration.installing??registration.waiting;if(!worker)throw Error('OFFLINE_UNAVAILABLE');
  await new Promise<void>((resolve,reject)=>{let timer:ReturnType<typeof setTimeout>;const changed=()=>{if(worker.state==='activated'||worker.state==='installed'){clearTimeout(timer);worker.removeEventListener('statechange',changed);resolve();}else if(worker.state==='redundant'){clearTimeout(timer);worker.removeEventListener('statechange',changed);reject(Error('OFFLINE_UNAVAILABLE'));}};timer=setTimeout(()=>{worker.removeEventListener('statechange',changed);reject(Error('OFFLINE_UNAVAILABLE'));},245000);worker.addEventListener('statechange',changed);changed();});
 }});} catch {const status=document.getElementById('status');if(status)status.textContent='Device worker unavailable. No model execution or provider fallback.';return()=>{};}
}
