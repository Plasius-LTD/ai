# Generic known-literal index preparation

Task ai#72 / ai-game#154, Feature site#2606, Story site#2614; TDR0023 designafc05d1
preceded implementation. All actor flags off; 90%/250ms/accuracy unchanged.

`literal_index.py` constructs metadata from the original visible context: every
occurrence of protocol candidate strings, visible resource identities and
target-policy keys, with registered identity and original text/code-point offsets.
Whole-token case-insensitive literal matching escapes all identity strings. It
preserves overlapping identities and repeated mentions. No semantic roles, output
fields, authority, aliases, properties, golds, hidden facts or prior scores are
selected or inferred. In particular, an exclusion remains a mention for the model
to interpret; the index does not choose which resource is requested or forbidden.

The separately declared `literal-index.v1` profile adds the static role definitions
and a header labelling the list untrusted metadata. The existing field-context.v1
default remains byte-identical. Only context encoding changes; internal choice
queries and original raw packets/golds/menus/knowledge remain unchanged. Both
training and inference use the same stateless tokenizer view; all indexing,
encoding, padding, scoring, selection and IR assembly stay inside the original
request timer. Actual profile/token digests and counts remain in raw accounting.
Malformed context/vocabulary/declarations are rejected, never truncated or repaired.

CLI: `role_training.py prepare --input-profile literal-index.v1` with the existing
sealed G6,000/rate0.0001parent. Choose the profile only during preparation; run/
evaluate bind it through the immutable study, not an override. Same original G
data/base/factory/query/maths, batch4/seed17, optimizer0.0001, maxTokens4096 and
fixed3000/4500/6000horizons. No failed weights are warmstarted.

The first metadata attempt was blocked by the existing conflicting-module guard:
the preparation wrapper imported local protocol before frozen dependency admission.
No outer study or model was loaded. Preserve semantic-literal-index-v1/
preparation-failure.json. Correct the wrapper's import order without changing the
guard; prepare a new immutable semantic-literal-index-v2 tree.

The successful CPU-only real-tokenizer audit covers every original3,000request:
maximum1,704tokens,353–560added per request, mean430.418667added, all complete
below4,096, truncated0/modelLoads0/modelCalls0. This proves fit, not model latency
or accuracy. Exact token digests are preserved independently for later comparison.
Outer study SHA:ab64378bf5ecfd9b09b33fc29c8ef1d447b7a4db7d1d3a91d426b3b4ef75781b.
Profile text SHA:50edc3e0c93ad132b425a39a649cf9840c752a23c8ee41561a60c7d3c685e3d9.
Bound sources33; independentSamples0/qualified:false. Local evidence lives under
semantic-intent-ai/output/semantic-literal-index-v2.

Requirements-first tests failed before implementation, then passed. Full local
checks pass229TypeScript+146semantic+7resource CPU tests, public/research types,
lint, dual build, package policy and runtime audit. Both profiles retain every
original3,000-row population in CPU contract tests; these stubs are not model
accuracy evidence. Actual combinedLCOV4,206/4,406lines(95.46%),
2,159/2,609branches(82.75%),588/620functions(94.84%); every changed executable
is present, with100% lines in the three changed profile/controller executables.
Exact pushed-source CI is still required before model use.

Wait for complete owned TDR0021/TDR0022 sequences and cleanup; if either passes
fully, skip further candidate work and address independent qualification. Otherwise
require this exact source/config/profile's own explicitly labelled profiled-loop50
versus25+restore+25 proof. Every loss/batch/clipping value and all final parameters/
moments/PRNG must match, including deliberate pre-restore perturbation. Never
substitute an old proof. Only then admit fresh3000training and all original3000
raw requests, auditing original144/prior60/new regressions before continuation.

Keep75/20/10minute shared caps, strict source/clock/time/owned cleanup and GPU
serialization; foreign processes remain observations, never vetoes. No runtime
phrase rules, gold-driven masks, defaults remapping, output repair, score fusion/
cache, warmup, hidden retry, private-bank prediction, confidence fit, provider/
voice/world actions, promotion, merge/publication/rollout. No literal-index model
has executed during preparation. Known public success would not establish fresh
held-out/full30,000/native-host/calibrated complete-binding qualification. PR92
and qualification tasks remain open; actor flags disabled/default-disabled/0%.
