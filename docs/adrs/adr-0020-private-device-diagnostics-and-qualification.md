# ADR0020: Private device diagnostics and independent qualification gates

Status: Accepted for isolated research tooling only. Task ai#97, Story site#2614,
Feature site#2606, Epic site#2602; harmony.actor.services.enabled stays off.

The best scorer has 37 known development errors and no calibrated confidence.
Downloading weights, executing a model and interpreting a request correctly must
remain separately observable. Neither a cache hit nor successful inference grants
gameplay authority or establishes the 90% complete-binding confidence threshold.

Follow ADR0014: tools live outside published foundation exports. The device host
serves trusted static artifacts only; no raw-request upload, provider proxy or
gameplay endpoint is introduced. Model assets and application offline assets have
separate pinned caches. A browser export of the entire scorer is required; merely
loading the base chat model is insufficient. The initial forward-free float32
export is approximately 1.98GB, not the original 293MB MLX distribution. Actual
byte size is inspected before explicit download, and memory/latency remain gates.

Diagnostic exact-text capture is optional and device-only by default. Encrypt
requests/context/results using standard WebCrypto AES-GCM with nonextractable
origin-local keys. Keep bounded retention, deletion and explicit private export.
Reject stale writers across key rotation; pending work in another live tab must
not be called interrupted. This journal is not System's character-owned memory
and does not replace the authorised character/server history architecture.

Anonymous exports contain current-session aggregate counts only, never text,
request IDs, model URLs, context, coordinates or private output. Persisted private
history is separately labelled. Execution success, semantic truth, deadline and
confidence qualification remain separate. Unknown golds are unverified; supplied
expectations and posthoc reviews are self-reported user assessments, never
authoritative fixtures. Preserve original predictions and count reviews separately
without rerunning inference. No diagnostic history automatically trains a model,
registers a name, promotes an alias or updates shared player language profiles.

The full250ms request clock includes bookkeeping before inference, token packing,
execution and output assembly, checked again before returning. Timeouts/cancelled
workers cannot continue to process a new request or silently retry. Cold loading,
first real inference, cache reuse and sustained rendering must be measured honestly;
no warmup forwards hide first-use costs. Physical phones, cached offline reload,
memory/battery/thermal behaviour and independent confidence calibration require
their own evidence. Synthetic CPU/DOM tests qualify tooling contracts only.

Production adoption requires reusable owner-package extraction and release, the
existing remote feature/capability evaluation and server-authoritative validation.
No production model rollout or flag change is part of this tooling task.

Portable graph profiles use explicit runtime identities (TDR0040). Private request
records retain the pinned manifest digest and runtime protocol alongside the
unchanged original packet, so identical weights exported into different graphs
remain distinguishable. Legacy and unavailable records may lack that provenance;
do not infer it. These identities stay out of anonymous aggregates.
