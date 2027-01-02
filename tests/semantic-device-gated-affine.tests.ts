import {describe,expect,it,vi} from 'vitest';
import {runNativeGatedAffineCarrier} from '../experiments/semantic-intent/device/gated-affine-carrier.js';
import type {AffineCarrierDevice,NativeAffineContinuation,NativeAffineOrtCarrier} from '../experiments/semantic-intent/device/affine-operator-carrier.js';
import type {AffineMatrix,AffineOperatorInput} from '../experiments/semantic-intent/device/affine-operator-probe.js';
const matrix=(rows=5,columns=64):AffineMatrix=>({rows,columns,packed:new Uint32Array(rows*columns/8),scales:new Float32Array(rows*columns/64).fill(1),biases:new Float32Array(rows*columns/64)});
const input=():AffineOperatorInput=>({kind:'projection',count:3,values:Float32Array.from({length:192},(_,i)=>i/100)});
const final=Float32Array.from({length:15},(_,i)=>i/10);
function fixture(){
 const owned:ReturnType<AffineCarrierDevice['createBuffer']>[]=[],tensors:ReturnType<NativeAffineOrtCarrier['Tensor']['fromGpuBuffer']>[]=[];
 const pass={setPipeline:vi.fn(),setBindGroup:vi.fn(),dispatchWorkgroups:vi.fn(),end:vi.fn()};
 const encoder={beginComputePass:vi.fn(()=>pass),copyBufferToBuffer:vi.fn(),finish:vi.fn(()=>({}))};
 const device:AffineCarrierDevice={queue:{writeBuffer:vi.fn(),submit:vi.fn(),onSubmittedWorkDone:vi.fn(async()=>{})},createBuffer:vi.fn(()=>{const b={mapAsync:vi.fn(async()=>{throw Error('readback forbidden');}),getMappedRange:vi.fn(()=>{throw Error('readback forbidden');}),unmap:vi.fn(),destroy:vi.fn()};owned.push(b);return b;}),createShaderModule:vi.fn(()=>({})),createComputePipelineAsync:vi.fn(async()=>({getBindGroupLayout:()=>({})})),createBindGroup:vi.fn(()=>({})),createCommandEncoder:vi.fn(()=>encoder)};
 const ort:NativeAffineOrtCarrier={env:{versions:{web:'1.31.1'},webgpu:{device:Promise.resolve(device)}},Tensor:{fromGpuBuffer:vi.fn(()=>{const t={location:'gpu-buffer',dispose:vi.fn()};tensors.push(t);return t;})}};
 const result={type:'float32',dims:[3,5],data:final,dispose:vi.fn()};
 const continuation:NativeAffineContinuation={inputNames:['gateBase','upBase','originalX'],outputNames:['activated'],run:vi.fn(async()=>({activated:result}))};
 return {device,ort,continuation,owned,tensors,encoder,result};
}
const allClean=(f:ReturnType<typeof fixture>)=>{for(const b of f.owned){expect(b.destroy).toHaveBeenCalledOnce();expect(b.mapAsync).not.toHaveBeenCalled();expect(b.getMappedRange).not.toHaveBeenCalled();}for(const t of f.tensors)expect(t.dispose).toHaveBeenCalledOnce();};
describe('bounded paired native gated affine continuation',()=>{
 it('carries both exact aligned base tensors plus the same original input, reads only final and releases all resources',async()=>{
  const f=fixture(),x=input(),g=matrix(),u=matrix();let clock=0;
  const r=await runNativeGatedAffineCarrier(f.device,f.ort,f.continuation,g,u,x,undefined,()=>++clock);
  expect(r.values).toEqual(final);expect(r.qualified).toBe(false);expect(r.gateBytes).toEqual({logical:60,allocated:64});expect(r.upBytes).toEqual(r.gateBytes);
  expect(f.owned).toHaveLength(15);expect(f.device.createBuffer).toHaveBeenNthCalledWith(7,{size:64,usage:0x80|0x4|0x8});expect(f.device.createBuffer).toHaveBeenNthCalledWith(14,{size:64,usage:0x80|0x4|0x8});expect(f.device.createBuffer).toHaveBeenNthCalledWith(15,{size:768,usage:0x80|0x4|0x8});
  expect(f.ort.Tensor.fromGpuBuffer).toHaveBeenNthCalledWith(1,f.owned[6],{dims:[3,5],dataType:'float32'});expect(f.ort.Tensor.fromGpuBuffer).toHaveBeenNthCalledWith(2,f.owned[13],{dims:[3,5],dataType:'float32'});expect(f.ort.Tensor.fromGpuBuffer).toHaveBeenNthCalledWith(3,f.owned[14],{dims:[3,64],dataType:'float32'});
  expect(f.continuation.run).toHaveBeenCalledExactlyOnceWith({gateBase:f.tensors[0],upBase:f.tensors[1],originalX:f.tensors[2]});expect(f.encoder.copyBufferToBuffer).not.toHaveBeenCalled();expect(f.result.dispose).toHaveBeenCalledOnce();allClean(f);
 });
 it('captures both matrices and shared input before awaiting a device or creating resources',async()=>{
  const f=fixture(),x=input(),g=matrix(),u=matrix();if(x.kind!=='projection')throw Error();const original=x.values.slice();let release!: (device:AffineCarrierDevice)=>void;
  const ort:NativeAffineOrtCarrier={...f.ort,env:{...f.ort.env,webgpu:{device:new Promise(resolve=>{release=resolve;})}}};
  const work=runNativeGatedAffineCarrier(f.device,ort,f.continuation,g,u,x);x.values.fill(99);g.scales.fill(99);u.scales.fill(99);release(f.device);await work;
  const uploads=vi.mocked(f.device.queue.writeBuffer).mock.calls;for(const b of [f.owned[4],f.owned[11],f.owned[14]])expect(new Float32Array(uploads.find(([buffer])=>buffer===b)![2])).toEqual(original);
  for(const b of [f.owned[2],f.owned[9]])expect(new Float32Array(uploads.find(([buffer])=>buffer===b)![2])).toEqual(new Float32Array([1,1,1,1,1]));
 });
 it('rejects invalid paired dimensions, nonprojection, mismatched native contract and combined caps before allocation',async()=>{
  const pairs:readonly (readonly [AffineMatrix,AffineMatrix,AffineOperatorInput])[]=[[matrix(),matrix(4),input()],[matrix(),matrix(5,128),input()],[matrix(),{...matrix(),scales:new Float32Array(0)},input()],[matrix(),matrix(),{kind:'embedding',indices:new Uint32Array([1])}],[matrix(10000),matrix(10000),input()],[matrix(8000),matrix(8000),{kind:'projection',count:128,values:new Float32Array(8192)}],[matrix(5000),matrix(5000),{kind:'projection',count:128,values:new Float32Array(8192)}]];
  for(const pair of pairs){const f=fixture();await expect(runNativeGatedAffineCarrier(f.device,f.ort,f.continuation,pair[0],pair[1],pair[2])).rejects.toBeDefined();expect(f.owned).toHaveLength(0);}
  for(const change of [{...fixture().continuation,inputNames:['gateBase','upBase']},{...fixture().continuation,outputNames:['other']}]){const f=fixture();await expect(runNativeGatedAffineCarrier(f.device,f.ort,change,matrix(),matrix(),input())).rejects.toThrow('contract');expect(f.owned).toHaveLength(0);}
  const f=fixture(),other=fixture();await expect(runNativeGatedAffineCarrier(f.device,other.ort,f.continuation,matrix(),matrix(),input())).rejects.toThrow('contract');expect(f.owned).toHaveLength(0);
  const wrong:NativeAffineOrtCarrier={...f.ort,env:{...f.ort.env,versions:{web:'0'}}};await expect(runNativeGatedAffineCarrier(f.device,wrong,f.continuation,matrix(),matrix(),input())).rejects.toThrow('contract');expect(f.owned).toHaveLength(0);
 });
 it('does not release borrowed resources until native completion even when aborted',async()=>{
  const f=fixture(),abort=new AbortController();let enter!:()=>void,finish!:()=>void;const entered=new Promise<void>(resolve=>{enter=resolve;});vi.mocked(f.continuation.run).mockImplementation(async()=>{enter();await new Promise<void>(resolve=>{finish=resolve;});return {activated:f.result};});
  const work=runNativeGatedAffineCarrier(f.device,f.ort,f.continuation,matrix(),matrix(),input(),abort.signal);await entered;abort.abort();for(const b of f.owned)expect(b.destroy).not.toHaveBeenCalled();finish();await expect(work).rejects.toBeDefined();allClean(f);
 });
 it('honours early and between-lease cancellation, native queue loss, incomplete output and cleanup clocks',async()=>{
  const early=fixture(),pre=new AbortController();pre.abort();await expect(runNativeGatedAffineCarrier(early.device,early.ort,early.continuation,matrix(),matrix(),input(),pre.signal)).rejects.toBeDefined();expect(early.owned).toHaveLength(0);
  const waiting=fixture(),pending=new AbortController();let ready!:(device:AffineCarrierDevice)=>void;const ort:NativeAffineOrtCarrier={...waiting.ort,env:{...waiting.ort.env,webgpu:{device:new Promise(resolve=>{ready=resolve;})}}};const w=runNativeGatedAffineCarrier(waiting.device,ort,waiting.continuation,matrix(),matrix(),input(),pending.signal);pending.abort();ready(waiting.device);await expect(w).rejects.toBeDefined();expect(waiting.owned).toHaveLength(0);
  const mid=fixture(),abort=new AbortController();vi.mocked(mid.device.queue.submit).mockImplementationOnce(()=>abort.abort());await expect(runNativeGatedAffineCarrier(mid.device,mid.ort,mid.continuation,matrix(),matrix(),input(),abort.signal)).rejects.toBeDefined();expect(mid.owned).toHaveLength(7);allClean(mid);
  const after=fixture(),late=new AbortController();vi.mocked(after.device.queue.submit).mockImplementationOnce(()=>{}).mockImplementationOnce(()=>late.abort());await expect(runNativeGatedAffineCarrier(after.device,after.ort,after.continuation,matrix(),matrix(),input(),late.signal)).rejects.toBeDefined();expect(after.owned).toHaveLength(14);allClean(after);
  const native=fixture();vi.mocked(native.device.queue.onSubmittedWorkDone).mockRejectedValueOnce(Error('lost'));await expect(runNativeGatedAffineCarrier(native.device,native.ort,native.continuation,matrix(),matrix(),input())).rejects.toThrow('lost');allClean(native);
  const xLost=fixture();vi.mocked(xLost.device.queue.onSubmittedWorkDone).mockResolvedValueOnce(undefined).mockResolvedValueOnce(undefined).mockRejectedValueOnce(Error('x queue'));await expect(runNativeGatedAffineCarrier(xLost.device,xLost.ort,xLost.continuation,matrix(),matrix(),input())).rejects.toThrow('x queue');allClean(xLost);
  const incomplete=fixture();vi.mocked(incomplete.continuation.run).mockResolvedValueOnce({other:incomplete.result});await expect(runNativeGatedAffineCarrier(incomplete.device,incomplete.ort,incomplete.continuation,matrix(),matrix(),input())).rejects.toThrow('result');allClean(incomplete);
  const extra=fixture();vi.mocked(extra.continuation.run).mockResolvedValueOnce({activated:extra.result,other:extra.result});await expect(runNativeGatedAffineCarrier(extra.device,extra.ort,extra.continuation,matrix(),matrix(),input())).rejects.toThrow('result');expect(extra.result.dispose).toHaveBeenCalledOnce();allClean(extra);
  const staleClock=fixture();let ticks=0;await expect(runNativeGatedAffineCarrier(staleClock.device,staleClock.ort,staleClock.continuation,matrix(),matrix(),input(),undefined,()=>{if(++ticks===10)throw Error('cleanup clock');return ticks;})).rejects.toThrow('cleanup clock');allClean(staleClock);
  const negativeTime=fixture();ticks=0;await expect(runNativeGatedAffineCarrier(negativeTime.device,negativeTime.ort,negativeTime.continuation,matrix(),matrix(),input(),undefined,()=>++ticks===9?-10:ticks)).rejects.toThrow('clock');allClean(negativeTime);
 });
 it('cleans first lease on second creation failure and all assets on bad native tensor, output or cleanup',async()=>{
  const partial=fixture();vi.mocked(partial.device.createComputePipelineAsync).mockResolvedValueOnce({getBindGroupLayout:()=>({})}).mockRejectedValueOnce(Error('second pipeline'));await expect(runNativeGatedAffineCarrier(partial.device,partial.ort,partial.continuation,matrix(),matrix(),input())).rejects.toThrow('second pipeline');expect(partial.owned).toHaveLength(7);allClean(partial);
  const reused=fixture(),same={location:'gpu-buffer',dispose:vi.fn()};vi.mocked(reused.ort.Tensor.fromGpuBuffer).mockImplementation(()=>same);await expect(runNativeGatedAffineCarrier(reused.device,reused.ort,reused.continuation,matrix(),matrix(),input())).rejects.toThrow('contract');expect(same.dispose).toHaveBeenCalledOnce();allClean(reused);
  const bad=fixture();vi.mocked(bad.ort.Tensor.fromGpuBuffer).mockImplementationOnce(()=>{const t={location:'cpu',dispose:vi.fn()};bad.tensors.push(t);return t;});await expect(runNativeGatedAffineCarrier(bad.device,bad.ort,bad.continuation,matrix(),matrix(),input())).rejects.toThrow('GPU');expect(bad.continuation.run).not.toHaveBeenCalled();allClean(bad);
  for(const value of [{type:'int32',dims:[3,5],data:final},{type:'float32',dims:[1,15],data:final},{type:'float32',dims:[3,5],data:Float32Array.of(1)},{type:'float32',dims:[3,5],data:Array.from({length:15},()=>Number.MAX_VALUE)},{type:'float32',dims:[3,5],data:Float32Array.from({length:15},()=>NaN)}]){const f=fixture();vi.mocked(f.continuation.run).mockResolvedValueOnce({activated:value});await expect(runNativeGatedAffineCarrier(f.device,f.ort,f.continuation,matrix(),matrix(),input())).rejects.toThrow('result');allClean(f);}
  const cleanup=fixture();cleanup.result.dispose.mockImplementationOnce(()=>{throw Error('dispose failure');});await expect(runNativeGatedAffineCarrier(cleanup.device,cleanup.ort,cleanup.continuation,matrix(),matrix(),input())).rejects.toThrow('dispose failure');allClean(cleanup);
  const native=fixture();vi.mocked(native.continuation.run).mockRejectedValueOnce(Error('native failure'));await expect(runNativeGatedAffineCarrier(native.device,native.ort,native.continuation,matrix(),matrix(),input())).rejects.toThrow('native failure');allClean(native);
 });
});
