# TDR0029: Isolate field-specific scoring capacity

- Status: Accepted for CPU preparation and a separately admitted experiment.
- Date: 28 December 2026; recorded before implementation.
- Work: ai#72 / ai-game#154, support ai#93; Feature site#2606 / Story site#2614.
- Architecture: ADR0016, within ADR0014/0015 research/state boundaries.
- All actor flags off; 90% confidence/full250ms/accuracy gates unchanged.

## Controlled change

Add only a new source-bound scorer profile. Its context and candidate query token
sequences are byte-identical to the original unprofiled G/J control. Its explicit
architecture has11independent MLP heads, one for each existing semantic field,
using896->128->1 and LeakyReLU0.1 with the existing query RMS normalisation. Keep
the existing backbone, last4layer rank8/scale20/dropout0 LoRA, batch4/seed17,
learningRate0.0001, other AdamW/clipping settings and original G12,000training rows.
No added-data or literal metadata combination in this first control.

Build the frozen original scorer through its admitted factory, retaining its
backbone/LoRA. Independently initialise the11new heads after original factory
initialisation; discard the original shared head. Declare this PRNG draw order.
Do not claim original-loop equivalence. The new profile uses its own profiled-loop
uninterrupted50 versus25+restore+25 compatibility proof, including deliberate
pre-restore PRNG perturbation and exact losses/batches/clipping and all100parameters,
200moments and the PRNG key. Reject any actual count or signature mismatch.

Derive explicit per-query field-ID tensors from authoritative group IDs/ranges and
padding metadata; never from gold labels or player phrase rules. Preserve every
candidate and its order. Route only the scoring head; the backbone runs once.
Metadata construction, head scoring, selection and IR assembly remain inside the
original evaluation timer. Validate group names, uniqueness, bounds and padding;
field-group permutations and variable/new resource menus must route correctly.

Reuse the existing original grouped loss, collator, snapshot/optimizer machinery,
source admission, weight validation, actual-call profiler and evaluation code via
explicit local adapters. Do not edit frozen sources, mutate their module globals,
clear cached modules, relax guards, change defaults or repair predictions. The
new architecture and routing policy must be bound into all study/config/state
identities. Keep all four existing profile declarations, token bytes and behaviour.

## Tests and execution gates

Tests first: head routing follows host field IDs under group/candidate permutations,
variable menu sizes and padding; gold/request/score changes cannot change routing.
Reject malformed/unknown/duplicate groups and inconsistent ranges. Test one
backbone call, independently different head outputs, original encoder equivalence,
all profile/source/config/CLI rejection, strict new weight/state signatures and
cleanup. Old profiles must remain unchanged. Run all package/research CPU tests,
types, lint, dual build, pack policy, runtime audit and actual combinedLCOV>=80,
including every changed executable. Verify exact pushed-source CI.

CPU-only real-tokenizer audits cover all original3,000requests and show exact
original token equivalence, no model loads/calls/truncation. Finish the selected
mentions4,500/6,000sequence and owned cleanup before any new GPU use. Then run the
new profile's own real compatibility proof. Only if it passes, train fresh3,000
updates from the original base and evaluate every original3,000case once. Run the
independent original144/prior60/new-regression, raw packet/gold/token/batch/source/
clock/time/owned-cleanup and actual-forward audits before further allocation.

Available extensions remain4,500/6,000exact full-state horizons under TDR0024
eligibility, never acceptance. Retain all failures. No warmup, hidden retry,
score cache/fusion, gold-driven runtime masks, default remapping, confidence fit,
private-bank predictions, provider/voice/world actions, promotion, merge,
publication or rollout. Known public success still needs fresh held-out,
full30,000catalogue/native-host and independent complete-binding qualification.
