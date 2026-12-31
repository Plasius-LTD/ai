import { describe, expect, it } from 'vitest';
import { collectDeviceKernelTimings } from '../experiments/semantic-intent/device/profiling.js';

function fixture(previous: unknown = { mode: 'off' }) {
  return { env: { versions: { web: '1.31.1' }, webgpu: { profiling: previous, profilingMode: 'off' } } };
}
const event = { version: 1, kernelType: 'MatMulNBits', startTime: 10, endTime: 2000010,
  kernelName: 'private name', programName: 'private program', inputsMetadata: [{ private: 'tensor' }] };
function emit(ort: ReturnType<typeof fixture>, value: unknown = event) {
  (ort.env.webgpu.profiling as { ondata(value: unknown): void }).ondata(value);
}
describe('explicit offline kernel timing', () => {
  it('validates installed runtime and profiling support without loading a model', () => {
    for (const ort of [null, {}, {env:{}}, {env:{versions:{web:'old'},webgpu:{}}}, {env:{versions:{web:'1.31.1'}}}]) {
      expect(() => collectDeviceKernelTimings(ort)).toThrow('profiling unavailable');
    }
  });
  it('rejects another active collector or legacy profiler', () => {
    const ort = fixture({mode:'default'});
    expect(() => collectDeviceKernelTimings(ort)).toThrow();
    ort.env.webgpu.profiling = {mode:'off'}; ort.env.webgpu.profilingMode = 'default';
    expect(() => collectDeviceKernelTimings(ort)).toThrow();
  });
  it('aggregates only kernel types and nanosecond durations, with unknown completeness', () => {
    const ort = fixture(), previous = ort.env.webgpu.profiling;
    const p = collectDeviceKernelTimings(ort);
    emit(ort); emit(ort); emit(ort,{...event,kernelType:'Softmax'});
    expect(p.snapshot()).toEqual({status:'collecting',restored:null,complete:null,qualified:false,
      accepted:3,invalid:0,dropped:0,durationMsSum:6,kernelTypes:[{kernelType:'MatMulNBits',count:2,durationMsSum:4},{kernelType:'Softmax',count:1,durationMsSum:2}]});
    expect(JSON.stringify(p.snapshot())).not.toMatch(/private|tensor|inputsMetadata|programName/);
    p.snapshot().kernelTypes[0]!.count=999;
    expect(p.snapshot().kernelTypes[0]!.count).toBe(2);
    const callback=(ort.env.webgpu.profiling as {ondata(v:unknown):void}).ondata;
    p.close(); p.close(); callback(event);
    expect(ort.env.webgpu.profiling).toBe(previous);
    expect(p.snapshot()).toMatchObject({status:'closed',restored:true,accepted:3});
  });
  it('reports zero events without inventing zero-cost or complete coverage', () => {
    const p=collectDeviceKernelTimings(fixture());
    expect(p.snapshot()).toMatchObject({accepted:0,complete:null,qualified:false});p.close();
  });
  it('rejects malformed or unsafe events without throwing into the backend', () => {
    const ort=fixture(),p=collectDeviceKernelTimings(ort);
    for (const value of [null,[],{}, {...event,version:2},{...event,kernelType:'private name'},
      {...event,kernelType:1},{...event,startTime:-1},{...event,startTime:NaN},
      {...event,endTime:Infinity},{...event,endTime:0},{...event,endTime:1.5},
      {...event,endTime:Number.MAX_SAFE_INTEGER+1},new Proxy({}, {get(){throw Error('private');}})]) {
      expect(()=>emit(ort,value)).not.toThrow();
    }
    expect(p.snapshot()).toMatchObject({accepted:0,invalid:13});p.close();
  });
  it('caps kernel categories', () => {
    const ort=fixture(),p=collectDeviceKernelTimings(ort);
    for(let i=0;i<129;i++)emit(ort,{...event,kernelType:'Kernel'+i});
    emit(ort);
    expect(p.snapshot()).toMatchObject({accepted:128,dropped:2});p.close();
  });
  it('caps event processing and ignores excess callbacks', () => {
    const ort=fixture(),p=collectDeviceKernelTimings(ort);
    for(let i=0;i<100001;i++)emit(ort);
    expect(p.snapshot()).toMatchObject({accepted:100000,dropped:1});p.close();
  });
  it('does not overwrite a replacement configuration during cleanup', () => {
    const ort=fixture(),p=collectDeviceKernelTimings(ort),replacement={mode:'off'};
    ort.env.webgpu.profiling=replacement;p.close();
    expect(ort.env.webgpu.profiling).toBe(replacement);expect(p.snapshot().restored).toBe(false);
  });
  it('restores absence as well as an existing undefined property', () => {
    const ort=fixture();delete (ort.env.webgpu as {profiling?:unknown}).profiling;
    const p=collectDeviceKernelTimings(ort);p.close();expect(Object.hasOwn(ort.env.webgpu,'profiling')).toBe(false);
    ort.env.webgpu.profiling=undefined;const q=collectDeviceKernelTimings(ort);q.close();
    expect(Object.hasOwn(ort.env.webgpu,'profiling')).toBe(true);expect(ort.env.webgpu.profiling).toBeUndefined();
  });
});
