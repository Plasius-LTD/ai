# Fixed parameter blends: completed failed probes

Task ai#72 / ai-game#154, under TDR0011. All three predeclared untrained parameter
interpolations completed the same first 60 original public requests, ten per
construction family. These are correlated debugging probes, not fresh language
or a complete-population qualification. All actor flags remain off.

| Profile | Exact intents / 60 | Wrong raw ACT | Deadline misses | Shared p95 |
| --- | ---: | ---: | ---: | ---: |
| B75 / F25 | 12 | 29 | 0 | 117.993 ms |
| B50 / F50 | 11 | 41 | 0 | 116.773 ms |
| B25 / F75 | 30 | 25 | 0 | 115.376 ms |

The same first 60 cases score B 29, F 36 and G 58 exact intents. No blend improves
on F or G; retain none. Zero misses on these small probes cannot qualify the
full 250 ms host deadline, and does not remove any semantic error.

All 180 IDs, complete packets, gold fields/intents and raw hashes independently
match the declared source. Exactly 180 observed backbone forwards, zero errors;
all source-integrity and owned-cleanup checks pass. No actual world dispatch,
private bank, confidence fit, warmup/retry/cache or checkpoint provenance repair.
Each runtime loads an explicitly untrained parameter mixture; original B/F
checkpoints stay unchanged. Low-rank cross terms remain as declared.

Study `7a4a2da289f229a73ec5f0620adf43fe5447c8311a151c56075b2220b704017c`.
Raw B75/F25 `8eb1cca5accdfed4729310cfaa7f02f6f46cbbf7865366f587f932ba2dc1d615`;
B50/F50 `77f1882e6feef62cb18abc35ae48bdc718f523758a51d313d22cff505fe3a0df`;
B25/F75 `dcbe50574689036a32cfc1f0c4fc69ad53896aca606313572fd6cdfe20b90142`.
Evidence manifest
`48df9ebefd06142c3d6dc55f311de0603010521a4a68a701b2d5cabb8a256cc4`.
Artifacts remain under output/semantic-parameter-blends-v1/execution-1; original
source paths are detached/locked at 2717ca6. Every failed profile is preserved.

No model or full-suite qualification, publication or rollout. The >=90%
independently calibrated complete-binding, full 250 ms, 100%-exact-clear and
zero-wrong raw action/target/dispatch gates remain unchanged.
