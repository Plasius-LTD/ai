# field-typed-heads.v1 model results, 28 December 2026

Tasks ai#72 / ai-game#154 and ai#93; Feature site#2606 / Story site#2614. ADR0016 and TDR0029/TDR0030/TDR0031. All actor flags off; independently calibrated 90% confidence, full 250 ms deadline and accuracy gates unchanged.

Source `283017d` passed [CI52374045169](https://github.com/Plasius-LTD/ai/actions/runs/52374045169) and all 403 local CPU tests, types, lint, build, package and dependency checks before model execution. Actual combined LCOV covers every changed executable. Earlier profile admission failures remain preserved. This distinct architecture retains every original token sequence and routes heads using host field metadata only, with unchanged source guards.

Each source/profile/config requires its own real labelled profiled-loop 50-update reference versus 25+restore+25 proof before candidate training. This study passed every loss/batch/clipping comparison and byte-identical 100 parameters, 200 optimizer moments and PRNG, with deliberate pre-restore perturbation. That proof executed 100 new physical forwards; the resumed run also retained 25 historical records. This proves continuation, not semantic accuracy.

Candidate training starts fresh from the original base, using the retained15,000-row additive corpus, learning rate 0.0001, batch size four and seed 17. The original backbone/LoRA factory, grouped loss, optimizer settings, query choice order and every development packet/gold/menu/knowledge context remain. Eleven independent field heads are an explicitly changed architecture; no unprofiled original-maths equivalence is claimed. The declared profile is identical for training and inference. No failed weights or predictions are reused.

| Updates | Exact / 3,000 | Wrong ACT | Withheld clear | Other nonexact | Late / errors |
|---|---:|---:|---:|---:|---:|
| 3,000 | 2,747 | 224 | 29 | 0 | 0 / 0 |
| 4,500 | 2,294 | 683 | 23 | 0 | 0 / 0 |
| 6,000 | 2,770 | 195 | 35 | 0 | 0 / 0 |

| Updates | Original144 fixed | Original errors remaining | New regressions | Prior60 fixed | Prior regressions remaining |
|---|---:|---:|---:|---:|---:|
| 3,000 | 72 | 72 | 181 | 40 | 20 |
| 4,500 | 85 | 59 | 647 | 40 | 20 |
| 6,000 | 83 | 61 | 169 | 40 | 20 |

At 3,000 updates: p95 136.298042 ms; maximum 144.530417 ms. New physical training updates 3,000; historical committed prefix 0. Overlapping field errors: condition=46, duration=26, flow=16, forbidden=77, mode=29, reach=22, resource=98, shape=30, strength=48, target=34.

Weights SHA256: `28fd0bf6b20e8f38475d41735f79e55d72627fac02f7fb8a2a195b7abb4ea21a`.
Raw SHA256: `58314eed83d34e5e2549fce28515539a8d99fd8e55ca01de203ca24e60a73ea7`.
Stage evidence SHA256: `b310743577bced31596606f51b903febb1c714fa0557615193cb156c92aa5afe` (36 files).

At 4,500 updates: p95 135.960291 ms; maximum 142.432042 ms. New physical training updates 1,500; historical committed prefix 3,000. Overlapping field errors: condition=26, duration=91, flow=112, forbidden=472, mode=521, reach=90, resource=406, shape=325, strength=191, target=359.

Weights SHA256: `1aa0bd4804a2c0c08d5041be708d53f670f2d4ab1ad386d6acb8110149e55efd`.
Raw SHA256: `8e94189df11526fc13666763d7b1afe4c55703a9b0161f1e32536507911ca3b3`.
Stage evidence SHA256: `8828197220a424146fc790d3962ae4ca7d7286147288dfb19e24784109d9adb5` (32 files).

At 6,000 updates: p95 135.919458 ms; maximum 143.747000 ms. New physical training updates 1,500; historical committed prefix 4,500. Overlapping field errors: condition=41, duration=4, flow=18, forbidden=42, mode=35, reach=3, resource=106, shape=6, strength=20, target=22.

Weights SHA256: `b6d9727b7d9e81e8d3c8b9c6c7bcba1dfae0ac8299139b784cb1e8efa9a56174`.
Raw SHA256: `8b4abe4116548c6e37bba28e197e135d9063f389b5f3f892db7a16f2019142c1`.
Stage evidence SHA256: `08dfd0007631ec0c5bee704b23d3c507600d5a317977c0493025d85bc742e92d` (32 files).

Completed stages account for 6,000 new physical training updates and 9,000 actual inference forwards. Historical prefixes are not counted as new computation. Every stage listed completed all original 3,000 requests with source/time/clock/owned-cleanup guards passing. Every batch ID matches the declared15,000-row additive plan; it is not the12,000-row G sampler prefix. All real stage checkpoints have the declared100trainable tensors, including44head tensors, and301complete state tensors. The independent audit verifies every host field-routing ID/group against original packets and the CPU audit.

The independent audit checks unique IDs, unchanged original packets/golds, raw IR comparisons, the original144 failures/prior60 regressions/new regressions, field errors and actual forwards/latency. All 3,000 actual profiled token counts and SHA256 digests match their CPU-only predeclared audit. No truncation, warmup, hidden retry, score cache, phrase parser, gold-driven mask, default remapping or answer repair. All tokenisation/profile construction/padding/scoring/selection/IR work stays inside the request timer. Timings cover interpretation, not the full catalogue/target/native-host SLA.

No listed model passes acceptance or is promoted. Confidence/binding remain null, independentSamples zero and qualified false. Known public development is not fresh held-out, full30,000-action catalogue, native-host or independent complete-binding confidence qualification. PR92 remains draft and Tasks72/154/93 remain open. No provider, voice or world actions, merge, publication or rollout.

Outer study SHA256: `521603e19613e9b4b09ab38cd3d885d6643b6658cd23835445f3a98fdf38fb96`.
Proof SHA256: `a0c93a8f73a2ee2d632eb8a1e1a9dbe9c6b542ac8adb1f98375ada3624e1da53`.
Final compatibility state SHA256: `a09314b0d893e67cb982183b95a8bdc1cb3baeadaa69ab3c25c9a64ae8231467`.
Local evidence: `semantic-intent-ai/output/semantic-field-heads-additive-v1`.
