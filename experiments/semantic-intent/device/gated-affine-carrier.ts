/** Bounded research-only gate/up continuation, independent of the scorer. */
import {leaseNativeAffineOutput} from './affine-operator-carrier.js';
import type {AffineCarrierDevice,AffineGpuOutputLease,NativeAffineContinuation,NativeAffineOrtCarrier} from './affine-operator-carrier.js';
import {prepareAffineOperator} from './affine-operator-probe.js';
import type {AffineMatrix,AffineOperatorInput,AffineOperatorPlan} from './affine-operator-probe.js';
type BufferPort=ReturnType<AffineCarrierDevice['createBuffer']>;
type TensorPort=ReturnType<NativeAffineOrtCarrier['Tensor']['fromGpuBuffer']>;
type Outputs=Awaited<ReturnType<NativeAffineContinuation['run']>>;
const MATRIX_LIMIT=1_048_576,OPERATIONS_LIMIT=110_000_000;
const GPU_STORAGE_COPY=0x80|0x4|0x8;
const invalid=()=>new TypeError('Invalid native gated affine carrier contract');
const snapshot=(plan:AffineOperatorPlan):AffineMatrix=>({columns:plan.dimensions[0]!,rows:plan.dimensions[1]!,packed:plan.packed,scales:plan.scales,biases:plan.biases});
const exactNames=(actual:readonly string[],expected:readonly string[])=>actual.length===expected.length&&expected.every((name,i)=>actual[i]===name);
/** The same original projection input and two independently admitted contiguous
 * output-row tiles are borrowed by a pinned native continuation. A caller owns
 * graph identity, physical GPU attestation, deadline, and the independent oracle.
 * Only the final activated tile can be read; no model or full-layer claim. */
export async function runNativeGatedAffineCarrier(
 device:AffineCarrierDevice,ort:NativeAffineOrtCarrier,continuation:NativeAffineContinuation,
 gateMatrix:AffineMatrix,upMatrix:AffineMatrix,input:AffineOperatorInput,signal?:AbortSignal,
 clock:()=>number=()=>performance.now(),
):Promise<{readonly values:Float32Array;readonly gateBytes:{readonly logical:number;readonly allocated:number};readonly upBytes:{readonly logical:number;readonly allocated:number};readonly continuationMs:number;readonly cleanupMs:number;readonly totalMs:number;readonly qualified:false}>{
 const start=clock();signal?.throwIfAborted();
 if(input.kind!=='projection'||ort.env.versions.web!=='1.31.1'||!exactNames(continuation.inputNames,['gateBase','upBase','originalX'])||!exactNames(continuation.outputNames,['activated']))throw invalid();
 // Capture all caller-owned arrays before the first await. Aggregate limits
 // do not permit two individually admissible tiles to double old probe caps.
 const gatePlan=prepareAffineOperator(gateMatrix,input),gate=snapshot(gatePlan);
 const fixedInput:AffineOperatorInput={kind:'projection',count:gatePlan.dimensions[2]!,values:gatePlan.values};
 const up=snapshot(prepareAffineOperator(upMatrix,fixedInput)),{count,values:original}=fixedInput;
 const {rows,columns}=gate;
 if(up.rows!==rows||up.columns!==columns||2*rows*columns>MATRIX_LIMIT||2*rows*columns*count>OPERATIONS_LIMIT||2*rows*count>MATRIX_LIMIT)throw invalid();
 if(await ort.env.webgpu.device!==device)throw invalid();signal?.throwIfAborted();
 const leases:AffineGpuOutputLease[]=[],tensors:TensorPort[]=[];
 let xBuffer:BufferPort|undefined,outputs:Outputs|undefined,values:Float32Array|undefined;
 let continuationMs:number|undefined;
 let workFailure:unknown,workFailed=false;
 const borrow=(buffer:BufferPort,dims:readonly number[])=>{
  const tensor=ort.Tensor.fromGpuBuffer(buffer,{dims,dataType:'float32'});
  if(tensors.includes(tensor))throw invalid();tensors.push(tensor);
  if(tensor.location!=='gpu-buffer')throw new TypeError('GPU carrier required');return tensor;
 };
 try{
  for(const matrix of [gate,up]){signal?.throwIfAborted();leases.push(await leaseNativeAffineOutput(device,matrix,fixedInput,clock));}
  signal?.throwIfAborted();
  xBuffer=device.createBuffer({size:original.byteLength,usage:GPU_STORAGE_COPY});
  device.queue.writeBuffer(xBuffer,0,new Uint8Array(original.buffer,original.byteOffset,original.byteLength).slice().buffer);
  const before=clock();
  const gateBase=borrow(leases[0]!.buffer,leases[0]!.dimensions),upBase=borrow(leases[1]!.buffer,leases[1]!.dimensions),originalX=borrow(xBuffer,[count,columns]);
  signal?.throwIfAborted();outputs=await continuation.run({gateBase,upBase,originalX});signal?.throwIfAborted();
  const result=outputs.activated;
  if(Object.keys(outputs).length!==1||!result||result.type!=='float32'||result.dims.length!==2||result.dims[0]!==count||result.dims[1]!==rows||result.data.length!==count*rows||Array.from(result.data).some(v=>!Number.isFinite(v)))throw new TypeError('Invalid native gated affine result');
  values=Float32Array.from(result.data);
  if(!values.every(Number.isFinite))throw new TypeError('Invalid native gated affine result');
  continuationMs=clock()-before;
 }catch(error){workFailed=true;workFailure=error;}
  // Retain all borrowed storage until native work returns, even when aborted.
  // A single disposal failure must not skip the remaining resources.
  let failure:unknown,failed=false,cleanupStart=NaN;
  const remember=(error:unknown)=>{if(!failed){failed=true;failure=error;}};
  try{cleanupStart=clock();}catch(error){remember(error);}
  for(const tensor of new Set(Object.values(outputs??{})))try{tensor.dispose?.();}catch(error){remember(error);}
  for(const tensor of tensors)try{tensor.dispose();}catch(error){remember(error);}
  for(const lease of leases)try{await lease.release();}catch(error){remember(error);}
  if(xBuffer){try{await device.queue.onSubmittedWorkDone();}catch(error){remember(error);}finally{try{xBuffer.destroy();}catch(error){remember(error);}}}
  if(workFailed)throw workFailure;
  if(failed)throw failure;
  const cleanupMs=clock()-cleanupStart;
 const totalMs=clock()-start;
 if(!values||continuationMs===undefined||![continuationMs,cleanupMs,totalMs].every(v=>Number.isFinite(v)&&v>=0))throw new TypeError('Invalid gated affine carrier clock');
 const bytes=(lease:AffineGpuOutputLease)=>Object.freeze({logical:lease.logicalByteLength,allocated:lease.allocatedByteLength});
 return {values,gateBytes:bytes(leases[0]!),upBytes:bytes(leases[1]!),continuationMs,cleanupMs,totalMs,qualified:false};
}
