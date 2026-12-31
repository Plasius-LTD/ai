/** Operator-only instrumentation. Importing this module does not enable profiling. */
import { PORTABLE_RUNTIME } from './portable-profile.mjs';
const object = (value: unknown): value is Record<string, unknown> => !!value && typeof value === 'object' && !Array.isArray(value);
interface Kernel { kernelType: string; count: number; durationMsSum: number }

/** Configure before the operator loads an isolated ORT session; close after disposal.
 * Timestamp callbacks may arrive asynchronously. Aggregates never certify completeness
 * or end-to-end latency and never contain names, tensor metadata or request content.
 */
export function collectDeviceKernelTimings(ort: unknown) {
  if (!object(ort) || !object(ort.env) || !object(ort.env.versions)
    || ort.env.versions.web !== PORTABLE_RUNTIME.version || !object(ort.env.webgpu)) {
    throw Error('profiling unavailable');
  }
  const gpu = ort.env.webgpu, previous = gpu.profiling, had = Object.hasOwn(gpu, 'profiling');
  if (object(previous) && previous.mode === 'default' || gpu.profilingMode === 'default') throw Error('profiling already active');
  let closed = false, restored: boolean | null = null, accepted = 0, invalid = 0, dropped = 0, seen = 0, durationMsSum = 0;
  const kernels = new Map<string, Kernel>();
  const owned = { mode: 'default', ondata(value: unknown) {
    if (closed) return;
    if (++seen > 100000) { dropped++; return; }
    try {
      if (!object(value) || value.version !== 1 || typeof value.kernelType !== 'string'
        || !/^[A-Za-z][A-Za-z0-9_]{0,127}$/.test(value.kernelType)
        || typeof value.startTime !== 'number' || typeof value.endTime !== 'number'
        || !Number.isSafeInteger(value.startTime) || !Number.isSafeInteger(value.endTime)
        || value.startTime < 0 || value.endTime < value.startTime) { invalid++; return; }
      const name = value.kernelType;
      if (!kernels.has(name) && kernels.size >= 128) { dropped++; return; }
      const duration = (value.endTime - value.startTime) / 1e6;
      const kernel = kernels.get(name) ?? { kernelType: name, count: 0, durationMsSum: 0 };
      kernel.count++; kernel.durationMsSum += duration; kernels.set(name, kernel);
      accepted++; durationMsSum += duration;
    } catch { invalid++; }
  } };
  gpu.profiling = owned;
  return {
    snapshot: () => ({ status: closed ? 'closed' as const : 'collecting' as const,
      restored, complete: null, qualified: false as const, accepted, invalid, dropped, durationMsSum,
      kernelTypes: [...kernels.values()].map(kernel => ({ ...kernel })) }),
    close() {
      if (closed) return;
      closed = true; restored = gpu.profiling === owned;
      if (restored) { if (had) gpu.profiling = previous; else delete gpu.profiling; }
    },
  };
}
