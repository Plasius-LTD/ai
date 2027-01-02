# TDR0048: Direct native packed affine operator diagnostic

Task100 / Story site2614 / Feature2606 / Epic2602. All actor flags off.
The retained JSEP packed projection and embedding diagnostics failed while
dense negative controls passed. The native ORT packed operators passed those
same small fixtures, but the full native model score drift still exceeded
1e-4. Do not attribute the native full-model drift to the unrelated JSEP
operator mismatch.

A separate research-only native WebGPU operator uses the original unsigned
four-bit words in row-major order, least-significant nibble first, 64-column
affine scale and bias, and separate float32 input. It directly gathers the
selected embedding rows or applies a dot product without dense materialization,
ORT/JSEP kernels, CPU fallback, precision substitution or contribution from a
language model. Use the existing synthetic small and representative projection
and repeated-index embedding fixtures; verify archived graph/fixture identities,
check an independent byte-nibble arithmetic oracle against the archived
reference, and compare actual physical native GPU readback at the unchanged
1e-4 absolute tolerance. Dense and packed native/JSEP prior receipts are
separate controls, not evidence that the new operator fixes full-score drift.

Declare bounded dimensions/input/output/storage/operations and reject malformed
or nonfinite data. Never truncate. Do not allow failed GPU creation/readback to
fall back to CPU. The caller attests physical GPU (no software adapter), controls
network and releases its owned browser/device. Measure setup/upload and
dispatch/copy/readback separately, including cold setup, and retain actual failures.
These are host operator elapsed timings, not model or production latency or GPU
timestamps. No weights, original exporters, default loader, service worker or
runtime profile changes; no model evaluation or frozen-probe access. No hidden
warmup, retry, training or score cache. Confidence remains null, qualification
false; 90%/250ms/1e-4 and accuracy checks remain unchanged.

CPU lifecycle doubles and structural tests are not GPU arithmetic evidence.
Source CI/external coverage precede separate bounded GPU dispatch.
