/** Research-only, lazy real ONNX execution. No network, CPU EP or server fallback. */
import {PORTABLE_RUNTIME,PORTABLE_INPUTS,PORTABLE_ROPE_FREQUENCIES,isPortableGeometry} from './portable-profile.mjs';
const CHECKPOINT='c5e732ccb7171fb597dc7db1a1e89039af4407d1d0270ebb7e3b1dde69821950';
export const DEVICE_ONNX_RUNTIME=PORTABLE_RUNTIME;
interface Assets {status:'ready';manifest:{runtime:{id:string;version:string;protocol:string};files:readonly{name:string;kind:string}[]};readFile(name:string):Promise<Uint8Array>}
interface Value {type:string;dims:readonly number[];data:ArrayLike<number>}
interface Session {inputNames:readonly string[];outputNames:readonly string[];run(feeds:Record<string,unknown>):Promise<Record<string,Value>>;release():void|Promise<void>}
export interface DeviceOrt {version?:string;env?:{versions?:{web?:string}};Tensor:new(type:'int32'|'float32',data:Int32Array|Float32Array,dims:readonly number[])=>unknown;InferenceSession:{create(graph:Uint8Array,options:{executionProviders:['webgpu'];externalData:{path:string;data:Uint8Array}[];enableCpuMemArena:false;enableMemPattern:false;extra:{session:{disable_cpu_ep_fallback:'1'}}}):Promise<Session>}}
export interface DeviceTokenizer {encode(text:string,options:{add_special_tokens:false}):{ids:ArrayLike<number>}}
interface Options {loadOrt:()=>Promise<DeviceOrt>;loadTokenizer?:(json:unknown,config:unknown)=>Promise<DeviceTokenizer>;signal?:AbortSignal;timeoutMs?:number;loadTimeoutMs?:number;onInvalidate?:()=>void}
interface Profile {version:number;precision:string;checkpointSha256:string;runtime:typeof DEVICE_ONNX_RUNTIME;graph:string;weights:string;tokenizer:string;tokenizerConfig:string;maxTokens:number;maxQueries:number;vocabSize:number;profile:string;inputs:string[];outputs:string[];headDimension:number;ropeTheta:number;ropeInverseFrequencies:readonly number[];scoreLayout:string}
const equal=(a:unknown,b:unknown)=>JSON.stringify(a)===JSON.stringify(b);
const runtimeMatches=(r:Assets['manifest']['runtime'])=>r?.id===DEVICE_ONNX_RUNTIME.id&&r.version===DEVICE_ONNX_RUNTIME.version&&r.protocol===DEVICE_ONNX_RUNTIME.protocol;
function cancelled(signal?:AbortSignal){if(signal?.aborted)throw Error('device inference cancelled');}
async function bounded<T>(work:Promise<T>,signal:AbortSignal|undefined,ms:number):Promise<T>{
 cancelled(signal);let timer:ReturnType<typeof setTimeout>|undefined;let abort:(()=>void)|undefined;
 try{return await Promise.race([work,new Promise<never>((_,reject)=>{timer=setTimeout(()=>reject(Error('device deadline exceeded')),ms);abort=()=>reject(Error('device inference cancelled'));signal?.addEventListener('abort',abort,{once:true});})]);}
 finally{clearTimeout(timer);if(abort)signal?.removeEventListener('abort',abort);}
}
function json(bytes:Uint8Array):unknown{return JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes));}
function profileFrom(value:unknown,assets:Assets):Profile{
 const p=value as Profile;
 if(!p||p.version!==3||p.checkpointSha256!==CHECKPOINT||!runtimeMatches(p.runtime)||p.precision!=='affine-int4-unmerged'||p.profile!=='literal-mentions'||p.maxTokens!==4096||p.maxQueries!==256||p.vocabSize!==151936||!equal(p.inputs,PORTABLE_INPUTS)||!isPortableGeometry(p)||!equal(p.outputs,['scores']))throw Error('unsupported profile');
 for(const[key,kind]of[['graph','graph'],['weights','weights'],['tokenizer','tokenizer'],['tokenizerConfig','profile']]as const){if(typeof p[key]!=='string'||!assets.manifest.files.some(f=>f.name===p[key]&&f.kind===kind))throw Error('missing model file');}
 return p;
}
export async function loadDeviceScorer(assets:Assets,options:Options){
 let session:Session|undefined;let disposed=false;let busy=false;let tokenizer:DeviceTokenizer|undefined;
 const timeout=options.timeoutMs??250;const loadTimeout=options.loadTimeoutMs??60000;
 const invalidate=()=>{if(!disposed){disposed=true;try{options.onInvalidate?.();}catch{/* caller notification cannot restore execution */}try{void Promise.resolve(session?.release()).catch(()=>undefined);}catch{/* invalid session remains closed */}}};
 if(!Number.isFinite(loadTimeout)||loadTimeout<=0||loadTimeout>60000||!Number.isFinite(timeout)||timeout<=0||timeout>250)throw Error('device backend unavailable');
 let ort:DeviceOrt;let profile:Profile;
 try{await bounded((async()=>{
  cancelled(options.signal);
  if(assets.status!=='ready'||!runtimeMatches(assets.manifest.runtime))throw Error('not ready');
  const profiles=assets.manifest.files.filter(f=>f.kind==='profile'&&f.name==='profile.json');if(profiles.length!==1)throw Error('missing profile');
  profile=profileFrom(json(await assets.readFile('profile.json')),assets);
  ort=await options.loadOrt();cancelled(options.signal);
  if((ort.version??ort.env?.versions?.web)!==DEVICE_ONNX_RUNTIME.version)throw Error('unsupported runtime');
  const graph=await assets.readFile(profile.graph),weights=await assets.readFile(profile.weights);cancelled(options.signal);
  session=await ort.InferenceSession.create(graph,{executionProviders:['webgpu'],externalData:[{path:profile.weights,data:weights}],enableCpuMemArena:false,enableMemPattern:false,extra:{session:{disable_cpu_ep_fallback:'1'}}});
  if(disposed){void Promise.resolve(session.release()).catch(()=>undefined);throw Error('load expired');}
  cancelled(options.signal);
  if(!equal(session.inputNames,PORTABLE_INPUTS)||!equal(session.outputNames,['scores']))throw Error('unsupported graph');
  if(options.loadTokenizer)tokenizer=await options.loadTokenizer(json(await assets.readFile(profile.tokenizer)),json(await assets.readFile(profile.tokenizerConfig)));
 })(),options.signal,loadTimeout);
 }catch{invalidate();throw Error('device backend unavailable');}
 const active=()=>{if(disposed)throw Error('device scorer disposed');};
 async function performScore(input:{tokens:number[];queryPositions:number[];valid:boolean[]},signal:AbortSignal|undefined,diagnostic:boolean){
   const requestLimit=diagnostic?60000:timeout;
   const start=performance.now();active();cancelled(signal);if(busy)throw Error('device execution busy');
   const{tokens,queryPositions,valid}=input;
   if(!Array.isArray(tokens)||!tokens.length||tokens.length>profile.maxTokens||Array.from(tokens).some(n=>!Number.isSafeInteger(n)||n<0||n>=profile.vocabSize)||!Array.isArray(queryPositions)||!queryPositions.length||queryPositions.length>profile.maxQueries||!Array.isArray(valid)||valid.length!==queryPositions.length||Array.from(valid).some(v=>v!==true)||Array.from(queryPositions).some((p,i)=>!Number.isSafeInteger(p)||p<0||p>=tokens.length||(i>0&&p<=queryPositions[i-1]!))||queryPositions.at(-1)!==tokens.length-1)throw Error('invalid unpadded scorer tensors');
   const check=()=>{if(signal?.aborted||performance.now()-start>=requestLimit){invalidate();throw Error('device deadline exceeded or cancelled');}};
   const geometry=createPortableGeometry(tokens.length,profile.ropeInverseFrequencies,check);
   const feeds={tokens:new ort.Tensor('int32',Int32Array.from(tokens),[tokens.length]),query_positions:new ort.Tensor('int32',Int32Array.from(queryPositions),[queryPositions.length]),token_positions:new ort.Tensor('float32',geometry.tokenPositions,[tokens.length,1]),rope_cos:new ort.Tensor('float32',geometry.cos,[tokens.length,profile.headDimension]),rope_sin:new ort.Tensor('float32',geometry.sin,[tokens.length,profile.headDimension])};
   if(performance.now()-start>=requestLimit){invalidate();throw Error('device deadline exceeded');}
   let result:Record<string,Value>;
   try{busy=true;const work=session!.run(feeds);void work.then(()=>{busy=false;},()=>{busy=false;});result=await bounded(work,signal,requestLimit-(performance.now()-start));}catch{invalidate();throw Error('device execution failed, cancelled or exceeded deadline');}
   if(signal?.aborted||performance.now()-start>=requestLimit){invalidate();throw Error('device deadline exceeded or cancelled');}
   const scores=result.scores;if(Object.keys(result).length!==1||!scores||scores.type!=='float32'||!equal(scores.dims,[queryPositions.length,1])||scores.data.length!==queryPositions.length)throw Error('invalid device output');
   const values=Array.from(scores.data);if(values.some(v=>!Number.isFinite(v)))throw Error('invalid device output');
   const elapsedMs=performance.now()-start;if(elapsedMs>=requestLimit){invalidate();throw Error('device deadline exceeded');}
   return{scores:values,backend:'webgpu' as const,actualForwards:1 as const,elapsedMs};
  }
 return{
  async encode(text:string):Promise<number[]>{active();if(!tokenizer)throw Error('device tokenizer unavailable');if(typeof text!=='string'||text.length>1024*1024)throw Error('invalid tokenizer input');const ids=Array.from(tokenizer.encode(text,{add_special_tokens:false}).ids);if(ids.some(id=>!Number.isSafeInteger(id)||id<0||id>=profile.vocabSize))throw Error('invalid tokenizer output');return ids;},

  async score(input:{tokens:number[];queryPositions:number[];valid:boolean[]},signal?:AbortSignal){const result=await performScore(input,signal,false);return{scores:result.scores,backend:result.backend,actualForwards:result.actualForwards};},
  /** Offline numerical evaluation only. Late completions remain deadline failures. */
  async diagnosticScore(input:{tokens:number[];queryPositions:number[];valid:boolean[]},signal?:AbortSignal){const result=await performScore(input,signal,true);return{...result,timedOut:result.elapsedMs>=250,qualified:false as const};},
  async dispose(){if(!disposed){disposed=true;await session!.release();}}
 };
}

/** Bounded model position geometry only; no semantic decisions or hidden warmup. */
export function createPortableGeometry(sequence:number,frequencies:readonly number[],check:()=>void=()=>{}) {
 if(!Number.isSafeInteger(sequence)||sequence<1||sequence>4096||frequencies.length!==32||!PORTABLE_ROPE_FREQUENCIES.every((v,i)=>frequencies[i]===v))throw Error('invalid portable geometry');
 const tokenPositions=new Float32Array(sequence),cos=new Float32Array(sequence*64),sin=new Float32Array(sequence*64);
 for(let row=0;row<sequence;row++){
  if(row%64===0)check();tokenPositions[row]=row;
  for(let column=0;column<32;column++){const angle=Math.fround(row*frequencies[column]!);const c=Math.fround(Math.cos(angle)),s=Math.fround(Math.sin(angle));const offset=row*64+column;cos[offset]=c;cos[offset+32]=c;sin[offset]=s;sin[offset+32]=s;}
 }
 check();return {tokenPositions,cos,sin};
}
