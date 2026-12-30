import { describe, expect, it, vi } from 'vitest';
import { validateDeviceAssetManifest, ensureDeviceAssets, inspectDeviceAssets, deleteDeviceAssets, createBrowserDeviceAssetStorage, type DeviceAssetStorage } from '../experiments/semantic-intent/device/assets.js';
const runtime = { id: 'webgpu-factor', version: '1', protocol: 'semantic-factor-v1' };
const bytes = new TextEncoder().encode('public synthetic chunk');
async function sha(value: Uint8Array) { return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', new Uint8Array(value).buffer)), b => b.toString(16).padStart(2, '0')).join(''); }
async function fixture() {
  const manifest = { version: 1, modelId: 'test-model', revision: 'r1', runtime, totalBytes: bytes.length * 2, files: [{name:'graph.onnx',bytes:bytes.length,sha256:await sha(bytes),kind:'graph'},{name:'weights.bin',bytes:bytes.length,sha256:await sha(bytes),kind:'weights'}], chunks: [{ name: 'weights-0.bin', file:'graph.onnx',offset:0, sha256: await sha(bytes), bytes: bytes.length }, { name: 'weights-1.bin', file:'weights.bin',offset:0, sha256: await sha(bytes), bytes: bytes.length }] };
  const json = JSON.stringify(manifest);
  return { manifest, json, trust: { sha256: await sha(new TextEncoder().encode(json)), runtime } };
}
function memory() {
  const chunks = new Map<string, Uint8Array>(); const markers = new Set<string>();
  const storage: DeviceAssetStorage = {
    async get(key) { return chunks.get(key)?.slice() ?? null; },
    async put(key, value) { chunks.set(key, value.slice()); },
    async delete(key) { chunks.delete(key); markers.delete(key); },
    async publish(key) { markers.add(key); },
    async isPublished(key) { return markers.has(key); },
  };
  return { storage, chunks, markers };
}
function options(storage: DeviceAssetStorage, fetcher: typeof fetch = vi.fn(async () => new Response(bytes))) { return { storage, fetch: fetcher, baseUrl: 'https://assets.example.test/models/' }; }
describe('verified browser device assets', () => {
  it('pins manifest bytes and runtime before any IO', async () => {
    const f = await fixture(); const m = memory(); const io = options(m.storage);
    await expect(validateDeviceAssetManifest(f.json, f.trust)).resolves.toMatchObject({ manifest: f.manifest });
    await expect(ensureDeviceAssets(f.json + ' ', f.trust, io)).rejects.toThrow(/manifest/);
    await expect(ensureDeviceAssets(f.json, { ...f.trust, runtime: { ...runtime, version: '2' } }, io)).rejects.toThrow(/runtime/);
    expect(io.fetch).not.toHaveBeenCalled();
  });
  it.each(['../bad.bin', 'a/b', 'a?secret', 'a%2fbin', 'a\\b', '.', ''])('rejects unsafe asset name %s', async name => {
    const f = await fixture(); f.manifest.chunks[0].name = name;
    const json = JSON.stringify(f.manifest); await expect(validateDeviceAssetManifest(json, { ...f.trust, sha256: await sha(new TextEncoder().encode(json)) })).rejects.toThrow();
  });
  it('rejects malformed, duplicate, oversized and inconsistent manifests', async () => {
    const f = await fixture();
    for (const mutate of [ (m: typeof f.manifest) => { m.version = 2; }, m => { m.totalBytes++; }, m => { m.chunks[0].bytes = 0; }, m => { m.chunks[0].sha256 = 'x'; }, m => { m.chunks[1].name = m.chunks[0].name; }, m => { Object.assign(m, { extra: true }); }, m => { m.chunks[0].bytes = 2 ** 30; }, m => { m.chunks = []; }, m => { m.chunks[0].offset = 1; }, m => { m.chunks[0].file = 'missing.bin'; }, m => { m.files[0].sha256 = '0'.repeat(64); m.files[0].bytes++; } ] as ((m: typeof f.manifest) => void)[]) {
      const manifest = structuredClone(f.manifest); mutate(manifest); const json = JSON.stringify(manifest);
      await expect(validateDeviceAssetManifest(json, { ...f.trust, sha256: await sha(new TextEncoder().encode(json)) })).rejects.toThrow();
    }
    await expect(validateDeviceAssetManifest('{', f.trust)).rejects.toThrow();
  });
  it('publishes only complete verified chunks and resumes without refetching verified chunks', async () => {
    const f = await fixture(); const m = memory(); let calls = 0;
    const fetcher = vi.fn(async () => { if (++calls === 2) throw new Error('offline'); return new Response(bytes); });
    await expect(ensureDeviceAssets(f.json, f.trust, options(m.storage, fetcher))).rejects.toThrow();
    expect(m.markers.size).toBe(0); expect(m.chunks.size).toBe(1);
    const io = options(m.storage); const progress = vi.fn(); const ready = await ensureDeviceAssets(f.json, f.trust, { ...io, onProgress: progress });
    expect(io.fetch).toHaveBeenCalledTimes(1); expect(ready.status).toBe('ready'); expect(await ready.readFile('graph.onnx')).toEqual(bytes); await expect(ready.readFile('missing')).rejects.toThrow(); expect(progress).toHaveBeenLastCalledWith({ verifiedBytes: f.manifest.totalBytes, totalBytes: f.manifest.totalBytes });
    expect(await inspectDeviceAssets(f.json, f.trust, { storage: m.storage })).not.toBeNull();
    const cached = options(m.storage); await ensureDeviceAssets(f.json, f.trust, cached); expect(cached.fetch).not.toHaveBeenCalled();
    await deleteDeviceAssets(f.json, f.trust, { storage: m.storage }); expect(m.chunks.size).toBe(0); expect(m.markers.size).toBe(0);
  });
  it('does not trust a completion marker after corruption or eviction', async () => {
    const f = await fixture(); const m = memory(); await ensureDeviceAssets(f.json, f.trust, options(m.storage));
    const key = [...m.chunks.keys()][0]; m.chunks.set(key, new Uint8Array(bytes.length));
    expect(await inspectDeviceAssets(f.json, f.trust, { storage: m.storage })).toBeNull();
    const io = options(m.storage); await ensureDeviceAssets(f.json, f.trust, io); expect(io.fetch).toHaveBeenCalledTimes(1);
    m.chunks.delete(key); expect(await inspectDeviceAssets(f.json, f.trust, { storage: m.storage })).toBeNull();
  });
  it('rejects HTTP errors, bad bytes, oversized stream, redirects and quota failures without publishing', async () => {
    const f = await fixture();
    for (const response of [new Response(bytes, { status: 404 }), new Response(new Uint8Array(bytes.length)), new Response(new Uint8Array(bytes.length + 1)), new Response(bytes, { headers: { 'content-length': '999999' } })]) {
      const m = memory(); await expect(ensureDeviceAssets(f.json, f.trust, options(m.storage, vi.fn(async () => response)))).rejects.toThrow(); expect(m.markers.size).toBe(0);
    }
    const m = memory(); m.storage.put = async () => { throw new Error('quota'); };
    await expect(ensureDeviceAssets(f.json, f.trust, options(m.storage))).rejects.toThrow('quota'); expect(m.markers.size).toBe(0);
  });
  it('bounds stalled IO and cancellation; refuses unsafe base URLs', async () => {
    const f = await fixture(); const m = memory(); const io = options(m.storage);
    const controller = new AbortController(); controller.abort();
    await expect(ensureDeviceAssets(f.json, f.trust, { ...io, signal: controller.signal })).rejects.toThrow(); expect(io.fetch).not.toHaveBeenCalled();
    await expect(ensureDeviceAssets(f.json, f.trust, { ...io, timeoutMs: 5, fetch: () => new Promise(() => {}) })).rejects.toThrow();
    await expect(ensureDeviceAssets(f.json, f.trust, { ...io, timeoutMs: 0 })).rejects.toThrow();
    for (const baseUrl of ['http://assets.test/', 'https://user:pass@assets.test/', 'https://assets.test/?key=secret']) await expect(ensureDeviceAssets(f.json, f.trust, { ...io, baseUrl })).rejects.toThrow();
    expect(m.markers.size).toBe(0);
  });
  it('does not commit when cancellation occurs after a verified chunk is stored', async () => {
    const f = await fixture(); const m = memory(); const c = new AbortController(); const put = m.storage.put;
    m.storage.put = async (...args) => { await put(...args); c.abort(); };
    await expect(ensureDeviceAssets(f.json, f.trust, { ...options(m.storage), signal: c.signal })).rejects.toThrow(); expect(m.markers.size).toBe(0);
  });
  it('checks full logical-file digest in addition to independently valid chunks', async () => {
    const f = await fixture(); f.manifest.files[0].sha256 = '0'.repeat(64); const json = JSON.stringify(f.manifest);
    const m = memory(); await expect(ensureDeviceAssets(new TextEncoder().encode(json), { ...f.trust, sha256: await sha(new TextEncoder().encode(json)) }, options(m.storage))).rejects.toThrow(/file-integrity/); expect(m.markers.size).toBe(0);
  });
  it('bounds corrupt browser cache entry lengths before allocation', async () => {
    const cache = { match: async () => new Response('x', {headers:{'content-length':'4294967295'}}) };
    const storage = createBrowserDeviceAssetStorage({open:async()=>cache} as unknown as CacheStorage, 'https://local.example/');
    await expect(storage.get('a'.repeat(64)+'/chunk/x', new AbortController().signal)).rejects.toThrow(/cache-entry-size/);
  });
  it('enforces elapsed deadline even when synchronous callbacks delay timer delivery', async () => {
    const f = await fixture(); const m = memory();
    let now=0; const clock=vi.spyOn(performance,'now').mockImplementation(()=>now);
    try { await expect(ensureDeviceAssets(f.json, f.trust, {...options(m.storage), timeoutMs:300_000, onProgress:()=>{now=400_000;}})).rejects.toThrow(/timeout/); } finally {clock.mockRestore();}
    expect(m.markers.size).toBe(0);
  });
  it('isolates revisions by the trusted manifest digest', async () => {
    const f = await fixture(); const m = memory(); await ensureDeviceAssets(f.json, f.trust, options(m.storage));
    f.manifest.revision = 'r2'; const json = JSON.stringify(f.manifest); const trust = { ...f.trust, sha256: await sha(new TextEncoder().encode(json)) };
    expect(await inspectDeviceAssets(json, trust, { storage: m.storage })).toBeNull(); const io = options(m.storage); await ensureDeviceAssets(json, trust, io); expect(io.fetch).toHaveBeenCalledTimes(2);
  });
  it('uses atomic CacheStorage entries and explicit eviction with browser primitives', async () => {
    const entries = new Map<string, Response>();
    const cache = { match: vi.fn(async (key: string) => entries.get(key)?.clone()), put: vi.fn(async (key: string, value: Response) => { entries.set(key, value.clone()); }), delete: vi.fn(async (key: string) => entries.delete(key)) };
    const storage = createBrowserDeviceAssetStorage({ open: async () => cache } as unknown as CacheStorage, 'https://local.example/');
    const f = await fixture(); await ensureDeviceAssets(f.json, f.trust, options(storage)); expect(await inspectDeviceAssets(f.json, f.trust, { storage })).not.toBeNull();
    await deleteDeviceAssets(f.json, f.trust, { storage }); expect(entries.size).toBe(0);
  });
});

describe('asset boundary guards',()=>{
 it('rejects empty/oversized manifests and non-file kinds/duplicate files/incomplete coverage',async()=>{
  const f=await fixture();for(const input of ['',new Uint8Array(1024*1024+1),'x'.repeat(1024*1024+1)])await expect(validateDeviceAssetManifest(input,f.trust)).rejects.toThrow(/manifest-size/);
  for(const alter of [(m:typeof f.manifest)=>{m.files[0].kind='not-a-file';},m=>{m.files[1].name=m.files[0].name;},m=>{m.chunks[0].bytes--;}] as ((m:typeof f.manifest)=>void)[]){const m=structuredClone(f.manifest);alter(m);const json=JSON.stringify(m);await expect(validateDeviceAssetManifest(json,{...f.trust,sha256:await sha(new TextEncoder().encode(json))})).rejects.toThrow();}
 });
 it('invalidates existing ready handles after marker eviction, and propagates storage errors',async()=>{
  const f=await fixture();const m=memory();const ready=await ensureDeviceAssets(f.json,f.trust,options(m.storage));m.markers.clear();await expect(ready.readFile('graph.onnx')).rejects.toThrow('cache-incomplete');
  await ensureDeviceAssets(f.json,f.trust,options(m.storage));m.storage.get=async()=>{throw Error('storage-unavailable');};await expect(inspectDeviceAssets(f.json,f.trust,{storage:m.storage})).rejects.toThrow('storage-unavailable');
 });
 it('rejects a truncated response and dishonest redirects, not just HTTP status failures',async()=>{
  const f=await fixture();const redirected=new Response(bytes);Object.defineProperty(redirected,'redirected',{value:true});
  for(const response of [new Response(bytes.slice(0,-1)),redirected,new Response(null)]){const m=memory();await expect(ensureDeviceAssets(f.json,f.trust,options(m.storage,vi.fn(async()=>response)))).rejects.toThrow();expect(m.markers.size).toBe(0);}
 });
 it('refuses unsafe cache origins/keys before accessing the cache',async()=>{
  const open=vi.fn();for(const origin of ['http://local.test','https://user:pw@local.test/','https://local.test/?x','https://local.test/#x'])expect(()=>createBrowserDeviceAssetStorage({open} as unknown as CacheStorage,origin)).toThrow('cache-origin');
  const storage=createBrowserDeviceAssetStorage({open:async()=>({match:vi.fn(),put:vi.fn(),delete:vi.fn()})} as unknown as CacheStorage,'https://local.test');await expect(storage.get('../private',new AbortController().signal)).rejects.toThrow('cache-key');
 });
});
