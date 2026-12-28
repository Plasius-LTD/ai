# TDR0033: Test literal context with fixed field-specific query formats

- Status: Accepted for isolated research preparation; not model acceptance.
- Date: 28 December 2026.
- Work: ai#72 / ai-game#154, support ai#93; Feature site#2606 / Story site#2614.
- Existing research isolation ADR0014/0015 and query-format TDR0026 apply.
- Inherited harmony.actor.services.enabled; all four actor flags remain off.

## Evidence and hypothesis

At matched3,000 updates, the literal-mentions profile has56strength and71forbidden
field errors; the all-field direct-value query profile has20and25 respectively,
but damages mode (518errors), flow (365), target (180) and resource (105). The best
complete mentions6,000candidate has97wrongACT and no withheld/late/errors. Of its
wrong ACT rows,32misread strength (30times1as10,two times1as5),36misread prohibitions,
25misread resources and8misread targets, with overlap. Its all-row field summary
also counts three target differences in otherwise exact IR; those are not extra
wrong actions. Whole-token matching already distinguishes1/10andlight/lightning.
These observations suggest testing query representation, not changing any gold.

Record this design while the paired additive field-head trial is still training,
and before either TDR0032combination uses a model. Those declared campaigns finish
unchanged. CPU implementation/preparation may proceed without competing GPU work.

## Decision

Add one opt-in source-bound profile, literal-hybrid-query.v1. Its complete context
encoding must be byte-identical to literal-mentions.v1: the existing untrusted
literal index plus complete original context. Keep the original question query
for every field except the fixed protocol field IDs strength and forbidden. For
those two only, encode the already supported direct-value form: newline, field
ID, equals sign, complete original choice. This fixed source declaration is the
same for every request, independent of request wording, labels, outcomes, scores,
confidence or previous model performance on that request. Preserve every candidate
and its order. Score every supplied choice with the original shared head, per-group
loss and one backbone pass. No runtime expert selection or phrase interpretation.

Reuse the original factory/backbone/LoRA/head/optimizer and12,000-row G data. Seed17,
batch4, learning rate0.0001, fixed3,000/4,500/6,000 horizons,60trainable tensors,
120moments/PRNG181state tensors. Start fresh from the original base. Do not reuse
failed weights or change any older profile declaration/bytes. Bind exact new query
policy and the fixed two field IDs into profile/config/source digests. Altered,
unknown or missing declarations must reject before model use.

## Requirements-first validation

Before implementation, demonstrate tests failing for the unsupported new profile.
Test exact context equality with mentions; direct-value bytes for both declared
fields; original question bytes for all nine remaining fields; every field/choice
and position retained; malformed/unknown/declaration drift rejected; all five older
profiles unchanged. Actual fresh-process metadata admission for all six profiles
must load no model. Audit all original3,000 real-tokenizer inputs, context/query
positions and digests, max4096 with no truncation. No new tokenizer, aliases or
source dependency. Update README/Unreleased, run package/research tests, type/lint/
build/pack/runtime audit and actual combinedLCOV>=80 with every changed executable.
Exact pushed-source CI precedes any model use; freeze that source and study.

After TDR0031/0032 fully finish and release owned resources, stop if any predecessor
is perfect/on-time pending independent qualification. Otherwise require this exact
source/profile/config's own real50versus25+restore+25 proof after deliberate PRNG
perturbation. Independently compare every loss/batch/clipping and all60parameter/
120moment/PRNG bytes. Only success permits fresh3,000training/full original3,000
evaluation/audit. Apply unchanged TDR0024budget screen2692exact/zero late/errors
before fixed4,500/6,000continuations. Audit every original request at each horizon.
No unexecuted horizon may be labelled passed. All original144/prior60/new regressions
and withheld clear requests remain visible and count against unchanged acceptance.

All profile/tokenisation/padding/scoring/selection/IR work stays inside the original
250ms request timer. Retain strict source/clock/time/owned-cleanup and actual-forward
checks. Shared bounded budgets; no owned GPU overlap; foreignPython observations
never veto or stop other work. No warmup, hidden retry, score cache/fusion, gold mask,
default remapping, output repair, confidence fitting, private-bank predictions,
provider/voice/world action, promotion, merge, publication or rollout.

Independently calibrated90%complete-binding confidence, full250ms and all accuracy
checks unchanged. Known public development is not fresh held-out/full30,000catalogue/
native-host or confidence qualification. confidence/binding null, independentSamples0,
qualified:false; PR92draft/tasksopenInProgress. No model is accepted by this design.
