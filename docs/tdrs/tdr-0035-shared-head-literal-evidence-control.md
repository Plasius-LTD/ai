# TDR0035: Shared-head literal-evidence input control

- Status: Accepted for prospective CPU preparation and bounded research.
- Date: 28 December 2026.
- Work: ai#72 / ai-game#154, support ai#93; Feature site#2606 / Story site#2614.
- Architecture: ADR0018; allflags off;90%/250ms/accuracy unchanged.

## Declaration timing and controlled factors

The paired field-head campaign has completed and released resources, ending at
2,770exact/195wrongACT/35withheld with no late/errors. Its first-stage counterpart
was2,747;4,500regressed to2,294. Best mentions6,000still has97wrongACT. TDR0032's
first combination is doing its separate real compatibility proof; no development
prediction from that study, TDR0033orTDR0034has been observed when this is recorded.
Those campaigns finish unchanged. CPU preparation may proceed without owned GPU
competition; new model work waits for all predecessors and exact sourceCI.

Add only opt-in literal-feature-head.v1, starting fresh from the original base with
G12,000rows,seed17,batch4,learning rate0.0001,original grouped loss and fixed3,000/
4,500/6,000horizons. Literal-mentions context/query tokens and every original3,000
request/gold/menu/knowledge remain identical. Keep all older profiles unchanged.

## Exact evidence channel

For each supplied query choice, derive a seven-float32 vector in this order:
whole-literal presence;count/(1+count);first whole occurrence start/request length;
last whole occurrence end/request length;longest whole occurrence length/request
length;maximum whole-match specificity;fraction of unique identifier word parts
present as literal whole words. Denominator for an empty request length is1.
No whole occurrence gives zero for the first six components. Specificity for a
whole occurrence is its length divided by the longest supplied/known literal
occurrence containing that span; take the maximum across its occurrences.
Identifier parts are Unicode word sequences from the supplied identity. Their
case-insensitive whole-word occurrences are literal observations, not aliases.

Use the existing literal-index boundary/case/overlap extractor for whole matches.
Only fixed field IDs resource,forbidden,strength,target receive the feature vector;
other fields receive seven zeros. This field-type input channel is identical for
every request and independent of labels/outcomes/scores. Every query keeps its
ordinary context representation and every candidate receives a learned score;
no candidate or gold-derived mask. No semantic role, negation or scope parser.

Training adds evidence through an explicit local prepare/collate/forward facade,
keeping original packet validation/labels/loss. Preserve the original token encoding
identity and bind complete feature inputs into a new encoding digest. Only explicit
trailing query padding gets zero padding vectors. Runtime locally wraps the unchanged
evaluator/protocol dependency, builds features inside the request timer, and
recomputes them from a packet whose digest must equal the packed original. Reject
tampered vectors, choices, count, dimensions, invalid scalar types/finiteness/ranges
and source/profile drift before model invocation. Hash the actual float32 feature
input for CPU-versus-runtime audit. No frozen module global mutation or origin bypass.

## Model and state

Reuse the original admitted factory/backbone/LoRA/head. Widen its fresh first-layer
128x896weight to128x903by appending seven zero columns of the same dtype; preserve
all existing values, bias/final layer and PRNG state. Wrap the fresh instance with
one backbone call, original query RMS normalisation and shared MLP over concatenated
query/features, with original trailing padding validity. No checkpoint reuse,
extra model call or new random draw. This explicitly changes the model input/head
shape; actual numerical equivalence to the old GEMM is not an acceptance claim.

Expect60trainable tensors (56LoRA+4head),120moments and onePRNG=181state tensors.
Original strict key/shape/dtype/finiteness validators and actual-forward counters
remain authoritative. Old896-wide snapshots cannot substitute for903-wide states.

## Tests, audits and model sequence

Tests first must fail on the absent profile/module. Verify whole-token1/10,
light/lightning,Unicode/case/overlapping compound names, counts/normalised positions/
specificity, word-part coverage and no invented aliases. Changing gold/outcomes/
partition/IDs without changing packet must never affect evidence. Test variable
menus/group permutations, all choices retained, eligible-field policy, padding and
metadata/packet tampering rejection. Verify zero-column initialisation preserves
old head/backbone/bias/PRNG, actual one-backbone shared scoring and strict runtime
weight validation/failure cleanup using explicitly labelled CPU doubles.

Run all package/research tests/types/lint/build/pack/runtime audit and actual
combinedLCOV>=80including every changed executable. All eight profiles separately
prepare/verify in fresh CPU processes with zero model imports. Audit all original
3,000real-tokenizer sequences/positions/digests against mentions and every float32
feature fingerprint, no truncation. Freeze clean source/config/study and require
exact pushed-sourceCI before any new model use. No dependency/public API change.

After TDR0032/0033/0034 complete and release owned resources, stop further training
if a predecessor is perfect/on-time pending independent qualification. Otherwise
require this exact source/profile/config's own real labelled50versus25+restore+25
proof after deliberate PRNG perturbation, comparing every loss/batch/clipping and
all60parameter/120moment/PRNG bytes. Only success permits fresh3,000training and all
original3,000inference/audit. Unchanged2692exact/zero late/errors training-budget
eligibility governs fixed4,500/6,000continuations. Audit all original144/prior60/new
regressions/withheld/timing at every horizon; eligibility never accepts a model.

Keep bounded shared budgets/source/clock/time/owned-cleanup and actual-forward
accounting, no owned GPU overlap, foreign-process observation, no warmup, hidden
retry, score cache/fusion, default remapping, output repair, confidence fitting,
private-bank prediction, provider/voice/world action, promotion, merge, publication
or rollout. Public development is not freshheldout/full30,000/nativehost/independently
calibrated complete-binding qualification. confidence/binding null,independentSamples0,
qualified:false; PR92draft/tasksopenInProgress. Allflags0/90%/250ms/accuracy unchanged.
