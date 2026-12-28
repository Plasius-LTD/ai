# TDR0016: Fixed intermediate binding horizon

Task ai#72 / ai-game#154 / Story site#2614 / Feature site#2606. Before code.
All four actor flags stay off. Active TDR0015 execution2 continues unchanged in
its separately sealed source tree; no edits to its model/data/code or schedule.

The earlier G-to-J increase from3,000 to6,000updates fixed220old errors but
introduced60regressions. The binding curriculum is a separate language factor.
Predeclare4,500updates on that same curriculum as an intermediate-horizon
candidate. Neither the interrupted5,249-step state nor a partial checkpoint is
used. Its shorter duration is operationally useful after the clock interruption,
but one rollback does not establish a recurrence interval or guarantee success.
No clock-policy change, guard suppression or requirement relaxation follows.

Reuse the verified original trainer/evaluator/runtime, original base/architecture/
query/optimizer/seed17/batch4 and unchanged binding corpus. Only the explicit
fixed update count differs from the6,000candidate. Preserve the3,000default,
allow only3,000/4,500/6,000 (strict integers), and reject undeclared schedules.
Training batch prefix identities stay fixed. Fresh base, full plan completion,
no warmstart/missing-state reconstruction/early selection or prefix evaluation.

This is CPU preparation while the active6,000plan runs. Execute the intermediate
candidate serially if further model improvement is needed; never overlap owned
GPU experiments or present preparation as a measured result. Every executed
candidate scores all3,000original public cases, including144errors/60regressions,
with unchanged packets/golds/order/bucket32 and every late/error result retained.
Shared75/20minute caps and strict wall/monotonic/source/owned-cleanup guards remain.
Other processes are observations, never vetoes; no new reservation is required.

Requirements-first tests cover explicit schedule acceptance, unchanged defaults/
all other configuration, rehashed plan drift and rejection of undeclared counts.
Full source tests/realLCOV>=80/types/lint/build/pack/audit/exact source CI precede
models. No private bank, confidence fit, provider/voice/world action or rollout.
>=.90independentlycalibratedcompletebinding/full250ms/100%-exact-clear/zero-wrong
rawproposal/dispatch remain unchanged. Known public debugging is not fresh or
full-native-host qualification. PR92 held/draft; tasks stay open until gates pass.
