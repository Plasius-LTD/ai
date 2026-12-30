import { afterEach, describe, expect, it, vi } from 'vitest';
import { mountDevicePage, startDevicePage, type DevicePageController } from '../experiments/semantic-intent/device/page.js';
import { readFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
const {JSDOM}=createRequire(import.meta.url)('jsdom');
const dom=new JSDOM();
const document:Document=dom.window.document;
const html = await readFile(new URL('file://' + process.cwd() + '/experiments/semantic-intent/device/index.html'), 'utf8');
const cleanups: (()=>void)[] = [];
afterEach(()=>{cleanups.splice(0).forEach(fn=>fn());document.body.innerHTML='';vi.restoreAllMocks();});
function setup(overrides: Partial<DevicePageController> = {}) {
 document.documentElement.innerHTML=html.replace(/<!doctype html>/i,'');
 const controller: DevicePageController = {inspect:vi.fn(async()=>({totalBytes:1024,modelId:'synthetic',revision:'r1'})),prepare:vi.fn(async()=>({totalBytes:1024,modelId:'synthetic',revision:'r1'})),load:vi.fn(async()=>{}),request:vi.fn(async()=>({execution:'succeeded',semantic:'unverified',elapsedMs:251,confidence:null})),cancel:vi.fn(),history:vi.fn(async()=>[]),exportHistory:vi.fn(async()=>[]),exportAggregate:vi.fn(async()=>({total:0,qualified:false})),clearHistory:vi.fn(async()=>{}),summary:vi.fn(async()=>({total:0})),...overrides};
 const download=vi.fn();cleanups.push(mountDevicePage(document,controller,{download}));return{controller,download};
}
async function click(id:string){(document.getElementById(id) as HTMLButtonElement).click(); await vi.waitFor(()=>expect(document.getElementById('status')?.getAttribute('aria-busy')).toBe('false'));}
function value(id:string,text:string){(document.getElementById(id) as HTMLInputElement).value=text;}
function profile(){value('artifact-base','https://assets.example.test/model/');value('manifest-sha','a'.repeat(64));}
describe('local device diagnostic page',()=>{
 it('records posthoc user feedback separately without running inference again',async()=>{const feedback=vi.fn(async()=>({source:'user',assessment:'incorrect'}));const{controller}=setup({request:vi.fn(async()=>({requestId:'one',execution:'succeeded',semantic:'unverified',elapsedMs:12,confidence:null})),feedback});value('request-text','synthetic');value('packet','{}');await click('run');await click('review-incorrect');expect(feedback).toHaveBeenCalledWith('one','incorrect');expect(controller.request).toHaveBeenCalledTimes(1);expect(document.getElementById('semantic')?.textContent).toBe('unverified');expect(document.getElementById('feedback')?.textContent).toContain('User assessment: incorrect');});

 it('caches app/runtime only after explicit offline consent',async()=>{
  setup();const cacheApp=vi.fn(async()=>{});cleanups.push(mountDevicePage(document,setup().controller,{cacheApp}));expect(cacheApp).not.toHaveBeenCalled();await click('cache-app');expect(cacheApp).toHaveBeenCalledTimes(1);
 });
 it('clears the prior review target if the next request fails',async()=>{
  const feedback=vi.fn();const request=vi.fn().mockResolvedValueOnce({requestId:'first',execution:'succeeded',semantic:'unverified',elapsedMs:1}).mockRejectedValueOnce(Error('unavailable'));setup({request,feedback});await click('run');expect((document.getElementById('review-incorrect') as HTMLButtonElement).disabled).toBe(false);await click('run');expect((document.getElementById('review-incorrect') as HTMLButtonElement).disabled).toBe(true);await click('review-incorrect');expect(feedback).not.toHaveBeenCalled();
 });
 it('keeps focus outlines at least 3:1 against both page backgrounds',()=>{
  setup();const styles=Array.from(document.styleSheets[0]!.cssRules);const light=styles.find(rule=>rule.cssText.startsWith('body ')) as CSSStyleRule;const media=styles.find(rule=>rule.cssText.startsWith('@media')) as CSSMediaRule;const dark=Array.from(media.cssRules).find(rule=>rule.cssText.startsWith('body ')) as CSSStyleRule;
  const luminance=(hex:string)=>{const rgb=(hex.trim().startsWith('#')?hex.trim().slice(1).match(/../g)!.map(v=>parseInt(v,16)):hex.match(/[0-9]+/g)!.map(Number)).map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4);return .2126*rgb[0]!+.7152*rgb[1]!+.0722*rgb[2]!;};for(const rule of [light,dark]){const a=luminance(rule.style.getPropertyValue('--focus')),b=luminance(rule.style.background);expect((Math.max(a,b)+.05)/(Math.min(a,b)+.05)).toBeGreaterThanOrEqual(3);}
 });
 it('has accessible explicit consent controls and starts no download/inference',()=>{const{controller}=setup();expect(controller.inspect).not.toHaveBeenCalled();expect(controller.prepare).not.toHaveBeenCalled();expect(controller.load).not.toHaveBeenCalled();expect((document.getElementById('retain') as HTMLInputElement).checked).toBe(false);for(const id of ['artifact-base','manifest-sha','request-text','packet','gold','retain'])expect(document.querySelector(`label[for="${id}"]`)).not.toBeNull();});
 it('validates inputs before controller calls and shows download size before explicit load',async()=>{const{controller}=setup();await click('prepare');expect(controller.prepare).not.toHaveBeenCalled();profile();await click('prepare');expect(controller.prepare).not.toHaveBeenCalled();expect(document.getElementById('model-details')?.textContent).toContain('1,024');expect(controller.load).not.toHaveBeenCalled();await click('load');expect(controller.load).toHaveBeenCalledTimes(1);});
 it('keeps unknown accuracy and confidence separate from successful execution and deadline failure',async()=>{const{controller}=setup();value('request-text','private synthetic request');value('packet','{"context":"synthetic"}');await click('run');expect(controller.request).toHaveBeenCalledWith(expect.objectContaining({text:'private synthetic request',recordHistory:false}));expect(document.getElementById('execution')?.textContent).toContain('succeeded');expect(document.getElementById('semantic')?.textContent).toContain('unverified');expect(document.getElementById('confidence')?.textContent).toContain('unqualified');expect(document.getElementById('deadline')?.textContent).toContain('failed');});
 it('does not execute invalid JSON or accept gold as verified qualification',async()=>{const{controller}=setup();value('request-text','test');value('packet','{');await click('run');expect(controller.request).not.toHaveBeenCalled();value('packet','{}');value('gold','[1]');await click('run');expect(controller.request).not.toHaveBeenCalled();value('gold','{}');(document.getElementById('retain') as HTMLInputElement).checked=true;await click('run');expect(controller.request).toHaveBeenCalledWith(expect.objectContaining({recordHistory:true,expectedGoldFields:{}}));expect(document.body.textContent).toContain('User-supplied gold');});
 it('renders output as text, never HTML, and reports unavailable backend honestly',async()=>{setup({request:vi.fn(async()=>{throw Error('<img src=x onerror=evil()>');})});value('request-text','test');value('packet','{}');await click('run');expect(document.querySelector('img')).toBeNull();expect(document.getElementById('status')?.textContent).toContain('failed');});
 it('exports private and aggregate data only on separate explicit actions and deletes explicitly',async()=>{const{controller,download}=setup();await click('export-aggregate');expect(controller.exportHistory).not.toHaveBeenCalled();expect(download).toHaveBeenCalledWith('device-aggregate.json',expect.anything());await click('export-private');expect(controller.exportHistory).toHaveBeenCalledTimes(1);await click('clear');expect(controller.clearHistory).toHaveBeenCalledTimes(1);await click('cancel');expect(controller.cancel).toHaveBeenCalled();});
 it('supports startup failure, explicit count inspection and safe JSON downloads',async()=>{
  const{controller}=setup();await click('history');expect(controller.history).toHaveBeenCalledTimes(1);
  vi.stubGlobal('document',document);try{const cleanup=await startDevicePage(async()=>{throw Error('unavailable');});cleanup();expect(document.getElementById('status')?.textContent).toContain('unavailable');const done=await startDevicePage(()=>controller);done();}finally{vi.unstubAllGlobals();}
  expect(()=>mountDevicePage(new JSDOM().window.document,controller)).toThrow();
  const create=vi.spyOn(URL,'createObjectURL').mockReturnValue('blob:local');const revoke=vi.spyOn(URL,'revokeObjectURL').mockImplementation(()=>{});vi.spyOn(dom.window.HTMLAnchorElement.prototype,'click').mockImplementation(()=>{});
  cleanups.push(mountDevicePage(document,controller));vi.useFakeTimers();try{(document.getElementById('export-aggregate') as HTMLButtonElement).click();await vi.advanceTimersByTimeAsync(1001);expect(create).toHaveBeenCalled();expect(revoke).toHaveBeenCalled();}finally{vi.useRealTimers();}
 });
 it('does not register a service worker before consent and observes installation failure',async()=>{
  const{controller}=setup();const listeners=new Set<()=>void>();const worker={state:'installing',addEventListener:(_t:string,fn:()=>void)=>listeners.add(fn),removeEventListener:(_t:string,fn:()=>void)=>listeners.delete(fn)};const register=vi.fn(async()=>({installing:worker}));
  vi.stubGlobal('document',document);vi.stubGlobal('navigator',{serviceWorker:{register}});try{const cleanup=await startDevicePage(()=>controller);cleanups.push(cleanup);expect(register).not.toHaveBeenCalled();(document.getElementById('cache-app') as HTMLButtonElement).click();await vi.waitFor(()=>expect(register).toHaveBeenCalledTimes(1));worker.state='redundant';listeners.forEach(fn=>fn());await vi.waitFor(()=>expect(document.getElementById('status')?.getAttribute('aria-busy')).toBe('false'));expect(document.getElementById('status')?.textContent).toContain('failed');}finally{vi.unstubAllGlobals();}
 });
 it('ignores overlapping requests while leaving cancellation available',async()=>{
  let release:()=>void=()=>{};const{controller}=setup({request:vi.fn(()=>new Promise(resolve=>{release=()=>resolve({execution:'cancelled',semantic:'unverified',elapsedMs:null});}))});value('request-text','test');value('packet','{}');(document.getElementById('run') as HTMLButtonElement).click();(document.getElementById('run') as HTMLButtonElement).click();(document.getElementById('cancel') as HTMLButtonElement).click();expect(controller.request).toHaveBeenCalledTimes(1);expect(controller.cancel).toHaveBeenCalled();release();await vi.waitFor(()=>expect(document.getElementById('status')?.getAttribute('aria-busy')).toBe('false'));
 });
 it('invalidates download consent when the pinned release changes',async()=>{const{controller}=setup();profile();await click('prepare');value('manifest-sha','b'.repeat(64));document.getElementById('manifest-sha')!.dispatchEvent(new dom.window.Event('input'));expect((document.getElementById('load') as HTMLButtonElement).disabled).toBe(true);expect(controller.prepare).not.toHaveBeenCalled();});
 it('has no remote scripts, request-text URLs, analytics, or automatic service worker',()=>{expect(html).not.toMatch(/<script[^>]+src=["']https?:/);expect(html).not.toContain('serviceWorker');expect(html).not.toContain('localStorage');});
});

describe('static diagnostic tooling',()=>{
 it('builds self-contained local assets and serves only verified files with privacy headers',async()=>{
  const fs=await import('node:fs/promises');const os=await import('node:os');const path=await import('node:path');
  const directory=await fs.mkdtemp(path.join(os.tmpdir(),'device-page-'));cleanups.push(()=>{void fs.rm(directory,{recursive:true,force:true});});
  const source=path.join(directory,'source');const ort=path.join(directory,'ort');const output=path.join(directory,'output');await fs.mkdir(source);await fs.mkdir(ort);
  await fs.writeFile(path.join(source,'index.html'),'<html><style>body{color:black}</style><script type="module" src="./page.js"></script></html>');await fs.writeFile(path.join(source,'page.ts'),'export function startDevicePage(factory){return factory()}');await fs.writeFile(path.join(source,'extra.ts'),'export const value=1');await fs.writeFile(path.join(source,'controller.ts'),"export function createController(){return import('./extra.ts')}");await fs.writeFile(path.join(source,'worker.ts'),'self.onmessage=()=>{}');await fs.writeFile(path.join(ort,'ort-wasm-simd-threaded.asyncify.wasm'),new Uint8Array([0,97,115,109]));await fs.writeFile(path.join(ort,'ort-wasm-simd-threaded.asyncify.mjs'),'export const synthetic=true');
  const buildPath=process.cwd()+'/experiments/semantic-intent/device/build.mjs';const servePath=process.cwd()+'/experiments/semantic-intent/device/serve.mjs';
  const {buildDevice,buildDeviceOptions}=await import(/* @vite-ignore */buildPath);const {createDeviceServer,serveDevice}=await import(/* @vite-ignore */servePath);
  expect(buildDeviceOptions([])).toEqual({});expect(buildDeviceOptions(['--output-dir',output])).toEqual({outdir:output});for(const args of [['--bad'],['--output-dir'],['--output-dir','--bad'],['--output-dir',output,'extra']])expect(()=>buildDeviceOptions(args)).toThrow();
  const built=await buildDevice({sourceDirectory:source,ortDirectory:ort,outdir:output});expect(built.files['page.js']).toBeDefined();expect(built.files['worker.js']).toBeDefined();expect(built.files['ort-wasm-simd-threaded.asyncify.wasm']).toBeDefined();expect(built.files['ort-wasm-simd-threaded.asyncify.mjs']).toBeDefined();expect(Object.keys(built.files).some(name=>name.includes('.jsep.'))).toBe(false);
  await expect(buildDevice({sourceDirectory:source,ortDirectory:ort,outdir:output})).rejects.toThrow();
  const model=path.join(directory,'release');await fs.mkdir(model);const modelChunk=new Uint8Array([1,2,3,4]);const modelManifest=new TextEncoder().encode('{"version":1}');const cryptoNode=await import('node:crypto');const fingerprint=(value:Uint8Array)=>cryptoNode.createHash('sha256').update(value).digest('hex');
  await fs.writeFile(path.join(model,'chunk-000.bin'),modelChunk);await fs.writeFile(path.join(model,'manifest.json'),modelManifest);await fs.writeFile(path.join(model,'serverfiles.json'),JSON.stringify({version:1,files:{'manifest.json':{bytes:modelManifest.length,sha256:fingerprint(modelManifest)},'chunk-000.bin':{bytes:modelChunk.length,sha256:fingerprint(modelChunk)}}}));
  const server=await createDeviceServer({directory:output,modelDirectory:model});await new Promise<void>(resolve=>server.listen(0,'127.0.0.1',resolve));cleanups.push(()=>server.close());const port=server.address().port;const base=`http://127.0.0.1:${port}`;
  const response=await fetch(base+'/');expect(response.status).toBe(200);expect(response.headers.get('cache-control')).toBe('no-store');expect(response.headers.get('content-security-policy')).toContain("default-src 'none'");expect(response.headers.get('cross-origin-embedder-policy')).toBe('require-corp');
  expect((await fetch(base+'/missing')).status).toBe(404);expect((await fetch(base+'/.env')).status).toBe(404);expect((await fetch(base+'/%2e%2e/secret')).status).not.toBe(200);expect((await fetch(base+'/',{method:'POST',body:'private'})).status).toBe(405);
  expect((await fetch(base+'/model/chunk-000.bin')).status).toBe(200);expect((await fetch(base+'/model/manifest.json')).status).toBe(200);expect((await fetch(base+'/model/serverfiles.json')).status).toBe(404);expect((await fetch(base+'/model/not-listed.bin')).status).toBe(404);await fs.writeFile(path.join(model,'chunk-000.bin'),new Uint8Array([4,3,2,1]));expect((await fetch(base+'/model/chunk-000.bin')).status).toBe(503);
  const partial=await fetch(base+'/ort-wasm-simd-threaded.asyncify.wasm',{headers:{range:'bytes=0-1'}});expect(partial.status).toBe(206);expect((await partial.arrayBuffer()).byteLength).toBe(2);expect((await fetch(base+'/page.js',{headers:{range:'bytes=0-1,3-4'}})).status).toBe(416);
  await expect(createDeviceServer({directory:output,host:'0.0.0.0'})).rejects.toThrow();
  await expect(createDeviceServer({directory:output,certPath:'/not-used'})).rejects.toThrow();
  await expect(createDeviceServer({directory:output,certPath:path.join(directory,'missing'),keyPath:path.join(directory,'missing')})).rejects.toThrow();
  expect((await fetch(base+'/',{method:'HEAD'})).status).toBe(200);
  const http=await import('node:http');expect(await new Promise<number|undefined>((resolve,reject)=>{const request=http.request(base+'/',{headers:{host:'attacker.example'}},response=>{response.resume();resolve(response.statusCode);});request.on('error',reject);request.end();})).toBe(403);
  for(const range of ['bytes=999999999-','bytes=2-1','bytes=0-999999999'])expect((await fetch(base+'/page.js',{headers:{range}})).status).toBe(416);
  expect((await fetch(base+'/ort-wasm-simd-threaded.asyncify.wasm',{headers:{range:'bytes=1-'}})).status).toBe(206);
  for(const args of [['--bad'],['--port'],['--port','0'],['--port','65536']])await expect(serveDevice(args)).rejects.toThrow();
  const probe=await createDeviceServer({directory:output});await new Promise<void>(resolve=>probe.listen(0,'127.0.0.1',resolve));const freePort=probe.address().port;await new Promise<void>(resolve=>probe.close(resolve));
  const launched=await serveDevice(['--directory',output,'--host','127.0.0.1','--port',String(freePort)]);cleanups.push(()=>launched.close());expect(launched.listening).toBe(true);
  await fs.appendFile(path.join(output,'page.js'),'corrupt');expect((await fetch(base+'/page.js')).status).toBe(503);
  const bad=path.join(directory,'bad');await fs.mkdir(bad);await fs.writeFile(path.join(bad,'static-manifest.json'),'{}');await expect(createDeviceServer({directory:bad})).rejects.toThrow();
  await fs.writeFile(path.join(bad,'static-manifest.json'),JSON.stringify({version:1,files:{'index.html':{bytes:1,sha256:'x'}},styleHashes:[]}));await expect(createDeviceServer({directory:bad})).rejects.toThrow();
  const empty=path.join(directory,'empty');await fs.mkdir(empty);await expect(buildDevice({sourceDirectory:source,ortDirectory:empty,outdir:path.join(directory,'failed-build')})).rejects.toThrow();
  await expect(fs.stat(path.join(directory,'failed-build'))).rejects.toThrow();
 });
});

describe('offline static cache boundaries',()=>{
 it('installs only pinned same-origin static files and leaves private/model requests alone',async()=>{
  const {installDeviceStaticWorker}=await import('../experiments/semantic-intent/device/service-worker.js');
  const source=new TextEncoder().encode('synthetic app');const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',source)),v=>v.toString(16).padStart(2,'0')).join('');
  const listeners=new Map<string,(event:unknown)=>void>();const entries=new Map<string,Response>();const removed:string[]=[];
  const cache={put:async(key:string,value:Response)=>{entries.set(key,value);},match:async(key:string)=>entries.get(key)?.clone()};
  const scope={location:{origin:'https://local.test'},caches:{open:async()=>cache,keys:async()=>['device-static-v1-old','semantic-device-assets-v1','unrelated'],delete:async(name:string)=>{removed.push(name);return true;}},fetch:vi.fn(async()=>new Response(source)),addEventListener:(type:string,handler:(event:unknown)=>void)=>listeners.set(type,handler)};
  installDeviceStaticWorker(scope as unknown as Parameters<typeof installDeviceStaticWorker>[0],{cacheName:'device-static-v1-current',assets:[{path:'index.html',bytes:source.length,sha256:hash}]});
  let work=Promise.resolve();listeners.get('install')!({waitUntil:(p:Promise<void>)=>{work=p;}});await work;expect(entries.size).toBe(1);
  listeners.get('activate')!({waitUntil:(p:Promise<void>)=>{work=p;}});await work;expect(removed).toEqual(['device-static-v1-old']);
  const respond=vi.fn();listeners.get('fetch')!({request:new Request('https://remote.test/model.bin'),respondWith:respond});listeners.get('fetch')!({request:new Request('https://local.test/private',{method:'POST',body:'private'}),respondWith:respond});expect(respond).not.toHaveBeenCalled();
  listeners.get('fetch')!({request:new Request('https://local.test/'),respondWith:respond});expect(await (await respond.mock.calls[0][0]).text()).toBe('synthetic app');
  entries.clear();listeners.get('fetch')!({request:new Request('https://local.test/'),respondWith:respond});expect((await respond.mock.calls[1][0]).status).toBe(503);
 });
 it('bounds a stalled static install and never caches a partial release',async()=>{
  const {installDeviceStaticWorker}=await import('../experiments/semantic-intent/device/service-worker.js');const handlers=new Map<string,(event:unknown)=>void>();const remove=vi.fn(async()=>true);const fetcher=vi.fn(()=>new Promise<Response>(()=>{}));
  const scope={location:{origin:'https://local.test'},caches:{open:async()=>({put:vi.fn()}),delete:remove},fetch:fetcher,addEventListener:(name:string,handler:(event:unknown)=>void)=>handlers.set(name,handler)};
  installDeviceStaticWorker(scope as unknown as Parameters<typeof installDeviceStaticWorker>[0],{cacheName:'device-static-v1-stalled',assets:[{path:'index.html',bytes:1,sha256:'a'.repeat(64)}]});vi.useFakeTimers();try{let work=Promise.resolve();handlers.get('install')!({waitUntil:(p:Promise<void>)=>{work=p;}});const rejection=expect(work).rejects.toThrow(/incomplete/);await vi.advanceTimersByTimeAsync(240_001);await rejection;expect(remove).toHaveBeenCalledWith('device-static-v1-stalled');}finally{vi.useRealTimers();}
 });
 it('refuses invalid or interrupted installs rather than declaring offline readiness',async()=>{
  const {installDeviceStaticWorker}=await import('../experiments/semantic-intent/device/service-worker.js');const handlers=new Map<string,(event:unknown)=>void>();const remove=vi.fn(async()=>true);const put=vi.fn();
  const scope={location:{origin:'https://local.test'},caches:{open:async()=>({put}),delete:remove},fetch:vi.fn(async()=>new Response('corrupt')),addEventListener:(name:string,handler:(event:unknown)=>void)=>handlers.set(name,handler)};
  const config={cacheName:'device-static-v1-test',assets:[{path:'index.html',bytes:7,sha256:'a'.repeat(64)}]};
  installDeviceStaticWorker(scope as unknown as Parameters<typeof installDeviceStaticWorker>[0],config);let work=Promise.resolve();handlers.get('install')!({waitUntil:(p:Promise<void>)=>{work=p;}});await expect(work).rejects.toThrow();expect(remove).toHaveBeenCalledWith(config.cacheName);expect(put).not.toHaveBeenCalled();
  expect(()=>installDeviceStaticWorker(scope as unknown as Parameters<typeof installDeviceStaticWorker>[0],{...config,cacheName:'unrelated'})).toThrow();expect(()=>installDeviceStaticWorker(scope as unknown as Parameters<typeof installDeviceStaticWorker>[0],{...config,assets:[{...config.assets[0],path:'../private'}]})).toThrow();
 });
});
describe('diagnostic UI admission and offline lifecycle guards',()=>{
 it('preserves a typed request while filling only the missing synthetic packet',()=>{const{controller}=setup();cleanups.pop()!();value('packet','{}');value('request-text','my synthetic phrasing');cleanups.push(mountDevicePage(document,controller));expect((document.getElementById('request-text') as HTMLTextAreaElement).value).toBe('my synthetic phrasing');});
 it('rejects invalid release, changed consent and overlong request payloads before execution',async()=>{
  const{controller}=setup();await click('cache-app');expect(document.getElementById('status')?.textContent).toContain('failed');profile();await click('prepare');value('manifest-sha','b'.repeat(64));await click('load');expect(controller.prepare).not.toHaveBeenCalled();
  for(const text of ['', 'x'.repeat(8193)]){value('request-text',text);await click('run');}value('request-text','synthetic');value('packet','x'.repeat(1024*1024+1));await click('run');value('packet','{}');value('gold','x'.repeat(131073));await click('run');expect(controller.request).not.toHaveBeenCalled();
 });
 it('labels reported semantics as self-assessed and absent terminal values as unavailable',async()=>{
  const request=vi.fn().mockResolvedValueOnce({execution:'succeeded',semantic:'correct',elapsedMs:1,requestId:'one'}).mockResolvedValueOnce({});setup({request});await click('run');expect(document.getElementById('semantic')?.textContent).toContain('self-assessed correct');await click('run');expect(document.getElementById('execution')?.textContent).toBe('unavailable');expect(document.getElementById('semantic')?.textContent).toBe('unverified');expect(document.getElementById('deadline')?.textContent).toBe('not measured');
 });
 it('rejects programmatic load/review events without a current consent or request',async()=>{const feedback=vi.fn();const{controller}=setup({feedback});for(const id of ['load','review-correct']){document.getElementById(id)!.dispatchEvent(new dom.window.Event('click'));await vi.waitFor(()=>expect(document.getElementById('status')?.getAttribute('aria-busy')).toBe('false'));}expect(controller.load).not.toHaveBeenCalled();expect(feedback).not.toHaveBeenCalled();});
 async function startup(registration:unknown){const{controller}=setup();cleanups.pop()!();vi.stubGlobal('document',document);vi.stubGlobal('navigator',{serviceWorker:{register:vi.fn(async()=>registration)}});cleanups.push(await startDevicePage(()=>controller));}
 function fakeWorker(state:string){const listeners=new Set<()=>void>();return {state,listeners,addEventListener:(_type:string,fn:()=>void)=>listeners.add(fn),removeEventListener:(_type:string,fn:()=>void)=>listeners.delete(fn)};}
 it('recognises an already active offline app and rejects a missing installation',async()=>{try{await startup({active:{},installing:null,waiting:null});await click('cache-app');expect(document.getElementById('status')?.textContent).toContain('App/runtime cached');cleanups.splice(0).forEach(fn=>fn());await startup({active:null,installing:null,waiting:null});await click('cache-app');expect(document.getElementById('status')?.textContent).toContain('failed');}finally{vi.unstubAllGlobals();}});
 it('recognises installed/waiting workers and observes activation without an automatic registration',async()=>{
  try{for(const registration of [{installing:fakeWorker('installed')},{waiting:fakeWorker('activated')}]){cleanups.splice(0).forEach(fn=>fn());await startup(registration);await click('cache-app');expect(document.getElementById('status')?.textContent).toContain('App/runtime cached');}
  cleanups.splice(0).forEach(fn=>fn());const worker=fakeWorker('installing');await startup({installing:worker});(document.getElementById('cache-app') as HTMLButtonElement).click();await vi.waitFor(()=>expect(worker.listeners.size).toBe(1));worker.state='activated';worker.listeners.forEach(fn=>fn());await vi.waitFor(()=>expect(document.getElementById('status')?.getAttribute('aria-busy')).toBe('false'));expect(worker.listeners.size).toBe(0);
  }finally{vi.unstubAllGlobals();}
 });
 it('bounds stalled offline installation and rejects browsers without service workers',async()=>{
  try{const worker=fakeWorker('installing');await startup({installing:worker});vi.useFakeTimers();(document.getElementById('cache-app') as HTMLButtonElement).click();await vi.advanceTimersByTimeAsync(245001);expect(worker.listeners.size).toBe(0);expect(document.getElementById('status')?.textContent).toContain('failed');vi.useRealTimers();
  cleanups.splice(0).forEach(fn=>fn());const{controller}=setup();cleanups.pop()!();vi.stubGlobal('navigator',{});cleanups.push(await startDevicePage(()=>controller));await click('cache-app');expect(document.getElementById('status')?.textContent).toContain('failed');
  }finally{vi.useRealTimers();vi.unstubAllGlobals();}
 });
 it('does not throw secondary errors if startup cannot find a diagnostic status element',async()=>{vi.stubGlobal('document',new JSDOM().window.document);try{const cleanup=await startDevicePage(()=>{throw Error('startup');});cleanup();}finally{vi.unstubAllGlobals();}});
});
