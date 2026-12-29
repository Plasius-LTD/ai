# literal-cosine-training.v1 results (study prepared 28 December 2026)

Reported UTC: 2026-12-29T03:10:58.179838+00:00.

Tasks ai#72 / ai-game#154 and ai#93; Feature site#2606 / Story site#2614. ADR0017/TDR0034. All actor flags off; independently calibrated 90% confidence, full 250 ms deadline and accuracy gates unchanged.

Source `108c6a3` passed [CI52396356211](https://github.com/Plasius-LTD/ai/actions/runs/52396356211) and all 414 local CPU tests, types, lint, build, package and dependency checks before model execution. Actual combined LCOV covers every changed executable. The initial CPU rate-audit order-of-operations rejection remains preserved with zero model use. The separate v2 checker follows the declared t-first formula without a tolerance or runtime change. All older profiles remain unchanged; all context/query tokens equal admitted literal mentions.

Each source/profile/config requires its own real labelled profiled-loop 50-update reference versus 25+restore+25 proof before candidate training. This study passed every loss/batch/clipping comparison and byte-identical 60 parameters, 120 optimizer moments and PRNG, with deliberate pre-restore perturbation. That proof executed 100 new physical forwards; the resumed run also retained 25 historical records. This proves continuation, not semantic accuracy.

Candidate training starts fresh from the original base, using the original 12,000-row G corpus, learning rate 0.0001, batch size four and seed 17. Original factory, architecture, loss, nominal optimizer values, query choice order, every development packet/gold/menu and character knowledge remain. Effective rates follow the source-declared global-step cosine schedule, from0.0001atstep1to0.00001atstep6000, independent of worker horizon. Every rate is independently audited; this changes optimizer maths and is not fixed-rate equivalence. The declared profile is identical for training and inference. Declared later horizons restore only the complete verified parameters/moments/PRNG of this study; no weights from other failed candidates or cached predictions initialise it.

| Updates | Exact / 3,000 | Wrong ACT | Withheld clear | Other nonexact | Late / errors |
|---|---:|---:|---:|---:|---:|
| 3,000 | 2,893 | 87 | 20 | 0 | 0 / 0 |

| Updates | Original144 fixed | Original errors remaining | New regressions | Prior60 fixed | Prior regressions remaining |
|---|---:|---:|---:|---:|---:|
| 3,000 | 115 | 29 | 78 | 48 | 12 |

At 3,000 updates: p95 163.018084 ms; maximum 176.009458 ms. New physical training updates 3,000; historical committed prefix 0. Overlapping field errors: condition=11, duration=14, flow=11, forbidden=37, mode=20, reach=10, resource=48, shape=14, strength=24, target=20.

Weights SHA256: `ae70367c1cd8078f1e452a7016bd16f9ecddf6648bbd1a8603955c17da2d051c`.
Raw SHA256: `a3baf9d85bae6fffb7ebd60075fcc47e78518e658972943a1f99d6f29b1def85`.
Stage evidence SHA256: `7919b9cd7c8f9edf36b8b394d922df38eadacfcc9848b4a7b0a259439bf4c864` (36 files).

Completed stages account for 3,000 new physical training updates and 3,000 actual inference forwards. Historical prefixes are not counted as new computation. Every stage listed completed all original 3,000 requests with source/time/clock/owned-cleanup guards passing. Every batch ID matches the original G/J control prefix.

The independent audit checks unique IDs, unchanged original packets/golds, raw IR comparisons, the original144 failures/prior60 regressions/new regressions, field errors and actual forwards/latency. All 3,000 actual profiled token counts and SHA256 digests match their CPU-only predeclared audit. No truncation, warmup, hidden retry, score cache, phrase parser, gold-driven mask, default remapping or answer repair. All tokenisation/profile construction/padding/scoring/selection/IR work stays inside the request timer. Timings cover interpretation, not the full catalogue/target/native-host SLA.

No listed model passes acceptance or is promoted. Confidence/binding remain null, independentSamples zero and qualified false. Known public development is not fresh held-out, full30,000-action catalogue, native-host or independent complete-binding confidence qualification. PR92 remains draft and Tasks72/154/93 remain open. No provider, voice or world actions, merge, publication or rollout.

Outer study SHA256: `c9a9a9a00eab627ca492f56ea2cb4bf45c10b7e7ccf2a0c91fc1a973837643d4`.
Proof SHA256: `9c1dbd22e330cae09d5bf08a8f5172332a48d19a5ddcdd20e18cad3365bce47a`.
Final compatibility state SHA256: `d2ed53dd4154d7dfa653902d1d87fdee57f886b7c7e3b9bda23749a93b628320`.
Local evidence: `semantic-intent-ai/output/semantic-cosine-training-v2`.
