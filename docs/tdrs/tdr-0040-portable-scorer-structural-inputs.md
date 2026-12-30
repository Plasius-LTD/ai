# TDR0040: Portable scorer structural inputs

30 December2026. Isolated candidate implemented; numerical/device qualification pending. Task ai#99, blocking ai#97;
Feature site#2606 / Story site#2614 / Epic site#2602. Inherit
`harmony.actor.services.enabled`; all actor flags remain off. ADR0014/ADR0020
research and independent-qualification boundaries remain in force.

The first faithful F32 export downloads, verifies, resumes and reopens offline
on desktop, but ORT1.31.1 rejects session creation: graph nodes are assigned to
CPU EP while CPU fallback is disabled. No score request or model forward ran.
Static inspection finds dynamic Shape/int64 Range and reshape metadata. The log
does not identify every assigned node; do not assert the list is exhaustive.
Enabling fallback would conceal the portability failure and is not a remedy.

Create an immutable separately versioned graph candidate using the exact same
retained checkpoint, all merged adapters and scoring-head tensors. Preserve all
original context, tokens, query positions, menus and the full4096-token/256-query
scope. Do not overwrite the original exporter, model, release or evidence epochs.

Use rank2 sequence matrices and explicit per-head attention/GQA sharing, avoiding
Shape, Range, Reshape, Unsqueeze and Squeeze nodes. Host inputs supply validated
sequence positions and RoPE sine/cosine geometry; GPU comparison constructs the
same causal mask. Geometry contains no interpretation, learned parameters or
world knowledge. Host work is bounded by the existing scope and is included in
the full250ms request clock. Query gathering and every learned projection,
attention operation, normalization and scoring-head operation stay in the graph.
Verify a rank2[queries,1] output before the host structurally flattens it; the
host does not choose fields from fabricated scores.

Version the runtime/profile/input contract explicitly. Reuse the existing
Safetensors, dequantization, LoRA merge, graph, trusted staging, cache and lifecycle
helpers rather than introducing another model/provider. The frozen profile
retains exact checkpoint/base identities, all tensor consumption, geometry
parameters, input/output ranks and unqualified/null confidence. Incompatible old
profiles fail closed. Model files/receipts remain private and outside git.

Tests precede implementation: synthetic forward-free graph validation, complete
parameter consumption, operator/type/shape constraints, host-geometry bounds,
full input/query preservation, immutable staging, cancellation and all deadline
phases. Maintain real>=80% combined LCOV, every executable included, and the
unchanged external Codecov patch target; no exclusion, formatting trick or
threshold relaxation. Exact head CI and all reported checks must pass before
real model initialization/forwards. Bind each candidate/export/browser run to
source and artifact hashes and preserve earlier failures.

Then measure an admitted real GPU-only load and first request without warmup or
CPU/server/provider fallback. Mathematical equivalence does not prove numerical
or field equivalence: independently compare the existing baseline under the
predeclared parity checks. Keep numerical parity, original accuracy failures,
90% complete-binding confidence calibration, full250ms timing and physical-phone
offline/memory/render/battery behavior separate. The F32 distribution still
approaches2GB, including a544MB embedding; do not claim mobile feasibility or
reduce the scope to make it pass. No candidate result activates flags, dispatches
gameplay, publishes a package or promotes a model automatically.
