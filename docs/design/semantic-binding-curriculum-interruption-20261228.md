# Binding curriculum: interrupted first execution

Task ai#72 / ai-game#154 / Story site#2614 / Feature site#2606. TDR0015.
The requested fix is unfinished; there is no new model accuracy result.

Execution1 completed 5,249 of the fixed 6,000 updates. The unchanged strict
resource guard stopped the owned worker on `clock-reversed`; exitCode:-2,
cleanupSucceeded:true. All logged updates recorded exactly one backbone forward.
The completion record says checkpointWritten:false and developmentEvaluated:false.
The incomplete process state was not resumed, reconstructed or evaluated.

The original guard receipt retains sourceIntegrityAfter:false: that guard sets
its post-completion flag only when it reaches normal worker completion. A separate
CPU post-stop verification checked the entire source/data/base/control inventory
successfully and is stored alongside the original receipt without overwriting it.
This does not turn the interrupted run into a completed run.

The old process-telemetry log did not capture the rollback magnitude or its cause.
No NTP, hardware or competing-process cause is asserted. The original source/time
checks remain mandatory and unchanged. No clock or system settings were altered.

Execution2 is an announced fresh-base run of the identical predeclared study:
8a566f9e72b627aa1b7baed90d7be34c861d29749251177d83bd9358ca6c0f94.
Same corpus, original base, architecture/query/optimizer/seed17/batch4 and fixed
6,000 updates. Same shared75/20-minute caps and strict clock/source/owned-cleanup
protections. Existing source CI52257615784 passed for c61a4dc; runtime source did
not change. Additional CPU-only observation records clock anomalies separately;
it cannot change clocks, override guards, veto model work or extend any budget.
This is not a hidden individual-request retry or a missing-state warmstart.

First-execution artifacts, full update journal, completion/guard receipts and
post-stop audit are preserved in output/semantic-binding-curriculum-v1/execution-1
with an interruption evidence manifest. No checkpoint exists there. All prior
failed models/comparisons/source paths remain intact. Fresh execution quality is
unmeasured until all 3,000 original public cases are evaluated once.

All four stored actor flags were reread disabled/default-disabled/0%. Independently
calibrated>=90% complete binding, full250ms,100%-exact-clear and zero-wrong raw
proposal/dispatch gates remain. No private bank, confidence fit, paid provider,
voice, world action, merge, publication or rollout. PR92 stays held/draft and tasks
stay open. These known public cases are not fresh or native full-host evidence.

This change records an operational failure only; executable source/tests remain
unchanged from229TS+119CPU tests/94.52%real combined line coverage, types/lint/
build/pack/audit and source CI. Result-document CI is checked after its own push.
