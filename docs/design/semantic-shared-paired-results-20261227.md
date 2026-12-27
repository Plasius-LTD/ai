# Shared paired comparison — 27 December 2026

Task ai72 / ai-game154 / Story site2614 / Feature2606.
**Completed; neither instruction variant improves overall accuracy.** No model
is qualified or promoted. These are60 known public requests per arm, ten per
family, with zero independent samples and no confidence fit.

The three serial v2 arms used the same f39c11a checkpoint and study SHA256
`4da3de02730810c2a25dda58f2458778de53089d496704d065d6e3254e0d76e7`.
All180 IDs, complete packets, gold fields/intents and raw hashes verified.
Each arm finished exit0 with60 observed backbone forwards, no recorded error,
post-run source integrity and successful owned cleanup. There was no warmup,
per-request retry or score cache. All15 sealed source files remain unchanged.

## Actual model results

| Measure | Control | Authorisation prefix | Full-field prefix |
| --- | ---: | ---: | ---: |
| Exact complete intent | 29/60 | 22/60 | 22/60 |
| All11 fields exact | 28/60 | 22/60 | 19/60 |
| Correct mode | 31/60 | 27/60 | 28/60 |
| Cancellations interpreted correctly | 0/10 | 0/10 | 1/10 |
| Selected-effect references exact | 0/10 | 0/10 | 0/10 |
| Indirect directive exact | 0/10 | 0/10 | 0/10 |
| Passive necessity exact | 9/10 | 5/10 | 4/10 |
| Historical report exact | 10/10 | 7/10 | 7/10 |
| Unspecified request exact | 10/10 | 10/10 | 10/10 |
| Requests missing250ms | 8 | 9 | 0 |
| Interpretation p50 | 108.124ms | 119.133ms | 137.651ms |
| Interpretation p95 | 363.463ms | 392.835ms | 177.819ms |
| Interpretation maximum | 445.053ms | 1526.122ms | 198.767ms |
| First cold request | 135.067ms | 142.890ms | 155.314ms |
| Input tokens/request | 1097–1152 | 1214–1269 | 1407–1462 |
| Total input tokens | 67238 | 74258 | 85838 |
| Generated tokens | 0 | 0 | 0 |

The authorisation prefix adds117tokens/request and full-field prefix310. The
full-field timing result does not compensate for incorrect interpretations or
establish a speed improvement: these are serial shared-resource observations,
not exclusive/interleaved performance trials. Request timing includes packing,
tokenization, field scoring/selection and intent assembly, excluding live
catalogue/target/authority/transport. The full host250ms gate remains unqualified.

## Other processes no longer veto progress

The control guard observed a separate known CPU-only Python sleep task while
all60 requests completed. The full-field arm observed up to three other
candidate processes and still completed. The authorisation arm observed zero.
There were no telemetry errors. Names do not prove GPU activity or exclusivity;
every run explicitly records shared mode/exclusiveResourceClaim:false. No other
process was stopped, filtered from the inventory or given a fictional CPU label.
At the final process check no Python workers remained.

## Decision and next experiment

Retain the unchanged control. Both inference-only prefixes lower complete-intent
accuracy and leave cancellation/reference failures, so neither is promoted or
combined as a winning fix. This tests instruction sensitivity of existing weights,
not the outcome of retraining with those instructions.

Next isolate training-language coverage: broaden clear permission, cancellation,
indirect-command and reference constructions while retaining original semantic
labels, menus, batch order/exposure and every original development request.
Use a new corpus/source identity and a fixed training run from the original base;
do not train development sentences, add runtime phrase rules or repair outputs.
New public debugging remains public; private calibration/final banks stay held.

All four stored actor flags were reread disabled/default-disabled/0%. The >=.90
independently calibrated complete binding, full250ms,100%-exact-clear and
zero-wrong raw-action/target/dispatch checks are unchanged. No paid provider,
voice, private-bank prediction, fit, world dispatch, release or rollout occurred.
The Analyst/full Digital Actor suite remains incomplete.
