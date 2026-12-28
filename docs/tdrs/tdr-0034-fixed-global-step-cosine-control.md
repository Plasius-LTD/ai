# TDR0034: Fixed global-step cosine learning-rate control

- Status: Accepted for prospective preparation and bounded research.
- Date: 28 December 2026.
- Work: ai#72 / ai-game#154 and ai#93; Feature site#2606 / Story site#2614.
- Architecture: ADR0017; all four actor flags off;90%/250ms/accuracy unchanged.

## Evidence and timing

Completed fixed-rate scalar/additive/mentions controls fluctuate across horizons;
the paired additive field-head control drops from2,747to2,294exact with no late/
error rows. Its declared6,000continuation is training, before any6,000development
inference, when this decision is recorded. TDR0031/0032/0033 finish unchanged.
CPU preparation may proceed without competing owned GPU workloads.

## Controlled intervention

Add opt-in literal-cosine-training.v1. Context/query bytes are exactly the existing
literal-mentions.v1 profile; original scalar head/backbone/LoRA,12,000-row G data,
seed17,batch4,loss,choices and all original3,000development packets/golds remain.
Start fresh from the original pretrained base, never failed weights.

Bind a fixed cosine schedule to the profile: global step1rate0.0001,step6,000rate
0.00001,6000total steps. At each integer step s in[1,6000], let t=(s-1)/5999 and
rate=0.00001+(0.0001-0.00001)*(1+cos(pi*t))/2. No warmup or extra model execution.
It is independent of worker horizon, including50/25compatibility and3,000/4,500/
6,000stages. Never restart decay after restore or compress it to the current target.
Nominal optimizer settings remain bound; only a copied effective learningRate
changes when calling the original AdamW function through a local dependency facade.
Record effectiveLearningRate in every update journal. All other optimizer maths,
clipnorm/decay/betas/epsilon/gradients and tensor geometry remain unchanged.

No mutable scheduler state:60parameters/120moments/PRNG181state tensors remain.
Full-state config already includes the entire input profile, excluding only the
worker horizon; verify the schedule is therefore in every exact contract. Reject
changed/missing declarations, noninteger/bool/out-of-range steps or nonfinite/
wrong optimizer values before calling AdamW. No source/global/config mutation.

## Requirements-first validation

Tests must fail before implementation for the unsupported profile. Verify rate
endpoints, interior formula and strictly decreasing trajectory, invalid inputs,
original AdamW composition/bias correction/clipping and unchanged nominal config.
Compare a pure numeric uninterrupted50 versus25+restored25trajectory across all
parameters/moments/rates, with deliberate unrelated state perturbation; distinguish
this CPU contract check from the required real model proof. Assert factory/head/
training data/old profiles unchanged, identical literal context/query tokens,
source/CLI sealing, schedule identity in contracts and exact resumed global steps.

Run all package/research tests/types/lint/build/pack/runtime audit and actual
combinedLCOV>=80 with every changed executable. Separately prepare/verify all seven
profiles in fresh CPU processes with zero model imports. Audit every original
3,000real-tokenizer sequence/position/digest against admitted literal mentions;
no truncation or new tokenizer. Freeze clean source/study; exact sourceCI before
any model use. No dependency or public package API change.

After TDR0031/0032/0033 complete and release owned resources, stop if a predecessor
is perfect/on-time pending independent qualification. Otherwise this exact new
source/profile/config needs its own real labelled50 versus25+restore+25proof after
deliberate PRNG perturbation, checking every loss/batch/clipping/effective rate and
all60parameter/120moment/PRNG bytes. Only success permits fresh3,000training and all
original3,000inference/audit. Apply unchanged2692exact/zero late/errors training-
budget screen before fixed4,500/6,000full-state continuations. Audit every original
144failure/prior60/new-regression/withheld/latency at each horizon. Budget eligibility
never accepts a model; unexecuted horizons never count as passed.

Keep bounded shared budgets, strict source/clock/time/owned-cleanup and actual
forward accounting, no owned GPU overlap and foreign-process observation. All
profile/tokenisation/padding/scoring/selection/IR work remains inside the original
250msrequest timer. No inference warmup, hidden retry, score cache/fusion, per-case
mask, default remapping, output repair, confidence fitting, private-bank prediction,
provider/voice/world action, failed-model promotion, merge, publication or rollout.

Known public development is not freshheldout/full30,000catalogue/nativehost or
calibrated complete-binding qualification. confidence/binding null,independentSamples0,
qualified:false; PR92draft/tasksopenInProgress. Allflags off/90%/250ms/accuracy stay.
