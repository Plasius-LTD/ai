# TDR0008: Shared-resource functional trials

Task ai72 / ai-game154 / Story site2614 / Feature2606.
Status: user-directed policy, before implementation. All actor flags remain off.

The user clarified: "We shouldn't be blocked by other processes" and
"running python code shouldn't block our progress" even with resource contention.
This supersedes the Python-presence/exclusive-window prerequisite in TDR0002,
TDR0003 and TDR0007 for ongoing functional experiments. Preserve all historical
strict-guard runs and their failures; do not retrospectively relabel them.

## Execution policy

Continue the paired control/authorisation/field-context comparison using the
same checkpoint and first60 known public requests per arm. Other processes,
including Python and model-capable processes, are observations, never an abort
condition. Their presence does not prove GPU activity and their absence does
not prove exclusivity. Record the environment as shared, never as an exclusive
benchmark. Do not wait for another process-pause confirmation or a reserved GPU
window for these functional runs under the user's standing direction.

Keep serial owned model arms and an explicit bounded operator run budget. This
budget is not a user-granted exclusive reservation. Preserve wall/monotonic
deadline checks, source integrity before/after execution, child exit/failure
reporting and cleanup restricted to the owned process session. Reuse the original
checkpoint verifier, runtime/evaluator and stop_owned implementation. Add a new
policy-specific guard rather than filtering or misreporting the old inventory.
Only time/source/owned-worker failures or operator cancellation terminate a run; telemetry failure is
recorded as unknown and does not block model progress.

Retain sanitized process metadata, observation errors and a non-exclusive label
with each run. Never read arguments/environment/process memory or signal others.
All raw proposals/errors/lateness and token/backbone accounting remain literal.
Every request still faces250ms, including contention; do not exclude or adjust
late cases, retry requests, cache scores, warm up secretly or lower accuracy.
Shared timings cannot be presented as controlled exclusive speed comparisons.

## Source and validation boundary

Use a separate worktree/branch so the original frozen sources, d50bf599 paired
study and stopped epochs remain reproducible at their recorded paths. A new
versioned study seals the new guard and complete runtime/generator source
closure. An explicit shared-mode budget has identity, user-direction reference,
start/end times and a bounded duration; it has no exclusivity confirmation field.
Prepared studies grant no model access until source/data/model checks pass.

Requirements-first CPU tests must show a foreign Python/model candidate does
not block or filter observations, while expiration, backwards time, source drift,
worker errors and owned cleanup still work. Test unavailable telemetry without
claiming exclusivity, strict budget validation and source closure before imports.
Retain all paired-probe original oracles and package exclusion. All changed
executables must appear in combinedLCOV with unchanged80% gates.

The >=.90 independently calibrated complete-binding threshold, full250ms,
100%-exact-clear and zero-wrong raw action/target/dispatch gates are unchanged.
No private bank, confidence fit, paid provider, voice, world dispatch, package
publication or actor activation follows from this experimental policy change.
