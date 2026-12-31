# TDR0045: Isolated installed JSEP comparison

Task100 / Story site2614 / Feature2606 / Epic2602. Keep all actor flags off.
The native ORT1.31.1 webgpu bundle completed two diagnostic calls without any
kernel callbacks, despite timestamp support. Installed package source exposes
the callback in its mutually exclusive all/JSEP build. Zero events are missing
evidence, never zero GPU cost.

Provide a separate operator-only scorer loader using installed `onnxruntime-web/all`
and exact JSEP WASM/mjs assets, the existing validated asset/scorer/protocol and
offline qualification contracts, and the bounded timing collector. Do not import
it from the default worker/page or change the native loader. Reject a previously
initialized runtime/device. Use an isolated context for each build; no implicit
runtime switch or fallback. No session, model, device or network work on import.

Default inference remains GPU-only with CPU fallback disabled, strict original
profile/model/geometry/token validation, no truncation and no warmups/retries.
Keep the90% complete-binding confidence threshold,250ms deadline,1e-4 numerical
tolerance and every accuracy check unchanged. The same graph does not transfer
qualification between builds: pin new source/static manifest/runtime asset bytes,
record implementation identity, and keep both candidates unqualified. Runtime
configuration and profiler ownership are restored on failure/disposal; late loads
remain subject to existing cancellation/invalidation behavior.

Bundle both installed runtime asset pairs only with the explicit private
`--jsep-candidate` build option. Default builds retain the native-only asset set,
so service-worker precaching does not download unused JSEP assets. The new JSEP
entry stays lazy and separate. Nothing is added to package exports or
production. Requirements-first tests and unchanged exact-source CI/external
coverage precede a separately admitted bounded probe, with private raw outcomes,
all late results failed, unknown timing completeness and explicit cleanup.

Kernel instrumentation is off by default. Use a separately declared
`profileKernels:true` arm and isolated context to collect timings; do not use
instrumented wall times as an uninstrumented latency comparison. Preserve first
request/cold costs in each arm, with no hidden warmup or automatic retry.
