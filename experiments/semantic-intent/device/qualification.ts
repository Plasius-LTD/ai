/** Offline diagnostic evaluator. It has no gameplay dispatch or calibration authority. */
import{packDevicePacket,prepareDevicePacket,selectDeviceFields}from'./protocol.js';
import{createBrowserDeviceAssetStorage}from'./assets.js';
import{createDeviceWorkerHandler,createWorkerManifestCache,loadBrowserDeviceScorer}from'./worker.js';
import type{loadDeviceScorer}from'./onnx-backend.js';
type Scorer=Pick<Awaited<ReturnType<typeof loadDeviceScorer>>,'encode'|'diagnosticScore'|'dispose'>;
export function createQualificationRunner(scorer:Scorer,now=()=>performance.now()){
 return{async run(input:{packet:unknown;text:string;referenceScores?:number[];goldFields?:Record<string,string>}){
  const started=now();let actualForwards=0;
  try{const packet=prepareDevicePacket(input.packet,input.text,250);if(input.referenceScores)selectDeviceFields(packet,input.referenceScores);if(input.goldFields&&(Object.keys(input.goldFields).length!==packet.groups.length||packet.groups.some(g=>!g.choices.includes(input.goldFields![g.id]!))))throw Error('invalid gold');
   const packed=await packDevicePacket(packet,t=>scorer.encode(t));const result=await scorer.diagnosticScore(packed);actualForwards=result.actualForwards;if(result.backend!=='webgpu'||actualForwards!==1)throw Error('invalid backend');const selected=selectDeviceFields(packet,result.scores);const elapsedMs=Math.max(now()-started,result.elapsedMs);
   const maxAbsoluteDifference=input.referenceScores?Math.max(...result.scores.map((v,i)=>Math.abs(v-input.referenceScores![i]!))):null;
   return{execution:'completed' as const,selected,scores:result.scores,inputTokens:packed.tokens.length,actualForwards,elapsedMs,onTime:elapsedMs<250&&!result.timedOut,numericalParity:maxAbsoluteDifference===null?null:maxAbsoluteDifference<=1e-4,maxAbsoluteDifference,exactFields:input.goldFields?Object.entries(input.goldFields).every(([k,v])=>selected[k]===v):null,confidence:null,qualified:false as const,dispatchAdmitted:false as const};
  }catch{return{execution:'failed' as const,actualForwards,elapsedMs:now()-started,onTime:false,numericalParity:null,exactFields:null,confidence:null,qualified:false as const,dispatchAdmitted:false as const};}
 },dispose:()=>scorer.dispose()};
}
/** Explicit operator entry; reuses pinned worker preparation and the same real GPU loader. */
export async function openDeviceQualification(input:{artifactBaseUrl:string;manifestSha256:string}){
 let scorer:Awaited<ReturnType<typeof loadDeviceScorer>>|undefined;
 const handler=createDeviceWorkerHandler({fetch:globalThis.fetch.bind(globalThis),storage:()=>createBrowserDeviceAssetStorage(caches,location.origin),manifestCache:createWorkerManifestCache(caches,location.origin),post:()=>{},loadScorer:async(assets,signal,onInvalidate)=>{scorer=await loadBrowserDeviceScorer(assets,signal,onInvalidate);return scorer;}});
 for(const method of ['prepare','load']){const result=await handler({id:method,method,input:method==='prepare'?input:{}});if(!result.ok)throw Error('Qualification setup unavailable');}
 if(!scorer)throw Error('Qualification scorer unavailable');return createQualificationRunner(scorer);
}
