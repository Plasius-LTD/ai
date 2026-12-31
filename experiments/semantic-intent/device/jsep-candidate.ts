/** Isolated operator-only candidate. No runtime/session work on import or creation. */
import { loadDeviceScorer, type DeviceOrt, type DeviceTokenizer } from './onnx-backend.js';
import { collectDeviceKernelTimings } from './profiling.js';
import { PORTABLE_RUNTIME } from './portable-profile.mjs';
interface Options {
  url: string;
  profileKernels?: boolean;
  loadOrt?: () => Promise<unknown>;
  loadTokenizer?: (json: unknown, config: unknown) => Promise<DeviceTokenizer>;
  loadScorer?: typeof loadDeviceScorer;
}
function record(value: unknown): Record<string, unknown> {
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw Error('JSEP configuration unavailable');
  return value as Record<string, unknown>;
}
function configure(ort: unknown, address: string) {
  const url = new URL(address);
  if (url.protocol !== 'https:' || url.username || url.password || url.search || url.hash) throw Error('JSEP configuration unavailable');
  const env = record(record(ort).env), gpu = record(env.webgpu), wasm = record(env.wasm);
  if (record(env.versions).web !== PORTABLE_RUNTIME.version) throw Error('JSEP runtime version differs');
  if (gpu.device !== undefined) throw Error('JSEP runtime already initialized');
  if (gpu.profiling !== undefined && record(gpu.profiling).mode === 'default' || gpu.profilingMode === 'default') throw Error('JSEP profiling already active');
  const previous = wasm.wasmPaths, had = Object.hasOwn(wasm, 'wasmPaths');
  const paths = { wasm: new URL('./ort-wasm-simd-threaded.jsep.wasm', url).href, mjs: new URL('./ort-wasm-simd-threaded.jsep.mjs', url).href };
  wasm.wasmPaths = paths;
  return () => { if (wasm.wasmPaths === paths) { if (had) wasm.wasmPaths = previous; else delete wasm.wasmPaths; } };
}
async function tokenizer(json: unknown, config: unknown) {
  const { Tokenizer } = await import('@huggingface/tokenizers');
  return new Tokenizer(json as ConstructorParameters<typeof Tokenizer>[0], config as ConstructorParameters<typeof Tokenizer>[1]);
}
/** Plug into the existing private qualification handler in a NEW browser context.
 * Implementation + exact static/runtime asset hashes must accompany every result.
 */
export function createJsepScorerLoader(options: Options) {
  if (options.profileKernels !== undefined && typeof options.profileKernels !== 'boolean') throw Error('JSEP candidate unavailable');
  const instrumented = options.profileKernels === true;
  return async (assets: Parameters<typeof loadDeviceScorer>[0], signal: AbortSignal, onInvalidate: () => void) => {
    let restore: (() => void) | undefined, profiling: ReturnType<typeof collectDeviceKernelTimings> | undefined;
    let scorer: Awaited<ReturnType<typeof loadDeviceScorer>> | undefined;
    const cleanup = () => { profiling?.close(); restore?.(); };
    try {
      const ort = await (options.loadOrt ?? (() => import('onnxruntime-web/all')))(); signal.throwIfAborted();
      restore = configure(ort, options.url);
      if (instrumented) profiling = collectDeviceKernelTimings(ort);
      scorer = await (options.loadScorer ?? loadDeviceScorer)(assets, {
        signal, onInvalidate: () => { cleanup(); onInvalidate(); }, loadOrt: async () => ort as DeviceOrt,
        loadTokenizer: options.loadTokenizer ?? tokenizer,
      });
      signal.throwIfAborted();
      let closed = false;
      return { ...scorer, runtimeImplementation: 'ort-jsep-webgpu' as const, instrumented, snapshotKernelTimings: () => profiling?.snapshot() ?? null,
        async dispose() { if (closed) return; closed = true; try { await scorer!.dispose(); } finally { cleanup(); } },
      };
    } catch {
      try { await scorer?.dispose(); } catch { /* setup remains unavailable */ }
      cleanup(); throw Error('JSEP candidate unavailable');
    }
  };
}
