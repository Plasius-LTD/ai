# Binding convergence: full failed candidate

Task ai#72 / ai-game#154 / Story site#2614 / Feature site#2606. TDR0013.
The requested elimination of all wrong proposals is NOT complete. Keep all
actor flags off, model unqualified, PR#92 held/draft and tasks In Progress.

The fixed fresh-base 6,000-update run completed under its 75-minute shared
operator limit. Every first-3,000 batch ID and loss matches G exactly. No
warmstart, missing-state resume, early checkpoint choice or dataset change.
The original trainer/verifier/evaluator and proven bucket32 are reused.

All 3,000 original public requests were evaluated once; an independent check
confirms unchanged IDs, packets, gold fields/intents, actual single forwards
and exact-intent flags. These are known public debugging constructions, not
fresh held-out language or full-world qualification. No private bank/fit.

| Metric | G + bucket32 | 6,000 updates + bucket32 |
| --- | ---: | ---: |
| Exact intents | 2,692/3,000 | 2,856/3,000 (95.20%) |
| Wrong raw ACT proposals | 304 | 144 |
| Withheld clear requests | 4 | 0 |
| Deadline misses | 0 | 0 |

220 of the original wrong proposals and all four withheld cases become exact.
84 original wrong cases remain; 60 previously correct cases regress, producing
144 total wrong proposals. The regressions remain failures, not filtered cases.
All mode/unresolved decisions are correct. Remaining per-field errors: resource
58, prohibition56, target26, strength13, condition3 and shape3; cases overlap.
Additional convergence helps, but does not solve reliable binding. Do not treat
95.20% observed accuracy as independently calibrated >=90% binding confidence.

Padded interpretation p50/p95/max:130.289/135.593/145.870ms. Zero errors and
deadline misses across3,000observed forwards. No retries, warmups, cached-score
substitution, phrase-specific output repair or actual game dispatch. This is
shared-resource interpretation-only evidence, not a full native host/load SLA.
Training observed another candidate without stopping; GPU activity unmeasured.
Both phase guards report source integrity, successful owned cleanup and exit0.

Study:a3f3c66a5ff737431dc4a1208a1ecdbf68672718c85724311f5d949727a05db9.
Weights:7b43d1d454c47e6b89807d8a77fbb450a8cd689133ce6f090793197a7bbb4fb5.
Raw:169f6e6a7ead7568e7e757ff4e79a955a650f6bd22420ce4c535963ea476ae80.
Artifacts:output/semantic-binding-convergence-v1/execution-1. All old artifacts
and frozen source paths remain intact. Actual executable-source CI52228495740
passed for333b887 before model work;229TS+110CPU tests,94.31%real combined line
coverage/every changed source, types/lint/build/pack/audit passed locally.
Post-result doc CI requires separate verification after push.

The unchanged release gates still require100%-exact-clear and zero wrong raw
action/target proposals/dispatches, independently calibrated>=90%complete binding
and full250ms. Next work needs binding representation/learning improvements,
particularly exact resource/prohibition and target-policy preservation, with
regressions retained. No actor activation, paid provider/voice/world action,
package publication or merge. This result must not close the requested fix.
