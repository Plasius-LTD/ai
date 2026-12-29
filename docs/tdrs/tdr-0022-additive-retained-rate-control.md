# TDR0022: Add binding coverage at the retained learning rate

Task ai#72 / ai-game#154, Feature site#2606, Story site#2614; support ai#93.
Design precedes implementation. All actor flags off, >=90% confidence, full250ms,
accuracy checks and source/clock/time/owned-cleanup safeguards stay unchanged.

The replacement binding corpus lost original training coverage and regressed.
TDR0019 prepared an additive15,000-row corpus retaining all12,000G rows verbatim
and appending3,000authored binding compositions, but paired it with rate0.0002.
The completed G-rate stages do not improve the retained0.0001 model. Isolate the
data addition at the original0.0001 rate rather than conflating it with a higher
rate. Do not reinterpret the prepared0.0002 study or its immutable sources.

Reuse the existing additive corpus byte-for-byte, language-trial preparation,
original base/factory/query/loss/AdamW/evaluator, exact-state runner and shared
resource guard. Extend the new isolated runner's declared rate admission only:
0.0002 remains the existing route;0.0001 is accepted only for an explicitly
source-bound public-additive-binding.v1/additive-binding manifest declaring
15,000training rows. Keep original development bytes/golds/menus/knowledge, batch4,
seed17, other optimizer fields, maxTokens4096 and fixed3000/4500/6000 horizons.
The complete corpus is independently verified during preparation; no failed
checkpoint is warmstarted. No field-role prefix in this isolated data-only arm.

Tests first: accept the exact additive declaration at0.0001; reject wrong/missing
version/variant/count, other rates, non3000parent horizon and type coercions.
Retain all old0.0002 contracts. Pin source, data/base/config and declaration before
imports/execution. Full CPU tests/types/lint/build/package/audit and real combined
LCOV>=80 with every changed executable precede exact pushed-source CI and GPU.

Only after the active TDR0021 owned sequence and cleanup completes, and only if
no prior candidate has fully passed, admit a fresh own50original versus25+restore+25
compatibility check on this exact new source/config/corpus. Compare every loss/
batch/clipping record and all parameters/moments/PRNG, deliberately perturbing the
key before restore. Mismatch blocks training. Preserve all earlier proofs/results.

Then start a fresh3000candidate from the original base and evaluate every original
3000case with one actual forward, bucket32 and unchanged original timing. Continue
to4500/6000 only through full-state restore after complete failed prior scoring
and independent original144/prior60/new-regression audits. Train75/evaluate20/
compatibility10minute shared caps; no owned GPU overlap or foreign-process veto.

No runtime phrase rules, defaults remapping, output repair, score fusion/cache,
warmup, hidden retry, private-bank prediction, confidence fit, provider/voice/world
actions, merge/publication/rollout. IndependentSamples0/qualified:false. Known
public results do not establish fresh held-out/full30,000/native-host/calibrated
complete-binding qualification. PR92 remains draft; Tasks72/154/93 remain open.
