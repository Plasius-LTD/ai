# TDR0049: Native affine GPU buffer carrier diagnostic

Task100 / Story site2614 / Feature2606 / Epic2602. All actor flags off.
The direct packed operator's real physical synthetic results were recorded
separately at the exact source tested (TDR0048). The installed ORT1.31.1
public API supports wrapping an existing GPU buffer as a float32 tensor and
using the same explicitly supplied GPU device, not arbitrary WebGPU custom-op
registration in the existing portable model. The current retained scorer
profile/release manifest requires the unchanged five input tensors and
model files. The full embedding matrix (151936x896) is about136 million
elements, outside the bounded operator diagnostic. Do not weaken bounds,
change those defaults or claim full-model integration.

Test a separate opt-in bounded carrier: native direct packed operator
submission leases its storage output (no intermediate readback); public ORT
Tensor.fromGpuBuffer wraps the actual same-device buffer for a single existing
continuation graph. Reject different device/runtime or invalid input/output
shape, CPU tensor fallback, nonfinite or incomplete final output. Await the
actual continuation settlement and owned queue completion before destroying
any scratch/output buffer even on abort or failure; release borrowed tensor
and final output. Host retains session/device authority. Preserve both
independent source operators and use the already admitted fixed embedding
output shape [3,128] and archived small dense projection input [3,128]. Compose
the independent byte-wise embedding reference with exact archived dense weights
for an independent [3,16] oracle. Compare a conventional native ORT
GPU-buffer two-stage control with direct WGSL→native ORT, no intermediate CPU
readback, final complete values and unchanged absolute1e-4 tolerance. Include
device/setup, submission, continuation/readback and cleanup host times, not
GPU timestamps or claimed whole-model latency.

No changed model assets, new weights, private bank, model or training forwards,
default profile, feature flag, activation, publication or provider call.
Source tests/CI/external patch before actual bounded native diagnostic. A full
scorer splice would require a new separate reviewed profile/manifest,
full geometry resource admission and independent exact score qualification;
this bounded carrier is only a prerequisite and remains unqualified.
