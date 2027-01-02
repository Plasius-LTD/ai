import {describe,expect,it,vi} from 'vitest';
import {leaseNativeAffineOutput,runNativeAffineCarrier} from '../experiments/semantic-intent/device/affine-operator-carrier.js';
import type {AffineCarrierDevice,NativeAffineContinuation,NativeAffineOrtCarrier} from '../experiments/semantic-intent/device/affine-operator-carrier.js';
import type {AffineMatrix,AffineOperatorInput} from '../experiments/semantic-intent/device/affine-operator-probe.js';
const matrix:AffineMatrix={rows:2,columns:64,packed:new Uint32Array(16),scales:new Float32Array([1,1]),biases:new Float32Array([0,0])};
const input:AffineOperatorInput={kind:'embedding',indices:new Uint32Array([1,0,1])};
const shape={inputName:'x',outputName:'y',outputDimensions:[3,2] as const};
const output={type:'float32',dims:[3,2],data:new Float32Array([1,2,3,4,5,6])};
function fixture(){
 const owned:ReturnType<AffineCarrierDevice['createBuffer']>[]=[];
 const pass={setPipeline:vi.fn(),setBindGroup:vi.fn(),dispatchWorkgroups:vi.fn(),end:vi.fn()};
 const encoder={beginComputePass:vi.fn(()=>pass),copyBufferToBuffer:vi.fn(),finish:vi.fn(()=>({}))};
 const device:AffineCarrierDevice={
  queue:{writeBuffer:vi.fn(),submit:vi.fn(),onSubmittedWorkDone:vi.fn(async()=>{})},
  createBuffer:vi.fn(()=>{
   const buffer={mapAsync:vi.fn(async()=>{throw Error('readback forbidden');}),getMappedRange:vi.fn(()=>{throw Error('readback forbidden');}),unmap:vi.fn(),destroy:vi.fn()};
   owned.push(buffer);return buffer;
  }),
  createShaderModule:vi.fn(()=>({})),createComputePipelineAsync:vi.fn(async()=>({getBindGroupLayout:()=>({})})),createBindGroup:vi.fn(()=>({})),createCommandEncoder:vi.fn(()=>encoder),
 };
 const tensor={location:'gpu-buffer',dispose:vi.fn()};
 const ort:NativeAffineOrtCarrier={env:{versions:{web:'1.31.1'},webgpu:{device:Promise.resolve(device)}},Tensor:{fromGpuBuffer:vi.fn(()=>tensor)}};
 const result={...output,dispose:vi.fn()};
 const continuation:NativeAffineContinuation={inputNames:['x'],outputNames:['y'],run:vi.fn(async()=>({y:result}))};
 return {device,ort,continuation,owned,tensor,pass,encoder,result};
}
describe('opt-in native GPU affine carrier',()=>{
 it('leases exact GPU output, does not map/copy, waits for queue completion and releases once',async()=>{
  const f=fixture();let t=0;const lease=await leaseNativeAffineOutput(f.device,matrix,input,()=>++t);
  expect(lease.dimensions).toEqual([3,64]);expect(lease.buffer).toBe(f.owned[6]);expect(f.owned).toHaveLength(7);
  expect(f.device.queue.submit).toHaveBeenCalledOnce();expect(f.pass.dispatchWorkgroups).toHaveBeenCalledWith(3);expect(f.encoder.copyBufferToBuffer).not.toHaveBeenCalled();
  let finish!:()=>void;vi.mocked(f.device.queue.onSubmittedWorkDone).mockImplementation(()=>new Promise(resolve=>{finish=resolve;}));
  const first=lease.release(),second=lease.release();expect(first).toBe(second);expect(f.device.queue.onSubmittedWorkDone).toHaveBeenCalledOnce();
  for(const buffer of f.owned){expect(buffer.destroy).not.toHaveBeenCalled();expect(buffer.mapAsync).not.toHaveBeenCalled();expect(buffer.getMappedRange).not.toHaveBeenCalled();}
  finish();await first;for(const buffer of f.owned)expect(buffer.destroy).toHaveBeenCalledOnce();
 });
 it('hands the exact borrowed buffer to the same-device public ORT continuation and reads only the final result',async()=>{
  const f=fixture();let t=0;
  const result=await runNativeAffineCarrier(f.device,f.ort,f.continuation,shape,matrix,input,undefined,()=>++t);
  expect(result.values).toEqual(output.data);expect(result.qualified).toBe(false);expect(result.totalMs).toBeGreaterThan(result.continuationMs);
  expect(f.ort.Tensor.fromGpuBuffer).toHaveBeenCalledWith(f.owned[6],{dims:[3,64],dataType:'float32'});
  expect(f.continuation.run).toHaveBeenCalledWith({x:f.tensor});expect(f.tensor.dispose).toHaveBeenCalledOnce();expect(f.result.dispose).toHaveBeenCalledOnce();
  expect(f.owned[6].destroy).toHaveBeenCalledOnce();expect(f.encoder.copyBufferToBuffer).not.toHaveBeenCalled();
  expect(vi.mocked(f.tensor.dispose).mock.invocationCallOrder[0]).toBeLessThan(vi.mocked(f.device.queue.onSubmittedWorkDone).mock.invocationCallOrder[0]);
 });
 it('rejects wrong runtime/device or malformed graph shape before any GPU submission',async()=>{
  for(const s of [{...shape,inputName:''},{...shape,outputName:'wrong'},{...shape,outputDimensions:[0,1] as const},{...shape,outputDimensions:[1e6,2] as const}]){
   const f=fixture();await expect(runNativeAffineCarrier(f.device,f.ort,f.continuation,s,matrix,input)).rejects.toThrow('contract');expect(f.owned).toHaveLength(0);
  }
  const f=fixture(),other=fixture();
  await expect(runNativeAffineCarrier(other.device,f.ort,f.continuation,shape,matrix,input)).rejects.toThrow('contract');
  await expect(runNativeAffineCarrier(f.device,{...f.ort,env:{...f.ort.env,versions:{web:'wrong'}}},f.continuation,shape,matrix,input)).rejects.toThrow('contract');
  expect(f.owned).toHaveLength(0);expect(other.owned).toHaveLength(0);
 });
 it('retains physical ownership through abort or native continuation failure and does not convert to CPU',async()=>{
  const f=fixture(),abort=new AbortController();let enter!:()=>void,finish!:(value:Record<string,typeof output>)=>void;
  const entered=new Promise<void>(resolve=>{enter=resolve;});
  vi.mocked(f.continuation.run).mockImplementation(()=>{enter();return new Promise(resolve=>{finish=resolve;});});
  const work=runNativeAffineCarrier(f.device,f.ort,f.continuation,shape,matrix,input,abort.signal);
  await entered;abort.abort();
  expect(f.owned[6].destroy).not.toHaveBeenCalled();expect(f.tensor.dispose).not.toHaveBeenCalled();
  finish({y:output});await expect(work).rejects.toBeDefined();
  expect(f.owned[6].destroy).toHaveBeenCalledOnce();expect(f.tensor.dispose).toHaveBeenCalledOnce();
  const bad=fixture();bad.tensor.location='cpu';
  await expect(runNativeAffineCarrier(bad.device,bad.ort,bad.continuation,shape,matrix,input)).rejects.toThrow('GPU carrier required');
  expect(bad.continuation.run).not.toHaveBeenCalled();for(const b of bad.owned)expect(b.destroy).toHaveBeenCalledOnce();
  const invalid=fixture();vi.mocked(invalid.continuation.run).mockRejectedValueOnce(new Error('native failure'));
  await expect(runNativeAffineCarrier(invalid.device,invalid.ort,invalid.continuation,shape,matrix,input)).rejects.toThrow('native failure');
  for(const b of invalid.owned)expect(b.destroy).toHaveBeenCalledOnce();
 });
 it('cleans partial native allocation, output disposal failure and cleanup clock failure',async()=>{
  const creation=fixture();vi.mocked(creation.device.createComputePipelineAsync).mockRejectedValueOnce(new Error('pipeline'));
  await expect(leaseNativeAffineOutput(creation.device,matrix,input)).rejects.toThrow('pipeline');
  expect(creation.owned).toHaveLength(0);expect(creation.device.queue.onSubmittedWorkDone).not.toHaveBeenCalled();
  const dispose=fixture();dispose.result.dispose.mockImplementationOnce(()=>{throw Error('output-dispose');});
  await expect(runNativeAffineCarrier(dispose.device,dispose.ort,dispose.continuation,shape,matrix,input)).rejects.toThrow('output-dispose');
  expect(dispose.tensor.dispose).toHaveBeenCalledOnce();for(const b of dispose.owned)expect(b.destroy).toHaveBeenCalledOnce();
  const timing=fixture();let count=0;
  await expect(runNativeAffineCarrier(timing.device,timing.ort,timing.continuation,shape,matrix,input,undefined,()=>{
   if(++count===7)throw Error('cleanup-clock');return count;
  })).rejects.toThrow('cleanup-clock');
  for(const b of timing.owned)expect(b.destroy).toHaveBeenCalledOnce();
 });
 it('rejects incomplete final outputs, queue failure, device loss and bad clocks with cleanup',async()=>{
  for(const bad of [{...output,type:'int32'},{...output,dims:[1,6]},{...output,data:new Float32Array([1])},{...output,data:new Float32Array([1,2,3,4,5,NaN])},{...output,data:[1,2,3,4,5,Number.MAX_VALUE]}]){
   const f=fixture();vi.mocked(f.continuation.run).mockResolvedValueOnce({y:bad});
   await expect(runNativeAffineCarrier(f.device,f.ort,f.continuation,shape,matrix,input)).rejects.toThrow('result');
   for(const b of f.owned)expect(b.destroy).toHaveBeenCalledOnce();
  }
  const submit=fixture();vi.mocked(submit.device.queue.submit).mockImplementationOnce(()=>{throw Error('submit');});
  await expect(leaseNativeAffineOutput(submit.device,matrix,input)).rejects.toThrow('submit');
  expect(submit.device.queue.onSubmittedWorkDone).toHaveBeenCalledOnce();for(const b of submit.owned)expect(b.destroy).toHaveBeenCalledOnce();
  const loss=fixture();vi.mocked(loss.device.queue.onSubmittedWorkDone).mockRejectedValueOnce(new Error('lost'));
  await expect(runNativeAffineCarrier(loss.device,loss.ort,loss.continuation,shape,matrix,input)).rejects.toThrow('lost');
  for(const b of loss.owned)expect(b.destroy).toHaveBeenCalledOnce();
  const clock=fixture();let t=0;await expect(leaseNativeAffineOutput(clock.device,matrix,input,()=>--t)).rejects.toThrow('clock');
  for(const b of clock.owned)expect(b.destroy).toHaveBeenCalledOnce();
 });
});
