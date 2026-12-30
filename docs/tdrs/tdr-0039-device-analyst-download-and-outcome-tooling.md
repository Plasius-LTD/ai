# TDR0039: Device Analyst download and outcome tooling

30 December 2026. Parent Feature site#2606 / Story site#2614 / Epic site#2602.
Inherit harmony.actor.services.enabled, stored off. All actor flags remain off.

Build isolated research tooling under experiments, following ADR0014. No new
published API, production route, provider fallback or gameplay authority. The
best retained-data/literal-mentions6000 checkpoint is the sole model reference:
weights c5e732ccb7171fb597dc7db1a1e89039af4407d1d0270ebb7e3b1dde69821950.
Its 37 development errors and uncalibrated confidence remain failures.

## Delivery and validation

1. Trusted versioned manifest, bounded/chunked verified downloads, resumable local
   cache, cancellation, quota/eviction and incompatible-runtime handling. Never
   mark incomplete or corrupt assets ready. Validate inputs before any download.
2. Browser diagnostic host and worker backend contract. Use real on-device model
   execution when an admitted browser artifact exists; absent/incompatible model
   support must remain unavailable, never synthetic successful inference. Existing
   MLX weights alone cannot execute in the browser. Export/port must preserve the
   complete adapter/scoring head, tokenizer and input protocol, with parity tests.
3. Record each diagnostic user request and terminal outcome, including explicit
   transport, execution, semantic, deadline and unverified states. Unknown golds
   are unverified, never successes. Confidence null remains unknown; raw logits
   never become qualified probabilities by relabelling. Preserve the 90% complete
   binding requirement and full250ms deadline, including queue/tokenisation/output.
4. Private request text and reconstructable local traces stay separate from
   anonymous aggregates. Provide explicit retention, deletion and export controls;
   never publish raw user requests, credentials, hidden world knowledge or logs.
   Pending the user preference on device-only versus private character-bound server
   history, use opt-in encrypted device-only diagnostics with no upload. This does
   not replace System's character-owned memory. See ADR0020 and task ai#97.
5. Prove cached offline execution on actual supported phones, first real request,
   reload, interrupted download, storage pressure, invalid bytes, model upgrades,
   cancellation, failed/late inference and sustained rendering contention. Do not
   invent phone, memory, battery, network-isolation or confidence qualification.

Tests precede implementation. Reuse @plasius contracts where applicable: AI policy
and intent contracts; immutable-storage APIs are server/Blob oriented and do not
currently implement a browser model cache. Research code stays outside published
SDKs; reusable production extraction/release must precede Hearthward adoption.
Any telemetry producer must meet NFR privacy constraints: exact requests remain
private, absent from metrics, errors, URLs and public CI artifacts. Synthetic
fixtures demonstrate tooling only. Scope-specific ADRs are added if boundaries
change. Source validation requires relevant tests, real >=80% coverage and every
changed executable in combined LCOV, type/lint/package checks, CI after push.

Tooling readiness, export equivalence, physical-device execution, model accuracy,
calibrated confidence and gameplay release are separate gates. Keep incomplete
gates visible in issues and diagnostic reports; no flag activation or model
promotion follows from successful downloading or a mocked backend test.
