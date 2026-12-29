# TDR0025: Separate literal mentions from static role definitions

Task ai#72 / ai-game#154, Feature site#2606, Story site#2614; TDR0023/TDR0024.
Design precedes implementation. All actor flags off; 90%/250ms/accuracy unchanged.

The complete TDR0021 first-stage trial is rejected:2,189/3,000exact,775wrongACT,
36other nonexact,0withheld clear and0late/errors. It fixes31of144old errors but
introduces698new regressions, so extended training is deferred. The prepared
literal-index.v1 combines those static field-role definitions with mention data;
it has not executed a model and has no measured quality. Isolate mention metadata
before allocating GPU time to that combination. Preserve its prepared source and
artifacts and explicitly defer its model schedule, without relabelling it failed.

Add a separately declared literal-mentions.v1 profile using the identical generic
literal occurrence index and neutral metadata header, without the static role
definitions. Keep the original request/context instructions intact. Keep the
existing default field-context.v1 and combined literal-index.v1 declarations and
encoding byte-identical. No field selection, aliases, semantic substitution,
authority inference, property-to-identity remapping, golds or hidden knowledge.

Reuse the existing stateless tokenizer view, controller, original G data bytes,
base/factory/query/maths, batch4/seed17, optimizer0.0001, maxTokens4096 and fixed
3000/4500/6000horizons. Both training and inference use the same chosen profile;
all index/prefix/tokenisation/padding/scoring/selection/IR cost stays inside250ms.
Raw original packets/golds/menus and actual token hashes/counts remain unchanged
in meaning and recorded separately. Never warmstart failed weights or reuse a
different profile's parity proof.

Tests first: the new profile contains only the neutral header/index; both previous
profiles stay byte-identical, all literal/offset/Unicode/boundary/no-role contracts
hold, every profile retains all3000original CPU-contract rows and unchanged query
encoding, CLI/config/source/declaration rejection and cleanup persist. Full CPU
tests/types/lint/build/package/audit, actual combinedLCOV>=80/every changed source,
exact pushed-source CI and CPU-only real-tokenizer all3000fit precede model use.

After active additive retained-rate TDR0022 complete selected stages and owned
cleanup, if it has not fully passed, admit this new profile's own profiled-loop50
versus25+restore+25 real exact proof, with deliberate PRNG perturbation. Every
loss/batch/clipping value and all weights/moments/PRNG must match. Any mismatch
blocks fresh candidate training. Full3000scoring and original144/prior60/new-
regression audits precede the unchanged TDR0024 allocation rule for4500/6000.

Keep75/20/10minute shared caps, strict source/clock/time/owned cleanup and no owned
GPU overlap. Foreign processes remain observations. No hidden retries, score
fusion/cache, warmup, gold-driven masks, defaults remapping, output repairs,
phrase rules, private-bank prediction, confidence fit, provider/voice/world action,
promotion, merge/publication/rollout. IndependentSamples0/qualified:false. Known
public success is not fresh held-out/full30000/native-host/calibrated confidence
qualification. All delivery tasks stay open; retain the2,856exact/144wrong reference.
