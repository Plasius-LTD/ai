/** Opt-in bounded research GPU-buffer handoff. No import from the scorer. */
import {AFFINE_OPERATOR_WGSL,prepareAffineOperator} from './affine-operator-probe.js';
import type {AffineMatrix,AffineOperatorInput,AffineNativeDevice} from './affine-operator-probe.js';
type BufferPort=ReturnType<AffineNativeDevice['createBuffer']>;
export interface AffineCarrierDevice extends AffineNativeDevice {
 readonly queue:AffineNativeDevice['queue'] & {onSubmittedWorkDone():Promise<void>};
}
export interface AffineGpuOutputLease {
 readonly buffer:BufferPort;
 readonly dimensions:readonly [number,number];
 /** Exact float32 tensor bytes, excluding the final storage alignment tail. */
 readonly logicalByteLength:number;
 /** Physical buffer allocation, padded to a complete 16-byte storage block. */
 readonly allocatedByteLength:number;
 readonly setupMs:number;
 /** Time to submit, not completion of GPU execution. */
 readonly submitMs:number;
 release():Promise<void>;
}
const COPY_SRC=0x4,COPY_DST=0x8,UNIFORM=0x40,STORAGE=0x80;
export async function leaseNativeAffineOutput(
 device:AffineCarrierDevice,
 matrix:AffineMatrix,
 input:AffineOperatorInput,
 clock:()=>number=()=>performance.now(),
):Promise<AffineGpuOutputLease>{
 const start=clock(),plan=prepareAffineOperator(matrix,input);
 const owned:BufferPort[]=[];
 let submissionAttempted=false;
 let releaseWork:Promise<void>|undefined;
 const allocate=(size:number,usage:number)=>{
  const buffer=device.createBuffer({size,usage});owned.push(buffer);return buffer;
 };
 const release=():Promise<void>=>releaseWork??=(async()=>{
  try{if(submissionAttempted)await device.queue.onSubmittedWorkDone();}
  finally{for(const buffer of owned)buffer.destroy();}
 })();
 try{
  const pipeline=await device.createComputePipelineAsync({layout:'auto',compute:{module:device.createShaderModule({code:AFFINE_OPERATOR_WGSL}),entryPoint:'main'}});
  const payloads=[plan.dimensions,plan.packed,plan.scales,plan.biases,plan.values,plan.indices];
  const inputs=payloads.map((data,index)=>{
   const buffer=allocate(data.byteLength,(index===0?UNIFORM:STORAGE)|COPY_DST);
   device.queue.writeBuffer(buffer,0,new Uint8Array(data.buffer,data.byteOffset,data.byteLength).slice().buffer);return buffer;
  });
  // Borrowed native tensors may read a final vectorized storage block.
  // Keep the logical tensor exactly unchanged; only its physical tail is
  // present and explicitly zeroed. The existing cap is already 16B aligned.
  const logicalByteLength=plan.outputLength*4,allocatedByteLength=Math.ceil(logicalByteLength/16)*16;
  const output=allocate(allocatedByteLength,STORAGE|COPY_SRC|COPY_DST);
  if(allocatedByteLength>logicalByteLength)
   device.queue.writeBuffer(output,logicalByteLength,new ArrayBuffer(allocatedByteLength-logicalByteLength));
  const group=device.createBindGroup({layout:pipeline.getBindGroupLayout(0),entries:[...inputs,output].map((buffer,binding)=>({binding,resource:{buffer}}))});
  const queued=clock();
  const encoder=device.createCommandEncoder(),pass=encoder.beginComputePass();
  pass.setPipeline(pipeline);pass.setBindGroup(0,group);pass.dispatchWorkgroups(plan.workgroups);pass.end();
  submissionAttempted=true;
  device.queue.submit([encoder.finish()]);
  const submitted=clock();
  if(![start,queued,submitted].every(Number.isFinite)||queued<start||submitted<queued)throw new TypeError('Invalid affine submission clock');
  const dimensions:readonly [number,number]=Object.freeze([plan.dimensions[2]!,plan.dimensions[3]===1?plan.dimensions[0]!:plan.dimensions[1]!] as const);
  return Object.freeze({buffer:output,dimensions,logicalByteLength,allocatedByteLength,setupMs:queued-start,submitMs:submitted-queued,release});
 }catch(error){await release();throw error;}
}
interface CarrierTensor {
 readonly location:string;
 dispose():void;
}
interface CarrierResult {
 readonly type:string;
 readonly dims:readonly number[];
 readonly data:ArrayLike<number>;
 dispose?():void;
}
export interface NativeAffineOrtCarrier {
 readonly env:{readonly versions:{readonly web:string};readonly webgpu:{readonly device:Promise<AffineCarrierDevice>|AffineCarrierDevice}};
 readonly Tensor:{fromGpuBuffer(buffer:BufferPort,options:{dims:readonly number[];dataType:'float32'}):CarrierTensor};
}
export interface NativeAffineContinuation {
 readonly inputNames:readonly string[];
 readonly outputNames:readonly string[];
 run(feeds:Readonly<Record<string,CarrierTensor>>):Promise<Record<string,CarrierResult>>;
}
interface CarrierShape {
 readonly inputName:string;
 readonly outputName:string;
 readonly outputDimensions:readonly [number,number];
}
/** Borrow the exact same physical device, carry a GPU tensor into an existing
 * single-input continuation, read only the final output. Caller owns ORT session,
 * physical device attestation, and overall research process deadline.
 */
export async function runNativeAffineCarrier(
 device:AffineCarrierDevice,
 ort:NativeAffineOrtCarrier,
 continuation:NativeAffineContinuation,
 shape:CarrierShape,
 matrix:AffineMatrix,
 input:AffineOperatorInput,
 signal?:AbortSignal,
 clock:()=>number=()=>performance.now(),
):Promise<{readonly values:Float32Array;readonly setupMs:number;readonly submitMs:number;readonly continuationMs:number;readonly cleanupMs:number;readonly totalMs:number;readonly qualified:false}>{
 const start=clock();
 signal?.throwIfAborted();
 const {inputName,outputName,outputDimensions}=shape;
 if(ort.env.versions.web!=='1.31.1'||
    typeof inputName!=='string'||!inputName||typeof outputName!=='string'||!outputName||
    continuation.inputNames.length!==1||continuation.inputNames[0]!==inputName||
    continuation.outputNames.length!==1||continuation.outputNames[0]!==outputName||
    !Array.isArray(outputDimensions)||outputDimensions.length!==2||Array.from(outputDimensions).some(v=>!Number.isSafeInteger(v)||v<=0)||outputDimensions[0]*outputDimensions[1]>1_048_576)
  throw new TypeError('Invalid native affine carrier contract');
 const dims=Object.freeze([outputDimensions[0],outputDimensions[1]] as const);
 if(await ort.env.webgpu.device!==device)throw new TypeError('Invalid native affine carrier contract');
 signal?.throwIfAborted();
 const lease=await leaseNativeAffineOutput(device,matrix,input,clock);
 let tensor:CarrierTensor|undefined,values:Float32Array|undefined,outputs:Record<string,CarrierResult>|undefined;
 let continuationMs:number,cleanupMs:number;
 try{
  signal?.throwIfAborted();
  const before=clock();
  tensor=ort.Tensor.fromGpuBuffer(lease.buffer,{dims:lease.dimensions,dataType:'float32'});
  if(tensor.location!=='gpu-buffer')throw new TypeError('GPU carrier required');
  outputs=await continuation.run({[inputName]:tensor});
  signal?.throwIfAborted();
  const score=outputs[outputName];
  if(Object.keys(outputs).length!==1||!score||score.type!=='float32'||
     score.dims.length!==2||score.dims.some((v,i)=>v!==dims[i])||
     score.data.length!==dims[0]*dims[1]||Array.from(score.data).some(v=>!Number.isFinite(v)))
   throw new TypeError('Invalid affine continuation result');
  values=Float32Array.from(score.data);
  if(!values.every(Number.isFinite))throw new TypeError('Invalid affine continuation result');
  continuationMs=clock()-before;
 }finally{
  let cleanupStart:number;
  try{cleanupStart=clock();}
  finally{
   try{if(outputs)for(const value of Object.values(outputs))value.dispose?.();}
   finally{try{tensor?.dispose();}finally{await lease.release();}}
  }
  cleanupMs=clock()-cleanupStart;
 }
 const totalMs=clock()-start;
 if(!values||![continuationMs,cleanupMs,totalMs].every(v=>Number.isFinite(v)&&v>=0))throw new TypeError('Invalid affine carrier clock');
 return {values,setupMs:lease.setupMs,submitMs:lease.submitMs,continuationMs,cleanupMs,totalMs,qualified:false};
}
