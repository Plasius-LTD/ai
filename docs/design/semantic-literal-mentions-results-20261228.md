# literal-mentions.v1 model results, 28 December 2026

Tasks ai#72 / ai-game#154 and ai#93; Feature site#2606 / Story site#2614. TDR0025/0026 and TDR0027. All actor flags off; independently calibrated 90% confidence, full 250 ms deadline and accuracy gates unchanged.

Source `3cf92b1` passed [CI52344852581](https://github.com/Plasius-LTD/ai/actions/runs/52344852581) and all 387 local CPU tests, types, lint, build, package and dependency checks before model execution. Actual combined LCOV covers every changed executable. The v1 fresh-process admission failure and dependent queue stop remain preserved with zero model use. This new v2 study corrects admission order without changing the source guard or any encoded token sequence.

Each source/profile/config requires its own real labelled profiled-loop 50-update reference versus 25+restore+25 proof before candidate training. This study passed every loss/batch/clipping comparison and byte-identical 60 parameters, 120 optimizer moments and PRNG, with deliberate pre-restore perturbation. That proof executed 100 new physical forwards; the resumed run also retained 25 historical records. This proves continuation, not semantic accuracy.

Candidate training starts fresh from the original base, using the original 12,000-row G corpus, learning rate 0.0001, batch size four and seed 17. Original factory, architecture, loss, optimizer settings, query choice order, every development packet/gold/menu and character knowledge remain. The declared profile is identical for training and inference. No failed weights or predictions are reused.

| Updates | Exact / 3,000 | Wrong ACT | Withheld clear | Other nonexact | Late / errors |
|---|---:|---:|---:|---:|---:|
| 3,000 | 2,739 | 164 | 60 | 37 | 0 / 0 |

| Updates | Original144 fixed | Original errors remaining | New regressions | Prior60 fixed | Prior regressions remaining |
|---|---:|---:|---:|---:|---:|
| 3,000 | 103 | 41 | 220 | 42 | 18 |

At 3,000 updates: p95 162.446333 ms; maximum 174.603125 ms. New physical training updates 3,000; historical committed prefix 0. Overlapping field errors: condition=59, duration=18, flow=12, forbidden=71, mode=77, reach=37, resource=49, shape=24, strength=56, target=44, unresolved=20.

Weights SHA256: `cf0007eb68ab69b529b1ae9e23ca2e584bba5cff409ad20d71cc4da64b723627`.
Raw SHA256: `02c85e7aa66a34741d65e42d56bb35a490c2ed3ac03f3e2bc79706189a31a717`.
Stage evidence SHA256: `c9c36175890df750abcc98854f2ea5b1f7e506347754eb7ace4c6a844e0c0ee1` (36 files).

Completed stages account for 3,000 new physical training updates and 3,000 actual inference forwards. Historical prefixes are not counted as new computation. Every stage listed completed all original 3,000 requests with source/time/clock/owned-cleanup guards passing. Every batch ID matches the original G/J control prefix.

The independent audit checks unique IDs, unchanged original packets/golds, raw IR comparisons, the original144 failures/prior60 regressions/new regressions, field errors and actual forwards/latency. All 3,000 actual profiled token counts and SHA256 digests match their CPU-only predeclared audit. No truncation, warmup, hidden retry, score cache, phrase parser, gold-driven mask, default remapping or answer repair. All tokenisation/profile construction/padding/scoring/selection/IR work stays inside the request timer. Timings cover interpretation, not the full catalogue/target/native-host SLA.

No listed model passes acceptance or is promoted. Confidence/binding remain null, independentSamples zero and qualified false. Known public development is not fresh held-out, full30,000-action catalogue, native-host or independent complete-binding confidence qualification. PR92 remains draft and Tasks72/154/93 remain open. No provider, voice or world actions, merge, publication or rollout.

Outer study SHA256: `25d53a81e7e221ac10b29e58b35ea05fe8b26aabe7c21e3a6515b2e9cd823ae1`.
Proof SHA256: `eed7c9cb2fa80c9d7a826c9c40fe1b7c6ee31ac73b1afe5c0b51e0caa9a4cd87`.
Final compatibility state SHA256: `2ffbebb047a2e06fa9b7ba1eb9ed2fc1b95a41b51e4a93b8f25c04a164d80631`.
Local evidence: `semantic-intent-ai/output/semantic-literal-mentions-v2`.
