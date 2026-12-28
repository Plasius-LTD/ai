# Additive retained-rate model results, 28 December 2026

Tasks ai#72 / ai-game#154 and ai#93; Feature site#2606, Story site#2614; TDR0022/TDR0024. All actor flags remain off. The independently calibrated 90% confidence requirement, full 250 ms deadline and accuracy checks are unchanged.

Source `663f161` passed [CI52318055783](https://github.com/Plasius-LTD/ai/actions/runs/52318055783) before model use. Its own real unmodified original 50-update run versus 25+restore+25 passed: every loss, batch, clipping record and all 60 parameters, 120 optimizer moments and current PRNG state matched, including deliberate pre-restore perturbation. This validates continuation, not semantic accuracy.

The experiment starts fresh from the original base and retains every original 12,000-row G training record byte-for-byte, adding 3,000 authored binding examples. It uses learning rate 0.0001, batch size four, seed 17, the original factory, query encoding and other optimizer settings, with no input prefix. Development requests, golds, menus and character knowledge remain unchanged.

| Updates | Exact / 3,000 | Wrong ACT | Withheld clear | Other nonexact | Late / errors |
|---|---:|---:|---:|---:|---:|
| 3,000 | 2,787 | 183 | 30 | 0 | 0 / 0 |
| 4,500 | 2,889 | 93 | 18 | 0 | 0 / 0 |
| 6,000 | 2,442 | 558 | 0 | 0 | 0 / 0 |

| Updates | Original 144 fixed | Original errors remaining | New regressions | Prior 60 fixed | Prior regressions remaining |
|---|---:|---:|---:|---:|---:|
| 3,000 | 85 | 59 | 154 | 43 | 17 |
| 4,500 | 115 | 29 | 82 | 52 | 8 |
| 6,000 | 101 | 43 | 515 | 48 | 12 |

At 3,000 updates: p95 135.481542 ms; maximum 145.129834 ms. New physical training updates: 3,000; historical committed prefix: 0. Overlapping field-error counts: condition=2, duration=26, flow=16, forbidden=57, mode=30, reach=21, resource=91, shape=48, strength=65, target=26, unresolved=1.

Weights SHA256: `3f1617fda406b9ce1d3226aa99454cc807eeb3c80649863a75d280e04a34a196`.
Raw SHA256: `b65a00013b3b37c39018f60b9815163a0bbe0caf0e1dc3a59a99318309044103`.
Stage evidence manifest SHA256: `886fdb60fc6ac1bf513df1274fad15d7a6c010add0d952b6dafc2e6e4de230ac` (38 files).

At 4,500 updates: p95 135.574667 ms; maximum 145.664333 ms. New physical training updates: 1,500; historical committed prefix: 3,000. Overlapping field-error counts: condition=1, duration=4, flow=8, forbidden=52, mode=18, reach=8, resource=32, shape=12, strength=18, target=20.

Weights SHA256: `55e01cbfeccc12f2e608c5c701a1dd741def51d80e325e250044702374d46f83`.
Raw SHA256: `afd17ac8ade5a7ddd6ee87f87bd7a5b291c039982aa637897c03a060e6037a85`.
Stage evidence manifest SHA256: `cef7790e0ec77d6d0cec3eebc7256348662afdac61ce5d18b1cd03afedc9563c` (34 files).

At 6,000 updates: p95 135.499292 ms; maximum 144.866042 ms. New physical training updates: 1,500; historical committed prefix: 4,500. Overlapping field-error counts: condition=1, duration=76, flow=94, forbidden=130, mode=464, reach=63, resource=300, shape=285, strength=76, target=67.

Weights SHA256: `fe58b841f72641a3c7aa22560a197b6e4243c94c3e36b5148bed5640f624ca53`.
Raw SHA256: `1278ab4fb0123e374e066fed725d283557f4009ae1d171053440510749c8e46a`.
Stage evidence manifest SHA256: `424caeb901d334bf614603b4c719af226ddf9ec6c72cce0beeb6b2e2d438ad69` (34 files).

Across the three stages, 6,000 new physical training updates and 9,000 actual inference forwards executed. Historical prefixes are not counted as new computation. Each stage completed all 3,000 original cases and passed both execution guards with exitCode 0, sourceIntegrityAfter true and cleanupSucceeded true. Every batch matches the declared 15,000-row additive plan.

The independent audit checks unique IDs, unchanged packets and golds, every raw IR comparison, the original 144 failures, prior 60 regressions, newly broken cases, field errors, actual forwards, elapsed times and timeouts. Full-state continuation follows only completed failed stages. No partial result selection or post-processing changes any prediction.

Tokenisation, padding, scoring, selection and IR assembly remain inside the unchanged timer. Original packets and actual token/padding counts are retained without truncation. These are interpretation timings, not the complete catalogue/target/native-host dispatch SLA. Confidence and binding remain null; independentSamples is zero and qualified is false. No warmup, hidden retry, score cache, default remapping, phrase rules or private-bank predictions were used.

No stage passes acceptance or is promoted. These are known public development results, not fresh held-out, full 30,000-action catalogue, native-host or independently calibrated complete-binding confidence qualification. The original J reference remains 2,856 exact with 144 wrong proposals, including 60 regressions. Separate mentions-only and direct-query controls follow only after complete owned cleanup and their own exact source CI and real continuation proofs. PR92 remains draft; Tasks72/154/93 remain open. No provider, voice or world actions, merge, publication or rollout occurred.

Local evidence: `semantic-intent-ai/output/semantic-additive-control-v1`.

Outer study SHA256: `45f40c242b536555287328e2250d11cd26d63bcb4f0a73b5fecf11005a510a4c`.
Proof SHA256: `c5ad826c51fdbcb9e64457d67b79e6300da917d257ddd1952306e802fdf4bca4`.
Closed-sequence evidence SHA256: `d2d5be3c6550eee936cb4a6017c90f4bea63028a89290202dccb1ee75eadbce9` (203 files).
