# Direct field/value query preparation

Task ai#72 / ai-game#154, Feature site#2606, Story site#2614; TDR0026 design41f35e5
preceded code. All actor flags off; >=90%confidence/full250ms/accuracy unchanged.

The separately declared field-value-query.v1 profile preserves the original context
encoding byte-for-byte and retains every supplied field/choice/order. It encodes
each internal `Field resource: <value>. Correct?` segment as `\nresource=<value>`,
so the existing head scores its final complete value token. Query position changes
are explicit; this is not called an identical-score control. No player phrase is
interpreted, no candidate selected or masked, and no answer repaired. Context has
no added role definitions, mention index or hidden knowledge. All three older
profile declarations/encoding stay unchanged.

Same stateless view for training/inference, original raw packets/golds/knowledge/
menus, original G data/base/factory/architecture/maths/batch4/seed17/optimizer0.0001,
maxTokens4096 and fixed3000/4500/6000horizons. All query encoding/padding/scoring/
selection/IR work stays inside250ms, with actual token counts/digests recorded
separately. Choose only during immutable preparation via
`role_training.py prepare --input-profile field-value-query.v1`; run/evaluate
use the sealed study. Unknown/changed declarations, policies and fields reject.

CPU-only real-tokenizer audit covers every original3,000request: exactly270fewer
tokens per input, max887tokens, truncated0/modelLoads0/modelCalls0. Complete
original context and candidate values remain; no truncation or scope reduction.
This proves token fit, not inference latency or semantic accuracy. Local evidence:
semantic-intent-ai/output/semantic-value-query-v1, including original per-row
actual-token digests for later independent comparison.
Outer file SHA:439447bb8d9b882a7adc8540f5e3382c9d10b3bec5a46e93c84eaac6aabcf4c0.
Context-prefix text SHA:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855.
Query policy:field-equals-value.v1. Bound sources33; qualified:false.

Requirements-first tests failed before implementation, then passed. Full local
checks pass229TypeScript+149semantic+7resource CPU tests, types, lint, dual build,
package policy and runtime audit. Every profile retains all3,000original rows in
CPU contract tests; these stubs are not model-quality evidence. Actual combined
LCOV4,211/4,411lines(95.47%),2,162/2,613branches(82.74%),588/620functions(94.84%);
every changed executable is present. Exact pushed-source CI remains required.

After complete selected additive TDR0022 and mentions TDR0025stages/owned cleanup,
if neither fully passes, require this exact source/config/query profile's own
labelled profiled-loop50 versus25+restore+25 real proof, with deliberate PRNG
perturbation. Every loss/batch/clipping value and all parameters/moments/key must
match before fresh3000training from the original base. Never warmstart failed
weights or reuse another profile's proof. Full3000raw requests, original144/prior60
and new-regression audit precede unchanged TDR0024allocation to4500/6000.

Keep75/20/10minute shared caps, strict source/clock/time/owned cleanup, no owned
GPU overlap and foreign-process observation. No phrase rules, gold-driven masks,
defaults remapping, output repair, score fusion/cache, warmup, hidden retry,
private-bank prediction, confidence fit, provider/voice/world action, promotion,
merge/publication/rollout. No query-profile model has executed during preparation.
IndependentSamples0/qualified:false. Known public success is not fresh held-out/
full30,000/native-host/calibrated complete-binding qualification. PR92/tasks stay open.
