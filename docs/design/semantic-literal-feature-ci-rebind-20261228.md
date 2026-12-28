# Rebind unrun feature preparation to a fully checked source commit

Tasks ai#72 / ai-game#154 and ai#93; Feature site#2606 / Story site#2614.
Allflags off;90%complete-binding confidence/full250ms/all accuracy checks unchanged.

Sourcefb32f5e passes its workflow/five checks and the Codecov upload is accepted
and queued, but no patch check is present. Later commit3a84cf0 passes all six
reported checks in CI52403045329, including codecov/patch. The only changed files
between those commits are README,CHANGELOG and the paired-closure design report;
all executable code, tests, manifests, dependencies, workflows and model inputs are
identical. Do not substitute a different commit's checks for an existing study.

Retire the unrun fb32preparation and its owned CPU-only continuation waiter before
any model construction/reference/forward. Verify no owned children or model outputs,
record the original PID/script/log/study identity and stop only that waiter. Preserve
its source, CPU audits and logs. This is no model retry and no source/CI waiver.

Materialise a separate clean locked checkout at actual commit3a84cf0, which was
pushed and has every required check green. Bind a new immutable v2study to that
checkout's actual source paths and exact CI52403045329/head3a84cf0. Independently
verify executable/test/config/workflow byte identity to fb32. Repeat all3,000CPU
token/feature audits and eight fresh-process admissions, with no model use. Keep
feature declarations, geometry903, data, original packets/golds, seed/batch/loss/
optimizer, caps and all prediction/accuracy rules unchanged.

Only this new exact checked source/study/config may later run its own separate
real50versus25+restore+25proof and full original model evaluations, after unchanged
predecessors. Old snapshots/proofs cannot substitute; none exist for the retired
feature preparation. No failed weights, cached predictions or gate exceptions.
PR92stays draft/tasksopenInProgress; no promotion/provider/voice/world action, merge,
publication or rollout. The active additive-mentions GPU run is untouched.
