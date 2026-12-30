import {it,expect,vi} from 'vitest';
import {IDBFactory} from 'fake-indexeddb';
import {createBrowserJournal} from '../experiments/semantic-intent/device/persistence.js';
import {createController} from '../experiments/semantic-intent/device/controller.js';
it('requires preparation/loading and keeps unknown truth unverified with null confidence',async()=>{
 const calls:string[]=[];const c=createController({invoke:async(method)=>{calls.push(method);if(method==='prepare')return{totalBytes:10,modelId:'best',revision:'v1'};if(method==='score')return{selected:{mode:'wait'},backend:'webgpu',actualForwards:1};return{};},terminate:()=>{},now:()=>1});
 expect((await c.request({text:'wait',packet:{},recordHistory:false})).execution).toBe('unavailable');
 await c.prepare({artifactBaseUrl:'https://example.invalid/',manifestSha256:'a'.repeat(64)});await c.load();
 const r=await c.request({text:'wait',packet:{},recordHistory:false});expect(r.execution).toBe('succeeded');expect(r.semantic).toBe('unverified');expect(r.confidence).toBeNull();expect(r.qualified).toBe(false);expect(calls).toEqual(['prepare','load','score']);
});
it('records user supplied expected answers separately and does not accept forged score output',async()=>{
 const c=createController({invoke:async method=>method==='prepare'?{totalBytes:10,modelId:'best',revision:'v1'}:method==='score'?{selected:{mode:'wait'},backend:'webgpu',actualForwards:1}:{},terminate:()=>{},now:()=>1});
 await c.prepare({artifactBaseUrl:'https://x.invalid/',manifestSha256:'a'.repeat(64)});await c.load();
 const r=await c.request({text:'wait',packet:{},expectedGoldFields:{mode:'act'},recordHistory:false});expect(r.semantic).toBe('incorrect');expect((await c.summary()).userIncorrect).toBe(1);expect((await c.summary()).incorrect).toBe(0);
});
it('bounds full request time, cancels worker and invalidates readiness',async()=>{
 let killed=0;const c=createController({invoke:async method=>method==='prepare'?{totalBytes:1,modelId:'best',revision:'v1'}:method==='score'?new Promise(()=>{}):{},terminate:()=>{killed++;},now:()=>1});
 await c.prepare({artifactBaseUrl:'https://x.invalid/',manifestSha256:'a'.repeat(64)});await c.load();const r=await c.request({text:'test',packet:{},recordHistory:false});expect(r.execution).toBe('failed');expect(r.deadline).toBe('late');expect(killed).toBe(1);expect((await c.request({text:'x',packet:{},recordHistory:false})).execution).toBe('unavailable');
});
it('inspects metadata without invoking download and keeps load gated',async()=>{
 const calls:string[]=[];const c=createController({invoke:async method=>{calls.push(method);return{totalBytes:100,modelId:'best',revision:'v1'};}});expect((await c.inspect({artifactBaseUrl:'https://x.invalid/',manifestSha256:'a'.repeat(64)})).totalBytes).toBe(100);expect(calls).toEqual(['inspect']);await expect(c.load()).rejects.toThrow('ASSETS_NOT_VERIFIED');expect((await c.exportAggregate()).inspectSucceeded).toBe(1);
});
it('rejects bad releases and transport failures; never marks a failed load ready',async()=>{
 const c=createController({invoke:async method=>{if(method==='prepare')return{totalBytes:1,modelId:'best',revision:'v1'};throw Error('secret provider detail');}});
 await expect(c.inspect({artifactBaseUrl:'http://x.invalid/',manifestSha256:'a'.repeat(64)})).rejects.toThrow('INSPECT_FAILED');
 await expect(c.prepare({artifactBaseUrl:'https://x.invalid/',manifestSha256:'invalid'})).rejects.toThrow('PREPARE_FAILED');
 await c.prepare({artifactBaseUrl:'https://x.invalid/',manifestSha256:'a'.repeat(64)});await expect(c.load()).rejects.toThrow('LOAD_FAILED');expect((await c.summary()).loadFailed).toBe(1);
});
it('cancels an accepted request and records one cancelled outcome',async()=>{
 const c=createController({journal:()=>createBrowserJournal(new IDBFactory()),invoke:async method=>method==='prepare'?{totalBytes:1,modelId:'best',revision:'v1'}:method==='score'?new Promise(()=>{}):{}});await c.prepare({artifactBaseUrl:'https://x.invalid/',manifestSha256:'a'.repeat(64)});await c.load();const pending=c.request({text:'wait',packet:{},recordHistory:false});c.cancel();const result=await pending;expect(result.execution).toBe('cancelled');expect((await c.summary()).cancelled).toBe(1);await c.clearHistory();expect((await c.summary()).total).toBe(0);
});
it('rejects malformed output, broken request inputs and concurrent requests',async()=>{
 const c=createController({invoke:async method=>method==='prepare'?{totalBytes:1,modelId:'best',revision:'v1'}:method==='score'?{selected:{mode:'act'},backend:'server',actualForwards:1}:{}});await c.prepare({artifactBaseUrl:'https://x.invalid/',manifestSha256:'a'.repeat(64)});await c.load();const pending=c.request({text:'go',packet:{},recordHistory:false});await expect(c.request({text:'go',packet:{},recordHistory:false})).rejects.toThrow('REQUEST_BUSY');expect((await pending).execution).toBe('failed');
 await c.load();expect((await c.request({text:'',packet:{},recordHistory:false})).execution).toBe('failed');
});
it('uses a real worker boundary contract, correlates replies and terminates invalidated workers',async()=>{
 let mode='ok',progress=0,terminated=0;
 class FakeWorker {
  onmessage?: (event:{data:unknown})=>void; onerror?:()=>void;
  postMessage(m:{id:string;method:string}){queueMicrotask(()=>{
   if(mode==='error'){this.onerror?.();return;}if(mode==='fatal'){this.onmessage?.({data:{type:'invalidated'}});return;}
   this.onmessage?.({data:{type:'progress',verifiedBytes:1,totalBytes:2}});this.onmessage?.({data:{id:'stale',ok:true}});
   this.onmessage?.({data:{id:m.id,ok:true,value:m.method==='prepare'||m.method==='inspect'?{totalBytes:1,modelId:'best',revision:'v1'}:m.method==='score'?{selected:{mode:'wait'},backend:'webgpu',actualForwards:1}:{}}});
  });}
  terminate(){terminated++;}
 }
 vi.stubGlobal('Worker',FakeWorker);
 try {
  const c=createController({onProgress:()=>{progress++;},journal:()=>createBrowserJournal(new IDBFactory())});
  await c.inspect({artifactBaseUrl:'https://x.invalid/',manifestSha256:'a'.repeat(64)});await c.prepare({artifactBaseUrl:'https://x.invalid/',manifestSha256:'a'.repeat(64)});await c.load();
  const r=await c.request({text:'wait',packet:{},recordHistory:true});expect(r.execution).toBe('succeeded');expect(progress).toBeGreaterThan(0);await new Promise(resolve=>setTimeout(resolve,20));expect((await c.history())[0].request.text).toBe('wait');expect((await c.exportHistory()).length).toBe(1);
  mode='fatal';expect((await c.request({text:'test',packet:{},recordHistory:false})).execution).toBe('failed');expect(terminated).toBeGreaterThan(0);
  mode='error';await expect(c.prepare({artifactBaseUrl:'https://x.invalid/',manifestSha256:'a'.repeat(64)})).rejects.toThrow('PREPARE_FAILED');
 } finally {vi.unstubAllGlobals();}
});
it('checks deadline again after result assembly and before returning a proposal',async()=>{
 const times=[0,0,249,251];const c=createController({now:()=>times.shift()??251,invoke:async method=>method==='prepare'?{totalBytes:1,modelId:'best',revision:'v1'}:method==='score'?{selected:{mode:'wait'},backend:'webgpu',actualForwards:1}:{}});
 await c.prepare({artifactBaseUrl:'https://x.invalid/',manifestSha256:'a'.repeat(64)});await c.load();const result=await c.request({text:'wait',packet:{},recordHistory:false});expect(result.elapsedMs).toBeGreaterThanOrEqual(250);expect(result.deadline).toBe('late');expect((await c.summary()).late).toBe(1);
});
it('accepts posthoc user review without rerunning inference or treating it as fixture accuracy',async()=>{
 let forwards=0;const c=createController({invoke:async method=>method==='prepare'?{totalBytes:1,modelId:'best',revision:'v1'}:method==='score'?(forwards++,{selected:{mode:'wait'},backend:'webgpu',actualForwards:1}):{}});
 await c.prepare({artifactBaseUrl:'https://x.invalid/',manifestSha256:'a'.repeat(64)});await c.load();const result=await c.request({text:'wait',packet:{},recordHistory:false});await c.feedback(result.requestId,'incorrect');const metrics=await c.summary();expect(metrics.userFeedbackIncorrect).toBe(1);expect(metrics.incorrect).toBe(0);expect(metrics.unverified).toBe(1);expect(forwards).toBe(1);await c.feedback(result.requestId,'unverified');expect((await c.summary()).userFeedbackIncorrect).toBe(0);await expect(c.feedback('unknown','correct')).rejects.toThrow('INVALID_FEEDBACK');
});

it('retains an opted-in unavailable request without claiming a model forward',async()=>{
 const c=createController({journal:()=>createBrowserJournal(new IDBFactory()),invoke:async()=>{throw Error('must not execute');}});
 const result=await c.request({text:'synthetic unavailable request',packet:{known:'synthetic'},recordHistory:true});expect(result.execution).toBe('unavailable');expect((await c.summary()).unavailable).toBe(1);
 await vi.waitFor(async()=>expect((await c.history())[0]?.outcome.execution).toBe('unavailable'));const row=(await c.history())[0];expect(row.request.text).toBe('synthetic unavailable request');expect(row.result).not.toHaveProperty('backend');
});
it('snapshots the admitted original request before asynchronous history writes',async()=>{
 let scored:unknown;const c=createController({journal:()=>createBrowserJournal(new IDBFactory()),invoke:async(method,input)=>{if(method==='prepare')return{totalBytes:1,modelId:'best',revision:'v1'};if(method==='score'){scored=input;return{selected:{mode:'wait'},backend:'webgpu',actualForwards:1};}return{};}});
 await c.prepare({artifactBaseUrl:'https://x.invalid/',manifestSha256:'a'.repeat(64)});await c.load();const input={text:'original synthetic request',packet:{known:'original'},recordHistory:true};const pending=c.request(input);input.text='mutated';input.packet.known='mutated';expect((await pending).execution).toBe('succeeded');expect(scored).toMatchObject({text:'original synthetic request',packet:{known:'original'}});await vi.waitFor(async()=>expect((await c.history())[0]?.request.text).toBe('original synthetic request'));
});
