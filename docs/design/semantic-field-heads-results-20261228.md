# field-typed-heads.v1 model results, 28 December 2026

Tasks ai#72 / ai-game#154 and ai#93; Feature site#2606 / Story site#2614. ADR0016 and TDR0029/TDR0030. All actor flags off; independently calibrated 90% confidence, full 250 ms deadline and accuracy gates unchanged.

Source `283017d` passed [CI52374045169](https://github.com/Plasius-LTD/ai/actions/runs/52374045169) and all 403 local CPU tests, types, lint, build, package and dependency checks before model execution. Actual combined LCOV covers every changed executable. Earlier profile admission failures remain preserved. This distinct architecture retains every original token sequence and routes heads using host field metadata only, with unchanged source guards.

Each source/profile/config requires its own real labelled profiled-loop 50-update reference versus 25+restore+25 proof before candidate training. This study passed every loss/batch/clipping comparison and byte-identical 100 parameters, 200 optimizer moments and PRNG, with deliberate pre-restore perturbation. That proof executed 100 new physical forwards; the resumed run also retained 25 historical records. This proves continuation, not semantic accuracy.

Candidate training starts fresh from the original base, using the original 12,000-row G corpus, learning rate 0.0001, batch size four and seed 17. The original backbone/LoRA factory, grouped loss, optimizer settings, query choice order and every development packet/gold/menu/knowledge context remain. Eleven independent field heads are an explicitly changed architecture; no unprofiled original-maths equivalence is claimed. The declared profile is identical for training and inference. No failed weights or predictions are reused.

| Updates | Exact / 3,000 | Wrong ACT | Withheld clear | Other nonexact | Late / errors |
|---|---:|---:|---:|---:|---:|
| 3,000 | 2,673 | 298 | 29 | 0 | 0 / 0 |

| Updates | Original144 fixed | Original errors remaining | New regressions | Prior60 fixed | Prior regressions remaining |
|---|---:|---:|---:|---:|---:|
| 3,000 | 67 | 77 | 250 | 40 | 20 |

At 3,000 updates: p95 138.302166 ms; maximum 155.304792 ms. New physical training updates 3,000; historical committed prefix 0. Overlapping field errors: condition=49, duration=27, flow=68, forbidden=90, mode=29, reach=25, resource=113, shape=29, strength=55, target=57.

Weights SHA256: `f12d8f787f97d28f11ccac32d3efd28a08eb58d320ea78990a2d45d16116be26`.
Raw SHA256: `79e87ac764829377af1c709a829935273e594f4e3d0e7c5590512b744a405d65`.
Stage evidence SHA256: `53aeebb82fc6f42522f3d9fec293de8ebf760c5cb3516d5eaeff1d73a8b11626` (36 files).

Completed stages account for 3,000 new physical training updates and 3,000 actual inference forwards. Historical prefixes are not counted as new computation. Every stage listed completed all original 3,000 requests with source/time/clock/owned-cleanup guards passing. Every batch ID matches the original G/J control prefix. All real stage checkpoints have the declared100trainable tensors, including44head tensors, and301complete state tensors. The independent audit verifies every host field-routing ID/group against original packets and the CPU audit.

The independent audit checks unique IDs, unchanged original packets/golds, raw IR comparisons, the original144 failures/prior60 regressions/new regressions, field errors and actual forwards/latency. All 3,000 actual profiled token counts and SHA256 digests match their CPU-only predeclared audit. No truncation, warmup, hidden retry, score cache, phrase parser, gold-driven mask, default remapping or answer repair. All tokenisation/profile construction/padding/scoring/selection/IR work stays inside the request timer. Timings cover interpretation, not the full catalogue/target/native-host SLA.

No listed model passes acceptance or is promoted. Confidence/binding remain null, independentSamples zero and qualified false. Known public development is not fresh held-out, full30,000-action catalogue, native-host or independent complete-binding confidence qualification. PR92 remains draft and Tasks72/154/93 remain open. No provider, voice or world actions, merge, publication or rollout.

Outer study SHA256: `ab4bead7c59a78843d23ed185cde62a88533888ec66935bd651dbc3810615d1f`.
Proof SHA256: `17ca957b2f35ae7b8c369f909c99d0cee6cdbb316b6189504da2585758286722`.
Final compatibility state SHA256: `7b4510ae0354ba3aa2a5bacbfd289cf8523b348cbb3a18d75e6353ecd8836e83`.
Local evidence: `semantic-intent-ai/output/semantic-field-heads-v2`.
