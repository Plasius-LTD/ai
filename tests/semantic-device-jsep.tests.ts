import { describe, expect, it, vi } from 'vitest';
import { createJsepScorerLoader } from '../experiments/semantic-intent/device/jsep-candidate.js';
import type { loadDeviceScorer } from '../experiments/semantic-intent/device/onnx-backend.js';
vi.mock('onnxruntime-web/all',()=>({env:{versions:{web:'1.31.1'},webgpu:{profiling:{}},wasm:{}}}));
vi.mock('@huggingface/tokenizers',()=>({Tokenizer:class {encode(){return {ids:[7]};}}}));
type Options=Parameters<typeof loadDeviceScorer>[1];
const assets={} as Parameters<typeof loadDeviceScorer>[0];
function fixture(){
 const ort={env:{versions:{web:'1.31.1'},webgpu:{profiling:{mode:'off'},device:undefined as unknown},wasm:{wasmPaths:undefined as unknown}}};
 const scorer={encode:vi.fn(async()=>[7]),score:vi.fn(),diagnosticScore:vi.fn(),dispose:vi.fn(async()=>{})} as unknown as Awaited<ReturnType<typeof loadDeviceScorer>>;
 const load=vi.fn(async(_assets:unknown,_options:Options)=>scorer);
 return {ort,scorer,load,options:{url:'https://local.test/diagnostic/worker.js',profileKernels:true,loadOrt:vi.fn(async()=>ort),loadScorer:load as typeof loadDeviceScorer}};
}
describe('isolated installed JSEP comparison loader',()=>{
 it('does nothing until explicitly invoked, then pins JSEP asset paths and implementation',async()=>{
  const f=fixture(),p=f.ort.env.webgpu.profiling,loader=createJsepScorerLoader(f.options),signal=new AbortController().signal;
  expect(f.options.loadOrt).not.toHaveBeenCalled();expect(f.load).not.toHaveBeenCalled();
  const s=await loader(assets,signal,()=>{});
  expect(f.ort.env.wasm.wasmPaths).toEqual({wasm:'https://local.test/diagnostic/ort-wasm-simd-threaded.jsep.wasm',mjs:'https://local.test/diagnostic/ort-wasm-simd-threaded.jsep.mjs'});
  expect(s.runtimeImplementation).toBe('ort-jsep-webgpu');expect(s.snapshotKernelTimings()).toMatchObject({complete:null,qualified:false});
  expect(f.load.mock.calls[0]![1].signal).toBe(signal);expect(f.load.mock.calls[0]![1].timeoutMs).toBeUndefined();
  expect(await f.load.mock.calls[0]![1].loadOrt()).toBe(f.ort);
  await s.dispose();await s.dispose();expect(f.scorer.dispose).toHaveBeenCalledTimes(1);expect(f.ort.env.webgpu.profiling).toBe(p);expect(f.ort.env.wasm.wasmPaths).toBeUndefined();
 });
 it.each(['http://local.test/x','https://user@local.test/x','https://local.test/x?q=1','https://local.test/x#h'])( 'rejects unsuitable runtime URL %s',async(url)=>{
  const f=fixture();await expect(createJsepScorerLoader({...f.options,url})(assets,new AbortController().signal,()=>{})).rejects.toThrow('JSEP candidate unavailable');expect(f.load).not.toHaveBeenCalled();
 });
 it('rejects a previously initialized device and incompatible version',async()=>{
  const f=fixture();f.ort.env.webgpu.device={};await expect(createJsepScorerLoader(f.options)(assets,new AbortController().signal,()=>{})).rejects.toThrow();
  f.ort.env.webgpu.device=undefined;f.ort.env.versions.web='old';await expect(createJsepScorerLoader(f.options)(assets,new AbortController().signal,()=>{})).rejects.toThrow();expect(f.load).not.toHaveBeenCalled();
 });
 it('closes configuration after setup failure without exposing private details',async()=>{
  const f=fixture();f.load.mockRejectedValue(Error('private details'));await expect(createJsepScorerLoader(f.options)(assets,new AbortController().signal,()=>{})).rejects.toThrow('JSEP candidate unavailable');expect(f.ort.env.webgpu.profiling.mode).toBe('off');expect(f.ort.env.wasm.wasmPaths).toBeUndefined();
 });
 it('propagates invalidation and restores profiling without altering scorer thresholds',async()=>{
  const f=fixture(),invalid=vi.fn(),s=await createJsepScorerLoader(f.options)(assets,new AbortController().signal,invalid);
  f.load.mock.calls[0]![1].onInvalidate!();expect(invalid).toHaveBeenCalledOnce();expect(s.snapshotKernelTimings()!.restored).toBe(true);await s.dispose();
 });
 it('aborted module import cannot initialize a scorer',async()=>{
  const f=fixture(),c=new AbortController();f.options.loadOrt.mockImplementation(async()=>{c.abort();return f.ort;});await expect(createJsepScorerLoader(f.options)(assets,c.signal,()=>{})).rejects.toThrow();expect(f.load).not.toHaveBeenCalled();
 });
 it('disposes a late returned scorer after cancellation',async()=>{
  const f=fixture(),c=new AbortController();f.load.mockImplementation(async()=>{c.abort();return f.scorer;});await expect(createJsepScorerLoader(f.options)(assets,c.signal,()=>{})).rejects.toThrow();expect(f.scorer.dispose).toHaveBeenCalledOnce();
 });
 it('restores configuration even if disposal fails, without overwriting replacement paths',async()=>{
  const f=fixture(),s=await createJsepScorerLoader(f.options)(assets,new AbortController().signal,()=>{});const replacement={wasm:'other'};f.ort.env.wasm.wasmPaths=replacement;vi.mocked(f.scorer.dispose).mockRejectedValue(Error('dispose'));await expect(s.dispose()).rejects.toThrow();expect(f.ort.env.wasm.wasmPaths).toBe(replacement);expect(f.ort.env.webgpu.profiling.mode).toBe('off');
 });
 it('uses mocked installed default providers and tokenizer without any model execution',async()=>{
  const f=fixture();f.load.mockImplementation(async(_a,o)=>{expect(await o.loadTokenizer!({},{})).toHaveProperty('encode');return f.scorer;});
  const s=await createJsepScorerLoader({url:f.options.url,loadScorer:f.load as typeof loadDeviceScorer})(assets,new AbortController().signal,()=>{});await s.dispose();
 });
 it('rejects malformed runtime configuration before scorer initialization',async()=>{
  const f=fixture();await expect(createJsepScorerLoader({...f.options,loadOrt:async()=>null})(assets,new AbortController().signal,()=>{})).rejects.toThrow('JSEP candidate unavailable');expect(f.load).not.toHaveBeenCalled();
 });
 it('retains default validated loader failure before any model session for invalid assets',async()=>{
  const f=fixture();await expect(createJsepScorerLoader({url:f.options.url,loadOrt:f.options.loadOrt})(assets,new AbortController().signal,()=>{})).rejects.toThrow('JSEP candidate unavailable');expect(f.ort.env.webgpu.profiling.mode).toBe('off');
 });
 it('sanitizes setup failure even if late-scorer disposal also fails',async()=>{
  const f=fixture(),c=new AbortController();f.load.mockImplementation(async()=>{c.abort();return f.scorer;});vi.mocked(f.scorer.dispose).mockRejectedValue(Error('private cleanup'));await expect(createJsepScorerLoader(f.options)(assets,c.signal,()=>{})).rejects.toThrow('JSEP candidate unavailable');expect(f.ort.env.webgpu.profiling.mode).toBe('off');
 });
 it('leaves profiling untouched by default for the latency comparison arm',async()=>{
  const f=fixture(),previous=f.ort.env.webgpu.profiling,s=await createJsepScorerLoader({...f.options,profileKernels:undefined})(assets,new AbortController().signal,()=>{});expect(s.instrumented).toBe(false);expect(s.snapshotKernelTimings()).toBeNull();expect(f.ort.env.webgpu.profiling).toBe(previous);await s.dispose();
 });
 it('rejects malformed profiling configuration before runtime imports',()=>{
  const f=fixture();expect(()=>createJsepScorerLoader({...f.options,profileKernels:'yes' as unknown as boolean})).toThrow();expect(f.options.loadOrt).not.toHaveBeenCalled();
 });
 it('cannot mislabel existing active instrumentation as an uninstrumented run',async()=>{
  const f=fixture();f.ort.env.webgpu.profiling.mode='default';await expect(createJsepScorerLoader({...f.options,profileKernels:false})(assets,new AbortController().signal,()=>{})).rejects.toThrow();expect(f.load).not.toHaveBeenCalled();
  f.ort.env.webgpu.profiling.mode='off';Object.assign(f.ort.env.webgpu,{profilingMode:'default'});await expect(createJsepScorerLoader(f.options)(assets,new AbortController().signal,()=>{})).rejects.toThrow();
 });
 it('captures the declared profiling arm before asynchronous work',async()=>{
  const f=fixture(),loader=createJsepScorerLoader(f.options);f.options.profileKernels=false;const s=await loader(assets,new AbortController().signal,()=>{});expect(s.instrumented).toBe(true);await s.dispose();
 });
});
