# TDR0009: Training-language coverage as an isolated factor

Task ai72 / ai-game154 / Story site2614 / Feature2606. Status: next controlled
factorF, before implementation. Shared-resource policy from TDR0008 applies;
all actor flags remain off. No new process-pause/reservation approval is needed.

The completed paired probes regressed29→22/60 with either inference prefix.
Retain the generic control prompt. The full baseline still fails cancellation,
indirect directives and references. Test training construction coverage rather
than adding runtime phrase recognition or hiding failures behind clarification.

## Data-only intervention

Use the original12000 public training rows as authoritative semantic labels.
Preserve every row ID, gold field/intent, complete candidate menu/order, actor
knowledge/vocabulary, class distribution and request/deadline cap. Change only
training request surface constructions plus their request/family identities.
Retain7500ACT/3000WAIT/1500CLARIFY and the same seed17/batch4/batch-index plan.

Render at least eight complete authorisation constructions, eight non-action
constructions and six genuinely unspecified requests. Include cancellation and
withdrawal, historical/information versus permission, clear indirect commands,
explicit references to an earlier visible effect, negated cancellation/waiting
and a new current order after a stopped old one. Non-action descriptions may
mention varied character-known effects as distractors without authorising them.
Renderers are training-data authors, not inference rules: no runtime matching,
gold-based output repair, defaulting or phrase-based action override is added.

All labels come from the original non-model semantic generator and a declared
renderer meaning, not another model's opinion. Preserve all11 literal labels,
including canonical unused fields; the trained model must still predict them.
Input packets never include row/family/gold identities or expected decisions.
Do not alter game laws, character knowledge, action catalogue or executable IDs.

Copy the original3000 development rows byte-for-byte. Hold their complete
constructions out of the new training surfaces and retain family/observation
split checks. Original public development is known debugging exposure, never
fresh or independent. No private calibration/final bank is read or fitted.

## Training/evaluation controls

Train from the same original base, architecture lora4-r8-mlp, seed17, batch4,
optimizer/query bytes and fixed3000updates (one full traversal). No warmstart
from the3000-update control, missing-state resume, weighting, prefix, field-head
change, checkpoint selection or early-success stopping. This is one new profile,
within the maximum15 candidates/cycle. Old failed candidates remain preserved.

Reuse the original verified trainer and evaluator in owned subprocesses. Seal
the new generator/controller, complete original/new source closure, original
source dataset and new corpus/config/model identities before model imports.
Record exact complete-token audits; reject truncation at4096. Save a checkpoint
only after the entire fixed plan succeeds, as the original trainer requires.
Then run all3000 original public development requests and retain every result.

Use the shared resource guard with a declared operator budget cap75minutes for
the fixed training phase and20minutes for evaluation. Paired inference retains
its10minute default. These are bounded operator limits under standing user
direction, not exclusive reservations. Process observations never veto work;
time/source/worker failures and cancellation still stop only owned work.

## Requirements-first validation

CPU tests must verify deterministic generation, source/labels/menus/knowledge
unchanged, byte-identical development, exact class counts and batch order,
declared constructions without copying development sentences, no conflicting
observations/leaked labels, immutable output, and hash/source/config drift
rejection. Test controller phase commands/admissions and no pre-admission model
imports with explicit CPU doubles. Every changed executable must appear in
combinedLCOV with unchanged80% gates; public package exclusion is retained.

Model accuracy is unmeasured until actual execution. Training loss and CPU
doubles are not quality evidence. The >=.90 independently calibrated complete
binding, full250ms,100%-exact-clear and zero-wrong raw action/target/dispatch
checks are unchanged. Source-only CI or public development cannot complete the
Analyst/full suite. No paid provider, voice, world action, publication or actor
activation is part of this experiment.
