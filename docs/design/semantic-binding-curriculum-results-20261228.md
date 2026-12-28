# Binding curriculum: full failed result

Task ai#72 / ai-game#154 / Story site#2614 / Feature site#2606. TDR0015.
The 144-error fix remains unfinished. Reject this candidate; retain the earlier
2,856/3,000 baseline. Keep PR92 held/draft, tasks open and all actor flags off.

The fresh second execution completed all 6,000 updates. Every batch identity
matches the earlier convergence control; all first 5,249 batch identities and
losses exactly reproduce the retained interrupted execution. No warmstart,
optimizer-state reconstruction, checkpoint selection or inference repair.
The first interruption remains preserved with no checkpoint or evaluation.

The training-language change retained 9,000 G rows verbatim and replaced 3,000
with binding compositions. Every label, menu, knowledge value, class count and
all development bytes stayed fixed. Original base/architecture/query/optimizer/
seed17/batch4 and 32-token future padding were reused. Source c61a4dc and exact
CI52257615784 passed before training; runtime source remained unchanged.

| Metric | Convergence baseline | Binding curriculum, 6,000 updates |
| --- | ---: | ---: |
| Exact intent | 2,856/3,000 | 2,807/3,000 (93.57%) |
| Wrong raw ACT proposals | 144 | 174 |
| Withheld clear requests | 0 | 19 |
| Deadline misses | 0 | 0 |
| Execution errors | 0 | 0 |

69 baseline errors become correct, 75 remain, and 118 previously correct cases
regress: 193 total failed interpretations. Of the prior 60 regressions, 36 become
correct and 24 remain. New failures are not excused by the recovered cases.
Per-field errors include resource87, prohibition62, target26, strength37 and
mode19; fields overlap across cases. Withheld clear requests remain failures.

All 3,000 original IDs, complete packets, gold fields/intents and observed
single forwards were independently audited. Exact-intent flags, full token
accounting, weights/raw hashes and all 6,000 batch identities were checked.
No rows, errors or late results were omitted. No private bank or confidence fit.
These are known public constructions, not fresh or independent held-out language.

Observed interpretation p50/p95/max:130.379/135.962/156.520ms. Shared-resource
measurements include complete tokenisation/scoring/selection/IR assembly, not
a full native catalogue/target/action host SLA. There were no warmups, retries,
score-cache substitutions or actual world dispatches. Observed accuracy is not
independently calibrated confidence; qualified:false throughout.

Both phase guards exited0 with source integrity and successful owned cleanup.
The independent clock observer ended normally and recorded no backward sample.
This does not identify the first interruption's cause or prove future clock
stability. Strict clock/source/time/owned-cleanup guards remain unchanged;
other Python candidates are observations, never vetoes or GPU-use attestations.

Study:8a566f9e72b627aa1b7baed90d7be34c861d29749251177d83bd9358ca6c0f94.
Weights:7ed8bfd4e5463bf47a4f6952d1500298225908b1125f3134d46d52cde767a181.
Raw:420a2ea7eafa13f4c215e368bd88f27121a4fff6ba28afc2d5aea0c035f349c2.
Artifacts:output/semantic-binding-curriculum-v1/execution-2, with full case lists,
training audit, clock observations and evidence manifest. Execution1, all prior
models/failures and physical source paths stay intact.

TDR0016's intermediate 4,500-update candidate was declared and CPU/source-CI
verified before this result. Source dd9b1ad/CI52274992015,229TS+120CPU tests,
94.52%real combined line coverage/all changed executables, types/lint/build/pack/
audit passed. Its model run follows this completed evaluation serially; only
planned update count differs. No incomplete 5,249-step state is used. Every
executed candidate evaluates the full original population and unchanged gates.

Independently calibrated>=90% complete binding, full250ms,100%-exact-clear and
zero-wrong raw proposal/dispatch remain. No paid provider, voice, world action,
merge, publication or rollout. Model/full-suite qualification remains open.
Result-document CI is checked after its own push; source CI does not qualify
this failed model.
