# ADR0017: Source-bound optimizer schedules for isolated research

- Status: Accepted for prospective controlled research, not model qualification.
- Date: 28 December 2026.
- Work: ai#72 / ai-game#154, support ai#93; Feature site#2606 / Story site#2614.
- Related: ADR0014 research isolation, ADR0015 complete-state continuation; TDR0034.
- Inherited harmony.actor.services.enabled; all actor flags remain off.

## Context

Completed fixed-rate controls fluctuate sharply across declared checkpoints.
Retained additive scalar data scores2,787/2,889/2,442at3,000/4,500/6,000updates;
literal mentions scores2,739/2,526/2,903. The paired additive field-head control
scores2,747then2,294at3,000/4,500. None qualifies. These observations motivate an
optimizer-stability hypothesis; they do not establish a cause or a successful fix.

## Decision

Permit an opt-in source-declared training schedule inside an immutable research
profile. Compute effective learning rate solely from the authoritative global
optimizer step and exact fixed schedule declaration. It must not depend on the
current worker horizon, request, gold, development result, wall time or mutable
scheduler cursor. The entire schedule belongs in the profile/config bound by
source/admission/snapshot contracts. The restored committed step is authoritative.

Reuse the frozen AdamW implementation with a local explicit facade that supplies
only a copied optimizer dictionary with the declared effective learning rate.
Preserve every other optimizer value, gradients, clipping, bias correction,
parameters/moments/PRNG and one observed backbone call. Never mutate original
module globals or caller configuration. Journal the actual effective rate for
every update so it can be audited independently after a continuation.

Existing profiles remain fixed-rate and byte-identical. New scheduled training
is an explicitly changed mathematical intervention, not original-maths parity.
Its own uninterrupted/resumed proof must match exactly. Inference needs no schedule
state or extra call; context/query bytes remain those of the declared base profile.

## Consequences and gates

A stateless schedule requires no extra tensor, but its complete definition must
remain in every full-state contract. Missing/modified policies or invalid global
steps reject before optimizer execution. No default schedule or inferred cursor.
All original evaluation cases,90%independently calibrated complete-binding confidence,
full250ms deadline and accuracy checks remain unchanged. Require tests first,
actual combinedLCOV including all changed source, exact pushed-source CI and the
new configuration's own real continuation proof before candidate training.
No private-bank predictions, confidence fitting, repaired outputs, model promotion,
provider/voice/world actions, package API change, merge, publication or rollout.
