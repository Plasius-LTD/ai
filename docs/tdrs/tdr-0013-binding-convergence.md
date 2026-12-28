# TDR0013: Fixed binding convergence comparison

Task ai#72 / ai-game#154 / Story site#2614 / Feature site#2606. Before code.
All actor flags stay off. Shared resource policy applies; no new reservation
question. Other processes never veto work; source/time/owned cleanup remain.

G has 304 wrong active proposals and four withheld clear requests. Its field
errors include resource111, prohibition96, condition73 (50 raining->dry and20
not-burning->burning), target26 and strength25. These exposed public diagnostics
suggest testing convergence before changing the semantic labels or architecture.

Declare one candidate: 6000 fixed updates from the original base, same G corpus,
seed17/batch4/optimizer/query/architecture and first3000 batch indices. Two full
traversals of the existing12000 rows; no checkpoint warmstart, missing optimiser
resume, loss-based early stopping or checkpoint selection. Preserve all prior
files, all3000 original development bytes and every accuracy/confidence gate.
This tests a hypothesis, not a promised fix. A failing candidate stays failed.

Keep the existing3000-update controller default. Add explicit3000/6000 schedule
selection and seal it in configuration/source identity. Reuse the frozen trainer,
checkpoint verifier and grouped evaluator. Training cap remains75minutes.
Evaluation uses the already verified32-token future padding for both comparison
baselines, not a new weight/output intervention. A new direct padded evaluation
phase must verify full checkpoint completion before loading, score every original
case once, retain every raw wrong/withheld/late/error row and report encoded/
padded/processed counts. Evaluation cap20minutes; no retries/warmups/cache.

Tests precede code: exact schedule-only change, default preservation, admission/
source/config drift, checkpoint completion, pure padding reuse, raw/gold/token/
forward accounting and cleanup. Real LCOV includes every changed executable,
unchanged80% gates/types/lint/build/pack/audit/docs and exact pushed source CI
precede model execution. Compare first3000 recorded batches/losses with G without
using the prefix to choose a checkpoint. Full tests and independent raw/input/
gold/hash checks follow. Known public development is not fresh held-out; no
private bank or confidence fit is opened while public quality gates fail.

Keep >=90% independently calibrated complete binding, full250ms,100%-exact-clear
and zero-wrong raw action/target/dispatch. No world/provider/voice action, actor
rollout, publication or merge. Model and full-suite completion remain open until
actual evidence passes all applicable gates.
