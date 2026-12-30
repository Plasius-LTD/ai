/** Diagnostic-only lifecycle. It never dispatches gameplay commands or uploads traces. */
import { summariseDeviceOutcomes, type Outcome } from './journal.js';
import {PORTABLE_RUNTIME} from './portable-profile.mjs';
import { createBrowserJournal } from './persistence.js';
export interface DeviceResult { requestId:string; execution:Exclude<Outcome['execution'],'pending'>; semantic:Outcome['semantic']; deadline:'on-time'|'late'; elapsedMs:number; confidence:null; qualified:false; selected?:Record<string,string>; failureCode?:Outcome['failureCode']; }
export interface DeviceRequest {text:string;packet:unknown;expectedGoldFields?:Record<string,string>;recordHistory:boolean}
interface Preparation {artifactBaseUrl:string;manifestSha256:string;runtime?:unknown}
interface Prepared {totalBytes:number;modelId:string;revision:string}
interface Options {invoke?:(method:string,input:unknown)=>Promise<unknown>;terminate?:()=>void;now?:()=>number;onStatus?:(state:string)=>void;onProgress?:(progress:{verifiedBytes:number;totalBytes:number})=>void;journal?:()=>ReturnType<typeof createBrowserJournal>}
export type DeviceController=ReturnType<typeof createController>;
export type Controller=DeviceController;
export function createController(options:Options={}) {
  let worker:Worker|undefined;let loaded=false;let prepared:Prepared|undefined;let preparedManifestSha256:string|undefined;let busy=false;
  let journalPromise:ReturnType<typeof createBrowserJournal>|undefined;
  let active=false;const cancellations=new Set<()=>void>();
  const outcomes:Outcome[]=[];const requestIds:string[]=[];const savedRequests=new Map<string,Promise<void>>();const feedback=new Map<string,'correct'|'incorrect'|'unverified'>();const setup={inspectSucceeded:0,inspectFailed:0,downloadSucceeded:0,downloadFailed:0,loadSucceeded:0,loadFailed:0};
  const waiting=new Map<string,{resolve:(v:unknown)=>void;reject:(e:Error)=>void}>();
  const now=options.now??(()=>performance.now());
  const journal=()=>journalPromise??=(async()=>{const j=await(options.journal?.()??createBrowserJournal(indexedDB));await j.recover();return j;})();
  const status=(value:string)=>options.onStatus?.(value);
  function terminate(reason='CANCELLED'){loaded=false;worker?.terminate();worker=undefined;for(const p of waiting.values())p.reject(Error(reason));waiting.clear();if(active){active=false;options.terminate?.();}}
  async function invoke(method:string,input:unknown):Promise<unknown>{
    active=true;if(options.invoke)return options.invoke(method,input);
    if(!worker){worker=new Worker(new URL('./worker.js',import.meta.url),{type:'module'});const current=worker;
      worker.onmessage=event=>{if(worker!==current)return;const m=event.data;if(m?.type==='invalidated'){terminate('DEVICE_UNAVAILABLE');status('unavailable');return;}if(m?.type==='progress'){options.onProgress?.({verifiedBytes:m.verifiedBytes,totalBytes:m.totalBytes});return;}const pending=waiting.get(m?.id);if(!pending)return;waiting.delete(m.id);if(m.ok)pending.resolve(m.value);else pending.reject(Error('DEVICE_UNAVAILABLE'));};
      worker.onerror=()=>{terminate();status('failed');};
    }
    const id=crypto.randomUUID();return new Promise((resolve,reject)=>{waiting.set(id,{resolve,reject});worker!.postMessage({id,method,input});});
  }
  async function bounded<T>(promise:Promise<T>,ms:number):Promise<T>{let timer:ReturnType<typeof setTimeout>|undefined;let cancel:(()=>void)|undefined;try{return await Promise.race([promise,new Promise<never>((_,reject)=>{cancel=()=>reject(Error('CANCELLED'));cancellations.add(cancel);timer=setTimeout(()=>{reject(Error('DEADLINE'));terminate();},ms);})]);}finally{clearTimeout(timer);if(cancel)cancellations.delete(cancel);}}
  return {
    async inspect(input:Preparation):Promise<Prepared>{if(busy)throw Error('REQUEST_BUSY');busy=true;status('inspecting');try{input=structuredClone(input);const url=new URL(input.artifactBaseUrl);if(url.protocol!=='https:'||url.username||url.password||url.search||url.hash||!url.pathname.endsWith('/')||!/^[a-f0-9]{64}$/.test(input.manifestSha256))throw Error('INVALID_RELEASE');const result=await bounded(invoke('inspect',input),30000) as Prepared;if(!result||!Number.isSafeInteger(result.totalBytes)||result.totalBytes<1||result.totalBytes>4*1024**3)throw Error('INVALID_RELEASE');setup.inspectSucceeded++;status('inspected');return result;}catch{setup.inspectFailed++;terminate();status('failed');throw Error('INSPECT_FAILED');}finally{busy=false;}},
    async prepare(input:Preparation):Promise<Prepared>{
      if(busy)throw Error('REQUEST_BUSY');busy=true;terminate();prepared=undefined;preparedManifestSha256=undefined;status('downloading');
      try{input=structuredClone(input);const url=new URL(input.artifactBaseUrl);if(url.protocol!=='https:'||url.username||url.password||url.search||url.hash||!url.pathname.endsWith('/')||!/^[a-f0-9]{64}$/.test(input.manifestSha256))throw Error('INVALID_RELEASE');
        const result=await bounded(invoke('prepare',input),31*60*1000) as Prepared;
        if(!result||!Number.isSafeInteger(result.totalBytes)||result.totalBytes<=0||result.totalBytes>4*1024**3||typeof result.modelId!=='string'||!/^[-a-zA-Z0-9._]{1,128}$/.test(result.revision))throw Error('INVALID_RELEASE');
        prepared=result;preparedManifestSha256=input.manifestSha256;setup.downloadSucceeded++;status('verified');return {...result};
      }catch{setup.downloadFailed++;terminate();status('failed');throw Error('PREPARE_FAILED');}finally{busy=false;}
    },
    async load(){if(busy)throw Error('REQUEST_BUSY');if(!prepared)throw Error('ASSETS_NOT_VERIFIED');busy=true;status('loading');try{await bounded(invoke('load',{}),65000);loaded=true;setup.loadSucceeded++;status('ready');}catch{setup.loadFailed++;terminate();status('unavailable');throw Error('LOAD_FAILED');}finally{busy=false;}},
    async request(input:DeviceRequest):Promise<DeviceResult>{
      if(busy)throw Error('REQUEST_BUSY');busy=true;
      const start=now();const id=crypto.randomUUID() as string;let pendingSave:Promise<string>|undefined;let late=false;
      let outcome:Outcome={execution:'failed',semantic:'unverified',elapsedMs:0,confidence:null,failureCode:'execution'};let selected:Record<string,string>|undefined;
      try{
        input=structuredClone(input);
        if(typeof input.text!=='string'||!input.text.trim()||input.text.length>8192||JSON.stringify(input.packet).length>131072)throw Error('INVALID_REQUEST');
        if(input.recordHistory){pendingSave=journal().then(j=>j.begin({text:input.text,modelRevision:prepared?.revision??'unavailable',context:input.packet,...(prepared&&preparedManifestSha256?{resolver:{modelId:prepared.modelId,manifestSha256:preparedManifestSha256,protocol:PORTABLE_RUNTIME.protocol}}:{})},id));await bounded(pendingSave,Math.max(1,250-(now()-start)));}
        if(!loaded)throw Error('MODEL_NOT_READY');
        const left=250-(now()-start);if(left<=0){late=true;throw Error('DEADLINE');}
        const raw=await bounded(invoke('score',{packet:input.packet,text:input.text,budgetMs:left}),left) as {selected:Record<string,string>;backend:string;actualForwards:number};
        if(!raw||raw.backend!=='webgpu'||raw.actualForwards!==1||!raw.selected||Object.values(raw.selected).some(v=>typeof v!=='string'))throw Error('INVALID_OUTPUT');
        selected=raw.selected;late=now()-start>=250;
        const expected=input.expectedGoldFields;
        const semantic:Outcome['semantic']=expected?Object.keys(expected).length===Object.keys(selected).length&&Object.entries(expected).every(([k,v])=>selected![k]===v)?'correct':'incorrect':'unverified';
        outcome={execution:'succeeded',semantic,elapsedMs:Math.max(0,now()-start),confidence:null,...(expected?{goldSource:'user' as const}:{})};
      }catch(error){late=late||(error instanceof Error&&error.message==='DEADLINE')||now()-start>=250;const cancelled=error instanceof Error&&error.message==='CANCELLED';outcome={execution:cancelled?'cancelled':error instanceof Error&&error.message==='MODEL_NOT_READY'?'unavailable':'failed',semantic:'unverified',elapsedMs:late?Math.max(250,now()-start):Math.max(0,now()-start),confidence:null,failureCode:cancelled?'cancelled':'execution'};terminate();status('unavailable');}
      finally{busy=false;}
      const completeElapsed=Math.max(outcome.elapsedMs??0,now()-start);late=late||completeElapsed>=250;outcome={...outcome,elapsedMs:late?Math.max(250,completeElapsed):completeElapsed};
      if(late){terminate();status('unavailable');}
      const result:DeviceResult={requestId:id,execution:outcome.execution as DeviceResult['execution'],semantic:outcome.semantic,deadline:late?'late':'on-time',elapsedMs:outcome.elapsedMs!,confidence:null,qualified:false,...(selected?{selected}:{}),...(outcome.failureCode?{failureCode:outcome.failureCode}:{})};
      outcomes.push(outcome);requestIds.push(id);if(pendingSave){const persisted=pendingSave.then(async()=>{await(await journal()).finish(id,outcome,{...(selected?{selected,backend:'webgpu'}:{}),qualified:false});});savedRequests.set(id,persisted);void persisted.catch(()=>status('history-failed'));}
      if(outcomes.length>500){outcomes.shift();const expired=requestIds.shift()!;savedRequests.delete(expired);feedback.delete(expired);}return result;
    },
    cancel(){for(const reject of cancellations)reject();terminate();status('cancelled');},
    async history(){return (await journal()).exportPrivate();},
    async exportHistory(){return (await journal()).exportPrivate();},
    async clearHistory(){await(await journal()).clear();outcomes.length=0;requestIds.length=0;savedRequests.clear();feedback.clear();},
    async feedback(id:string,assessment:'correct'|'incorrect'|'unverified'){const index=requestIds.indexOf(id);if(index<0||outcomes[index]?.execution!=='succeeded'||!['correct','incorrect','unverified'].includes(assessment))throw Error('INVALID_FEEDBACK');const persisted=savedRequests.get(id);if(persisted){await persisted;await(await journal()).annotate(id,assessment);}feedback.set(id,assessment);return {source:'user' as const,assessment,qualified:false as const};},
    async summary(){const reviews=[...feedback.values()];return {...summariseDeviceOutcomes(outcomes),...setup,userFeedbackCorrect:reviews.filter(v=>v==='correct').length,userFeedbackIncorrect:reviews.filter(v=>v==='incorrect').length,userFeedbackUnverified:reviews.filter(v=>v==='unverified').length,scope:'current-session' as const};},
    async exportAggregate(){return this.summary();},
  };
}
