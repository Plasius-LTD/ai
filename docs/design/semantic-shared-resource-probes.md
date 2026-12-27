# Shared-resource paired probes

Task ai72 / ai-game154 / Story site2614 / Feature2606.
[TDR0008](../tdrs/tdr-0008-shared-resource-functional-trials.md) records the user's
direction that Python/other processes must not block functional progress.
This supersedes the old reservation/process-presence gate; it does not change
request confidence, deadlines, accuracy or actor rollout controls.

The original fa6232d worktree is detached/locked to preserve the stopped d50bf599
studies at their recorded paths. Shared-mode code lives in a separate worktree.
The original eight sealed sources, control weights, full baseline and stopped
epochs remain unchanged. Nothing is retroactively called a shared run.

## Policy and reuse

`shared_resource_guard.py` records sanitized candidate-process metadata without
filtering the inventory or treating another process as a veto. Python presence
is not proof of GPU work; all resource-use/exclusivity claims remain unknown or
explicitly false. Observation/telemetry errors are recorded without stopping
functional progress. No arguments, environments or process memory are read.

Keep serial owned workers, a bounded operator budget, wall/monotonic expiration,
backwards-clock checks, source integrity before/during/after work, worker failure
reporting and operator cancellation. Cleanup reuses the original stop_owned and
only signals the owned child session. Cleanup failure remains an explicit failure.
No other process is killed, paused or exempted from a purported exclusive run.

The v2 context adapter uses an explicit shared-mode budget rather than an
exclusive reservation. The budget contains id/mode/authorizationRef/startUtcMs/
endUtcMs, with at most600000ms. It is an operator execution bound under the user's
standing direction, not a newly granted exclusive window. Prepared studies have
resourceAdmission:pending until runtime source/data/model checks and a valid
budget pass. The new guard is included in the complete pre-import source seal.

The original checkpoint verifier, runtime loader and per-request evaluator are
unchanged. Every request still faces250ms, with all wrong/late raw outcomes
retained. No contention adjustment, warmup, per-request retry or score cache is
introduced. Shared timings are observations, not exclusive speed comparisons.

## Prepared identity and local validation

The actual frozen bootstrap/full baseline/both prepared profile datasets verified
without importing model libraries. New study SHA256:
`4da3de02730810c2a25dda58f2458778de53089d496704d065d6e3254e0d76e7`.
It seals15 source files, the same checkpoint and60 known public rows per arm.
The three arms remain control, authorization-context.v1 and field-context.v1.
Their new model results are pending; the baseline's failures are unchanged.

Requirements-first guard tests failed before the module existed. Eight focused
tests establish that foreign Python is recorded without blocking or inventory
mutation; unavailable telemetry does not veto work; bounded budgets, source
drift, backwards clocks, nonzero exits, cancellation and owned cleanup still
behave correctly. Existing paired tests retain literal requests/labels and
new-budget worker binding. CPU doubles are not model evidence.

229 TypeScript and83 unique CPU Python tests pass. New guard has100% statement/
branch coverage; v2 adapter90% including branches. Actual combinedLCOV2674/2858
lines(93.56%),1748/2037branches(85.81%),442/474functions(93.25%); all17 changed
executables are present. Source/research strict types, lint, dual build and
actual package policy pass. No dependency/lockfile/public API change is needed.

Run actual arms serially after source CI with an operator budget:

```sh
python experiments/semantic-intent/context_probe.py run \
  --study <v2-study.json> --budget <shared-run-budget.json> --arm control
```

The expired reservation files from v1 are neither reused nor accepted by the
shared budget schema. No additional process-pause or reserved-window approval
is required for these functional experiments under the user's instruction.

All actor flags remain off. The >=.90 independently calibrated complete-binding
threshold, full250ms,100%-exact-clear and zero-wrong raw action/target/dispatch
checks are unchanged. No private bank, fit, paid provider, voice, world action,
publication or rollout follows from the policy. Known60-row paired probes remain
correlated public diagnostics and cannot alone qualify or promote a model.
