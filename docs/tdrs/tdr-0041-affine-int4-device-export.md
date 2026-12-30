# TDR0041: Affine INT4 device scorer candidate

Task ai#100; Feature site#2606 / Story site#2614 / Epic site#2602. Inherit
harmony.actor.services.enabled; all actor flags OFF. User authorizes compact
export near293MB and numerical parity, accuracy and full250ms latency tests.
90%complete-binding confidence and all existing accuracy checks stay unchanged.

Preserve original datasets/checkpoint and F32 exports. Retain original packed
MLX4bit base plus separate unquantized LoRA/head instead of merging/requantizing
adapters. Reuse portable-v2 graph structure and standard installed ORT WebGPU
MatMulNBits/GatherBlockQuantized. For original W=q*s+b, default matrix kernel
zero8 requires explicit group-sum correction b+8*s. Embedding kernel uses zero0
and requires gathered bias correction per64-column block. Never silently round
MLX's generally fractional effective zero point. Keep every learned adapter
contribution scale20 and all base/checkpoint tensors accounted for.

A version3 profile declares affine-int4-unmerged precision, original scope
4096tokens/256queries and exact position geometry. GPU-only execution, no hidden
warmup, CPU/server/provider fallback or automatic promotion. Keep artifacts and
raw user histories private; immutable exports/receipts and manifest identities.
Tests precede code: allnibble positions, affinebias, LoRA orientation, tensor
bounds, custom operator graph/schema, complete consumption and oldprofile
rejection. Source/CI/unchanged patchcoverage gate before actual model tests.

Numerical score/field parity, accuracy and end-to-end latency are separate tests;
late requests remain failures and calibration remains unknown. Use frozen
comparison data without training/tuning on held-out tests. Record cold versus
cached setup, first request, every failure and scope. Physical phones, offline
use, memory, thermal/battery and rendering contention need distinct evidence.
2GB transfers are technically possible but transfer success alone establishes
neither mobile practicality nor a successful inference. A compact file similarly
does not establish a250ms or accuracy pass.

For numerical diagnostics, existing protocol.score may observe late completion
and return scores with timedOut=true. Preserve that distinction: such results
are deadline failures, never dispatchable or counted as full-path latency passes.
The ordinary device controller retains hard250ms cancellation. Record cold and
subsequent samples explicitly; no hidden warmup or post-test tuning.
