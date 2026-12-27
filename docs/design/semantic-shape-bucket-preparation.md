# Causal shape buckets: source preparation

Task ai#72 / ai-game#154 / Story site#2614 / Feature site#2606.
TDR0012 precedes implementation. All actor flags remain off; PR#92 stays a held
draft. G's full evaluation and all three H probes must finish and release their
owned workers before these model probes start. CPU preparation needs no new
resource reservation or pause confirmation.

Repeated token lengths also miss deadlines in the existing control runs. That
does not establish why. Two fixed profiles test whether fewer tensor shapes
reduce runtime overhead: round the complete encoding up to a 32- or 64-token
boundary by appending zero-valued future tokens. Preserve every original token,
query position, field range, packet digest, mask and gold expectation. Refuse a
padding result beyond the existing 4,096-token cap; never truncate.

The original causal runtime and grouped evaluator are reused. All field queries
precede the appended tokens. There is no model, weight, precision, prompt prefix,
field default, output repair, retry, warmup or score-cache change. The earlier
eight-case future-padding comparison is only limited compatibility evidence;
these profiles require their own measured results.

## Admission and observations

Preparation binds G's sealed source/corpus/configuration, completed checkpoint
and the full control raw/summary hashes before model imports. It rejects changed
model/data/source identities, incomplete controls, rehashed incompatible summary
schemas and altered control packets or gold fields. G's actual model study can
only be prepared once its full control exists; that admission is still pending.

Each profile initially scores the fixed first 60 original public cases, ten per
construction family, chosen before prediction. Both profiles complete and retain
every wrong or late result. Each row records encoded, padding, forwarded and
known processed token counts, actual backbone forwards, raw score differences,
and complete field/intent agreement with the same control ID. Control scores
are used only after fresh scoring for comparison, never as model outputs.

Setup/load timing is separate; each cold first request is retained. Shared
timings include every 250 ms miss and make no exclusive performance claim.
These are known public debugging probes, not fresh held-out, confidence
calibration or a full catalogue/target/confidence/authority host SLA. A promising
profile needs a separately declared 3,000-case study before full prediction;
latency-only retention requires unchanged complete field and intent decisions
throughout. Raw score differences are reported even when decisions match.

The guard retains a 10-minute shared operator limit per arm, source and clock
integrity, cancellation and owned-only cleanup. Other processes are observed
without veto. The two profiles keep the controlled cycle below 15 candidates.

## Validation and remaining gates

Requirements-first missing-module and incompatible-summary failures preceded
implementation/fixes. All 229 TypeScript and 108 CPU Python tests pass. Strict
source/research types, lint, dual build, actual package checks and the runtime
dependency audit pass with zero known vulnerabilities. Real combined LCOV is
3,211/3,403 lines (94.36%), 1,874/2,195 branches (85.38%) and 489/521 functions
(93.86%); every changed executable is present. The new adapter has 93% coverage
including branches. CPU doubles prove contracts, not model quality or latency.
Exact pushed source CI must pass before actual execution.

No dependency, lockfile, public API, game source, paid provider, voice, world
action, publication or rollout changes. Keep the independently calibrated 90%
complete-binding threshold, full 250 ms deadline, 100%-exact-clear and zero-wrong
raw action/target/dispatch requirements. No private bank or confidence fit is
opened. Model qualification, Tasks#72/#154 and the full Digital Actor suite remain
unfinished.
