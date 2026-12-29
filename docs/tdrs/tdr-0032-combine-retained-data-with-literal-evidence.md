# TDR0032: Combine retained additive data with existing literal input profiles

- Status: Accepted for prospective research preparation and bounded experiments.
- Date: 28 December 2026.
- Work: ai#72 / ai-game#154, support ai#93; Feature site#2606 / Story site#2614.
- Related: ADR0014/0015, TDR0022/0025/0031; inherited harmony.actor.services.enabled.
- All four actor flags off; independently calibrated 90% confidence, the full
  250 ms deadline and every accuracy check unchanged.

## Evidence and timing

The complete best result is the original 12,000-row G corpus with the existing
literal-mentions.v1 profile at 6,000 updates: 2,903 exact, 97 wrong ACT and no
withheld, late or error rows. Remaining field errors overlap: forbidden 36,
strength 32, resource 25 and target 11. Whole-token matching already separates
1 from 10 and light from lightning; these are scoring failures, not a substring
bug. The original-corpus independent-head control is worse at 2,673 exact. Its
paired additive independent-head study has passed its own real continuation proof
and is training, before any development inference, when this decision is recorded.

Two existing ingredients have not yet been combined: the retained 15,000-row
additive corpus and literal-mentions.v1, and that corpus with literal-index.v1
(the same mentions plus static field-role definitions). Both profiles are already
implemented, tested, source-bound and supported by source283017d. Combining them
requires no model/controller/source or dependency changes. It tests a training
input combination, not a new runtime resolver or a fix to the literal matcher.

## Controlled studies

Prepare two separate immutable studies from the same completed retained additive
parent admitted by TDR0031 (parent SHA256
66412657b86f54d74b25d00d2f17f121ad8602ba8f3ac0e440bf5acac9b4b043).
Use the original scalar shared head and backbone/LoRA factory, original labelled
per-field loss, seed17, batch4, learning rate0.0001, and the existing unchanged
15,000-row training corpus. Start fresh from the original pretrained base, never
failed scalar or independent-head checkpoints. One profile is literal-mentions.v1;
the second is literal-index.v1. Preserve both existing declarations and encoder
bytes exactly; no new aliases, semantic phrase rules, candidate masks or repair.

Keep every original 3,000 development request, gold, vocabulary, menu, knowledge
and budget. Bind the actual profile tokens, padding, choice positions and full
source/data/config in each audit. No truncation. CPU preparation must verify all
3,000 real-tokenizer sequences and a fresh-process source admission with zero
model calls. Actual expected trainables remain60, moments120 and state tensors181;
verify every real key, shape, dtype, file hash and finite value.

## Sequence and training allocation

Allow the already declared TDR0031 paired sequence to finish unchanged and release
all owned model resources. Prepare only on CPU meanwhile. If any predecessor is
perfect and on time, do no new training; independent qualification remains.
Otherwise require this design CI and exact source283017d CI, then execute:

1. Each profile's own real profiled-loop 50 versus25+restore+25 proof, including
   deliberate PRNG perturbation and independent every-loss/batch/clipping and
   all60parameter/120moment/PRNG byte-equivalence audit. A failed proof stops the
   study, without a retry or candidate.
2. Fresh literal-mentions additive3,000 training and all original3,000 inference
   requests, followed by independent complete-case/source/clock/time/cleanup audit.
3. Unless perfect/on-time, do the separate literal-index additive proof and fresh
   3,000 training/full3,000 evaluation/audit. Never reuse the other profile's proof.
4. After complete first stages, use unchanged TDR0024 budget eligibility: at least
   2,692 exact and zero late/errors. Select higher exact, lower p95, then profile ID
   for the fixed4,500/6,000 full-state continuations, auditing every original request
   at each stage. If neither is eligible, defer both extensions; do not mark them
   executed or passed. A perfect on-time stage stops more training pending
   independent qualification. Budget eligibility is never model acceptance.

Verify the declared15,000-row batch plan, not the12,000-row G/J sampler prefix.
Retain original144 failures, prior60 regressions, every new regression and withheld
clear request as failures. No checks or required cases may be removed or weakened.

## Validation and operating boundaries

Reuse the existing @plasius/ai research facilities, source283017d and its403passing
CPU tests, types, lint, build, package policy, runtime dependency audit and actual
combinedLCOV including every changed executable. No source changes are needed;
configuration/doc changes receive fresh admission/token checks and exact CI.

One owned GPU study at a time under the existing bounded shared budgets. Foreign
Python processes remain observations, never a veto or a target for termination.
Keep all source/clock/time/owned-cleanup guards, actual backbone-forward accounting
and original request timers, including profile/tokenisation/padding/selection/IR.
No warmup, hidden retry, cached/fused scores, outcome/gold-derived masks, defaults
remapping, confidence fitting, private-bank predictions or failed-model promotion.

Known public development is not fresh held-out/full30,000 catalogue/native-host
or independently calibrated complete-binding qualification. Confidence/binding
remain null, independentSamples zero and qualified false. PR92 stays draft and
Tasks72/154/93 open/In Progress. No provider, voice or world actions, merge,
publication or rollout. All flags off;90%/250ms/accuracy unchanged.
