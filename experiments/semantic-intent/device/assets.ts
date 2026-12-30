/** Experimental browser asset integrity tooling. Readiness does not qualify a model. */
export interface DeviceRuntimeIdentity { readonly id: string; readonly version: string; readonly protocol: string }
export interface DeviceAssetFile { readonly name: string; readonly bytes: number; readonly sha256: string; readonly kind: 'graph' | 'weights' | 'tokenizer' | 'profile' }
export interface DeviceAssetChunk { readonly name: string; readonly file: string; readonly offset: number; readonly bytes: number; readonly sha256: string }
export interface DeviceAssetManifest { readonly version: 1; readonly modelId: string; readonly revision: string; readonly runtime: DeviceRuntimeIdentity; readonly totalBytes: number; readonly files: readonly DeviceAssetFile[]; readonly chunks: readonly DeviceAssetChunk[] }
/** Both values must come from the application's trusted release metadata, not a downloaded manifest. */
export interface DeviceAssetTrust { readonly sha256: string; readonly runtime: DeviceRuntimeIdentity }
/** put/publish replace one entry atomically. Implementations must preserve byte snapshots. No multi-entry transaction is assumed. */
export interface DeviceAssetStorage {
  get(key: string, signal: AbortSignal): Promise<Uint8Array | null>;
  put(key: string, bytes: Uint8Array, signal: AbortSignal): Promise<void>;
  delete(key: string, signal: AbortSignal): Promise<void>;
  publish(key: string, signal: AbortSignal): Promise<void>;
  isPublished(key: string, signal: AbortSignal): Promise<boolean>;
}
export interface DeviceAssetsReady { readonly status: 'ready'; readonly manifest: DeviceAssetManifest; readonly manifestSha256: string; readFile(name: string): Promise<Uint8Array> }
export interface DeviceAssetCacheOptions { readonly storage: DeviceAssetStorage; readonly signal?: AbortSignal; readonly timeoutMs?: number }
export interface DeviceAssetDownloadOptions extends DeviceAssetCacheOptions { readonly fetch: typeof fetch; readonly baseUrl: string; readonly onProgress?: (progress: { verifiedBytes: number; totalBytes: number }) => void }
export const DEVICE_ASSET_LIMITS = Object.freeze({ manifestBytes: 1024 * 1024, files: 32, chunks: 4096, chunkBytes: 16 * 1024 * 1024, totalBytes: 4 * 1024 ** 3 });
const digestPattern = /^[a-f0-9]{64}$/;
const namePattern = /^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$/;
function fail(reason: string): never { throw new Error(`device-assets:${reason}`); }
function record(value: unknown, keys: readonly string[]): Record<string, unknown> {
  if (!value || typeof value !== 'object' || Array.isArray(value) || Object.keys(value).length !== keys.length || keys.some(k => !Object.hasOwn(value, k))) fail('manifest-shape');
  return value as Record<string, unknown>;
}
function text(value: unknown): asserts value is string { if (typeof value !== 'string' || !namePattern.test(value)) fail('manifest-name'); }
function digest(value: unknown): asserts value is string { if (typeof value !== 'string' || !digestPattern.test(value)) fail('manifest-digest'); }
function size(value: unknown, max: number, zero = false): asserts value is number { if (!Number.isSafeInteger(value) || (value as number) < (zero ? 0 : 1) || (value as number) > max) fail('manifest-size'); }
async function sha(bytes: Uint8Array): Promise<string> {
  // Copy into an owned ArrayBuffer: WebCrypto never receives a mutable caller buffer.
  return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', new Uint8Array(bytes).buffer)), b => b.toString(16).padStart(2, '0')).join('');
}
export async function validateDeviceAssetManifest(input: Uint8Array | string, trust: DeviceAssetTrust): Promise<{ manifest: DeviceAssetManifest; manifestSha256: string }> {
  if ((typeof input === 'string' ? input.length : input.byteLength) > DEVICE_ASSET_LIMITS.manifestBytes) fail('manifest-size');
  const bytes = typeof input === 'string' ? new TextEncoder().encode(input) : new Uint8Array(input);
  if (!bytes.length || bytes.length > DEVICE_ASSET_LIMITS.manifestBytes) fail('manifest-size');
  // Snapshot trust before the first asynchronous boundary.
  const expected = trust.sha256; const runtime = { ...trust.runtime }; digest(expected);
  if (await sha(bytes) !== expected) fail('manifest-integrity');
  let parsed: unknown;
  try { parsed = JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(bytes)); } catch { fail('manifest-json'); }
  const m = record(parsed, ['version', 'modelId', 'revision', 'runtime', 'totalBytes', 'files', 'chunks']);
  if (m.version !== 1) fail('manifest-version'); text(m.modelId); text(m.revision);
  const r = record(m.runtime, ['id', 'version', 'protocol']);
  for (const key of ['id', 'version', 'protocol'] as const) { text(r[key]); if (r[key] !== runtime[key]) fail('runtime-incompatible'); }
  size(m.totalBytes, DEVICE_ASSET_LIMITS.totalBytes);
  if (!Array.isArray(m.files) || !m.files.length || m.files.length > DEVICE_ASSET_LIMITS.files || !Array.isArray(m.chunks) || !m.chunks.length || m.chunks.length > DEVICE_ASSET_LIMITS.chunks) fail('manifest-count');
  const names = new Set<string>(); const files = new Map<string, DeviceAssetFile>(); let total = 0;
  for (const value of m.files) {
    const f = record(value, ['name', 'bytes', 'sha256', 'kind']); text(f.name); size(f.bytes, DEVICE_ASSET_LIMITS.totalBytes); digest(f.sha256);
    if (!['graph', 'weights', 'tokenizer', 'profile'].includes(f.kind as string) || files.has(f.name)) fail('manifest-file');
    total += f.bytes; files.set(f.name, Object.freeze(f) as unknown as DeviceAssetFile);
  }
  if (total !== m.totalBytes) fail('manifest-total');
  const ends = new Map<string, number>();
  for (const value of m.chunks) {
    const c = record(value, ['name', 'file', 'offset', 'bytes', 'sha256']); text(c.name); text(c.file); digest(c.sha256); size(c.offset, DEVICE_ASSET_LIMITS.totalBytes, true); size(c.bytes, DEVICE_ASSET_LIMITS.chunkBytes);
    if (names.has(c.name) || !files.has(c.file) || c.offset !== (ends.get(c.file) ?? 0) || c.offset + c.bytes > files.get(c.file)!.bytes) fail('manifest-coverage');
    names.add(c.name); ends.set(c.file, c.offset + c.bytes); Object.freeze(c);
  }
  for (const [name, file] of files) if (ends.get(name) !== file.bytes) fail('manifest-coverage');
  Object.freeze(m.runtime); Object.freeze(m.files); Object.freeze(m.chunks); Object.freeze(m);
  return { manifest: m as unknown as DeviceAssetManifest, manifestSha256: expected };
}
async function waitForSignal<T>(signal: AbortSignal, work: () => Promise<T>): Promise<T> {
  signal.throwIfAborted(); let rejectAbort: () => void = () => {};
  const aborted = new Promise<never>((_resolve, reject) => { rejectAbort = () => reject(signal.reason); signal.addEventListener('abort', rejectAbort, { once: true }); });
  try { const value = await Promise.race([work(), aborted]); signal.throwIfAborted(); return value; } finally { signal.removeEventListener('abort', rejectAbort); }
}
function scope(options: DeviceAssetCacheOptions) {
  const timeoutMs = options.timeoutMs ?? 300_000;
  if (!Number.isSafeInteger(timeoutMs) || timeoutMs <= 0 || timeoutMs > 3_600_000) fail('timeout-policy');
  const controller = new AbortController(); const parent = options.signal;
  const abort = () => controller.abort(new Error('device-assets:cancelled'));
  if (parent?.aborted) abort(); else parent?.addEventListener('abort', abort, { once: true });
  const timer = setTimeout(() => controller.abort(new Error('device-assets:timeout')), timeoutMs);
  const signal = controller.signal; const deadline = performance.now() + timeoutMs;
  const check = () => { if (performance.now() >= deadline) controller.abort(new Error('device-assets:timeout')); signal.throwIfAborted(); };
  return { signal, close() { clearTimeout(timer); parent?.removeEventListener('abort', abort); }, async run<T>(work: () => Promise<T>) { check(); const result = await waitForSignal(signal, work); check(); return result; } };
}
const chunkKey = (hash: string, name: string) => `${hash}/chunk/${name}`;
const completeKey = (hash: string) => `${hash}/complete`;
async function valid(bytes: Uint8Array | null, expected: { bytes: number; sha256: string }): Promise<boolean> { return bytes !== null && bytes.length === expected.bytes && await sha(bytes) === expected.sha256; }
async function fileBytes(manifest: DeviceAssetManifest, hash: string, name: string, storage: DeviceAssetStorage, work: ReturnType<typeof scope>): Promise<Uint8Array> {
  const file = manifest.files.find(f => f.name === name); if (!file) fail('unknown-file');
  const output = new Uint8Array(file.bytes);
  for (const c of manifest.chunks.filter(c => c.file === name)) {
    const bytes = await work.run(() => storage.get(chunkKey(hash, c.name), work.signal));
    if (!await work.run(() => valid(bytes, c))) fail('cache-integrity'); output.set(bytes!, c.offset);
  }
  if (!await work.run(() => valid(output, file))) fail('file-integrity'); return output;
}
function ready(manifest: DeviceAssetManifest, hash: string, options: DeviceAssetCacheOptions): DeviceAssetsReady {
  return Object.freeze({ status: 'ready' as const, manifest, manifestSha256: hash, async readFile(name: string) {
    const work = scope(options);
    try { if (!await work.run(() => options.storage.isPublished(completeKey(hash), work.signal))) fail('cache-incomplete'); return await fileBytes(manifest, hash, name, options.storage, work); } finally { work.close(); }
  } });
}
export async function inspectDeviceAssets(input: Uint8Array | string, trust: DeviceAssetTrust, options: DeviceAssetCacheOptions): Promise<DeviceAssetsReady | null> {
  const work = scope(options);
  try {
    const { manifest, manifestSha256: hash } = await work.run(() => validateDeviceAssetManifest(input, trust));
    if (!await work.run(() => options.storage.isPublished(completeKey(hash), work.signal))) return null;
    for (const file of manifest.files) {
      try { await fileBytes(manifest, hash, file.name, options.storage, work); } catch (error) { work.signal.throwIfAborted(); if (error instanceof Error && /(?:cache|file)-integrity/.test(error.message)) return null; throw error; }
    }
    return ready(manifest, hash, options);
  } finally { work.close(); }
}
async function download(response: Response, bytes: number, work: Pick<ReturnType<typeof scope>, 'run'>): Promise<Uint8Array> {
  if (!response.ok || response.redirected || !response.body) fail('download-response');
  const length = response.headers.get('content-length'); if (length !== null && Number(length) !== bytes) { void response.body.cancel().catch(() => {}); fail('download-length'); }
  const reader = response.body.getReader(); const output = new Uint8Array(bytes); let offset = 0;
  try {
    while (true) { const part = await work.run(() => reader.read()); if (part.done) break; if (offset + part.value.length > bytes) fail('download-length'); output.set(part.value, offset); offset += part.value.length; }
    if (offset !== bytes) fail('download-length'); return output;
  } finally { void reader.cancel().catch(() => {}); reader.releaseLock(); }
}
export async function ensureDeviceAssets(input: Uint8Array | string, trust: DeviceAssetTrust, options: DeviceAssetDownloadOptions): Promise<DeviceAssetsReady> {
  const work = scope(options);
  try {
    const { manifest, manifestSha256: hash } = await work.run(() => validateDeviceAssetManifest(input, trust));
    const base = new URL(options.baseUrl); if (base.protocol !== 'https:' || base.username || base.password || base.search || base.hash || !base.pathname.endsWith('/')) fail('base-url');
    // The marker is a single atomic entry, never a transaction across chunk writes.
    await work.run(() => options.storage.delete(completeKey(hash), work.signal)); let verifiedBytes = 0;
    for (const c of manifest.chunks) {
      const key = chunkKey(hash, c.name); let bytes = await work.run(() => options.storage.get(key, work.signal));
      if (!await work.run(() => valid(bytes, c))) {
        await work.run(() => options.storage.delete(key, work.signal));
        const response = await work.run(() => options.fetch(new URL(c.name, base).href, { signal: work.signal, credentials: 'omit', redirect: 'error', cache: 'no-store', referrerPolicy: 'no-referrer' }));
        bytes = await download(response, c.bytes, work);
        if (!await work.run(() => valid(bytes, c))) fail('download-integrity');
        await work.run(() => options.storage.put(key, bytes!, work.signal));
      }
      verifiedBytes += c.bytes; options.onProgress?.({ verifiedBytes, totalBytes: manifest.totalBytes });
    }
    // Re-read stored data; a successful put or marker alone does not establish readiness.
    for (const f of manifest.files) await fileBytes(manifest, hash, f.name, options.storage, work);
    await work.run(() => options.storage.publish(completeKey(hash), work.signal));
    return ready(manifest, hash, options);
  } finally { work.close(); }
}
export async function deleteDeviceAssets(input: Uint8Array | string, trust: DeviceAssetTrust, options: DeviceAssetCacheOptions): Promise<void> {
  const work = scope(options);
  try { const { manifest, manifestSha256: hash } = await work.run(() => validateDeviceAssetManifest(input, trust)); await work.run(() => options.storage.delete(completeKey(hash), work.signal)); for (const c of manifest.chunks) await work.run(() => options.storage.delete(chunkKey(hash, c.name), work.signal)); } finally { work.close(); }
}
/** Cache API provides atomic replacement of individual entries only. Offline reopens reverify bytes. */
export function createBrowserDeviceAssetStorage(caches: CacheStorage, origin: string): DeviceAssetStorage {
  const base = new URL(origin); if (base.protocol !== 'https:' || base.username || base.password || base.search || base.hash) fail('cache-origin');
  const url = (key: string) => { if (!/^[a-f0-9]{64}\/(?:complete|chunk\/[A-Za-z0-9][A-Za-z0-9_.-]{0,127})$/.test(key)) fail('cache-key'); return new URL(`/__device_asset_cache_v1/${key}`, base.origin).href; };
  const open = () => caches.open('semantic-device-assets-v1');
  return {
    async get(key, signal) { signal.throwIfAborted(); const hit = await (await open()).match(url(key)); signal.throwIfAborted(); if (!hit) return null; const size = Number(hit.headers.get('content-length')); if (!Number.isSafeInteger(size) || size < 1 || size > DEVICE_ASSET_LIMITS.chunkBytes) fail('cache-entry-size'); return download(hit, size, { run: task => waitForSignal(signal, task) }); },
    async put(key, bytes, signal) { signal.throwIfAborted(); await (await open()).put(url(key), new Response(new Uint8Array(bytes).buffer, { headers: { 'content-length': String(bytes.length) } })); signal.throwIfAborted(); },
    async delete(key, signal) { signal.throwIfAborted(); await (await open()).delete(url(key)); signal.throwIfAborted(); },
    async publish(key, signal) { signal.throwIfAborted(); await (await open()).put(url(key), new Response('verified-v1')); signal.throwIfAborted(); },
    async isPublished(key, signal) { signal.throwIfAborted(); const hit = await (await open()).match(url(key)); signal.throwIfAborted(); return hit !== undefined; },
  };
}
