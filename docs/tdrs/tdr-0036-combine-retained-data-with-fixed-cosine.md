# TDR0036: Combine retained additive data with the fixed cosine schedule

- Status: Accepted for prospective configuration research and bounded experiments.
- Date: 29 December 2026.
- Work: ai#72 / ai-game#154, support ai#93; Feature site#2606 / Story site#2614.
- Related: ADR0017, TDR0032/0034/0035; harmony.actor.services.enabled inherited.
- All four actor flags off; independently calibrated90%complete-binding confidence,
  the full250ms deadline and every accuracy check remain unchanged.

## Evidence before preparation

The completed TDR0032 retained15,000-row corpus with literal mentions reaches
2,963exact/37wrongACT,zero withheld/other/late/errors at6,000updates. It fixes139of
the original144failures and all60prior regressions,leaving five original failures
and adding32new regressions. The matched original12,000-row corpus's earlier
constant-rate6,000result is2,903exact/97wrongACT. Both remain rejected.

The separate original-corpus cosine control's complete first stage is2,893exact/
87wrongACT/20withheld,zero other/late/errors. It improves the matched constant-rate
first stage, but fails acceptance. A CPU-only case comparison against the37-error
model finds32fixed,five shared errors and102regressions. This supports testing the
existing schedule with retained data; it never selects/fuses predictions, supplies
training labels or alters confidence. The cosine4,500/6,000continuations and the
learned literal-evidence control remain unchanged and incomplete when recorded.

See [retained data results](../design/semantic-additive-mentions-results-20261228.md)
and [cosine first stage](../design/semantic-cosine-training-results-20261228.md).

## Controlled configuration

Use the existing clean, locked source108c6a3 and literal-cosine-training.v1 exactly.
It already passed414local tests, all code/package checks, actual combinedLCOV with
every changed executable, and exactCI52396356211/all six checks. No model, training,
resolver, evaluator, dependency, query, schedule or public-package source change.
ADR0017 already governs this source-bound stateless schedule.

Prepare a separate immutable study from the retained additive parent
semantic-additive-control-v1/candidate-6000-1/study.json, SHA256
66412657b86f54d74b25d00d2f17f121ad8602ba8f3ac0e440bf5acac9b4b043.
This parent supplies data/config provenance, never failed model weights. Preserve
the existing15,000training rows: the original12,000G rows byte-for-byte followed
by the existing3,000authored binding rows. Add no examples, labels or case-derived
templates. Original development bytes/golds/menus/character knowledge remain.

Start fresh from the original pretrained base, original scalar head/factory,
grouped loss, seed17 and batch4. Nominal original AdamW settings remain; effective
rate uses the unchanged6000-global-step cosine formula,0.0001atstep1to0.00001at6000,
without warmup or a worker-horizon-dependent cursor. Expected trainables60,
optimizer moments120,complete state181tensors. No heads or scores are combined.

CPU preparation must verify the complete original3,000context/query token bytes,
positions/ranges/digests and no truncation against admitted literal mentions,
all6000declared rates, retained data/prefix/partition identities and source closure.
Fresh-process preparation/admission of every supported profile must load no model
or MLX/numpy/transformers. Tokenizer audits may load the local tokenizer but no model.
Use a new study directory; preserve any partial preparation failure without retrying
or overwriting it. A corrected preparation requires separate evidence/identity.

## Sequence and validation gates

CPU preparation may proceed while already-declared studies run. Do not change or
interrupt their schedules. Wait for both the cosine and learned-evidence campaigns
to complete successfully and release owned resources before new model work. A
failed predecessor stops admission; preserve and investigate it. If any complete
predecessor is perfect/on-time, skip new training pending independent qualification.

Before model use, require this design's exact CI and all six source108c6a3 checks.
Then require this configuration's own real50versus25+restore+25 proof, including
deliberate perturbation, every loss/batch/clipping/effective rate and byte-identical
60parameters/120moments/PRNG. The existing original-data proof is not reusable.
A failed proof stops the study without hidden retry or candidate training.

After that proof, run fresh3,000updates and every original3,000request. Independently
audit original144/prior60/new regressions, withheld requests, every real token
digest/forward, declared15,000-row batch plan, every global-step rate, full state,
source/clock/time/owned-cleanup receipts and latency. Do not compare this15,000-row
sampler with the different12,000-row G/J prefix. Also compare completed outputs
with the37-error reference for diagnosis only; no score fusion or routing masks.

Use the unchanged TDR0024 budget screen: at least2,692exact and zero late/errors.
If eligible, execute only the fixed4,500/6,000complete-state continuations, each
followed by all original3,000requests and independent audits. They restore only
this study's own verified parameters/moments/PRNG. Otherwise defer the unexecuted
horizons without marking them passed. A perfect/on-time stage stops more training
pending independent qualification. Budget allocation never accepts a model.

Use one owned GPU experiment at a time under bounded shared authorization. Foreign
Python processes remain observations and are never stopped or exempted from the
source/time/clock/owned-cleanup controls. Original250ms request timers include all
tokenization/profile construction/padding/scoring/selection/IR work. No warmup,
hidden retry, cached/fused scores, phrase parser, gold-derived masks, default
remapping, answer repair, confidence fitting or private-bank predictions.

All failures remain failures. Known public development is not fresh held-out,
full30,000catalogue/native-host or independently calibrated complete-binding
qualification. Confidence/binding stay null, independentSamples0,qualified:false.
PR92draft/tasksopen; no model promotion, provider/voice/world action, merge,
publication or rollout. All actor flags off;90%/250ms/accuracy unchanged.
