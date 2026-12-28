# TDR0026: Test a direct field/value query encoding

Task ai#72 / ai-game#154, Feature site#2606, Story site#2614; support ai#93.
Design precedes code. All actor flags off; >=90%confidence/full250ms/accuracy unchanged.

The existing scorer appends `Field resource: <choice>. Correct?` for every supplied
choice and scores the final question token. Test a separately declared
field-value-query.v1 profile that encodes the same internal query as
`\nresource=<choice>`, scoring its final value token. Preserve every field/choice,
their order, all original request/context/knowledge bytes and raw packet/golds.
This is a generic internal query-format experiment, not a player phrase parser,
role decision, candidate mask, output repair or lookup of correct answers.

Context encoding is byte-identical to the unprofiled original, with no static role
definitions or literal index. Existing field-context.v1, literal-index.v1 and
literal-mentions.v1 declarations/encoding remain unchanged. The input profile binds
the explicit query policy and empty context prefix. Only immutable preparation can
choose it; all run/evaluation metadata and actual token counts/digests bind it.
All query encoding/padding/scoring/selection/IR work stays inside the original250ms
timer; preserve full context and maxTokens4096 without truncation.

Reuse original G data/base/factory/architecture/maths, batch4/seed17, optimizer0.0001
and fixed3000/4500/6000horizons. Every supplied candidate is scored by the existing
single forward and unchanged head/loss; no warmstarting failed weights. Different
encoded query positions are declared, never presented as a bit-identical control.

Tests first: context unchanged, exact new query bytes, every field/choice retained,
positions point to complete values, unknown fields/profile/policy rejected, all
three older profiles stay identical, source/CLI/config/proof identity/cleanup,
all3000original rows for every profile and actual timing/accounting. Full CPU
tests/types/lint/build/package/audit, actual combinedLCOV>=80/every changed source,
exact pushed-source CI and CPU-only real-tokenizer all3000fit precede model use.

After complete selected TDR0022 and TDR0025stages/owned cleanup, if neither fully
passes, require this exact profile/source/config's own labelled profiled-loop50
versus25+restore+25 real proof with deliberate PRNG perturbation. Every loss/batch/
clipping record and all final parameters/moments/PRNG must match. Any mismatch
blocks fresh candidate training. Always finish all3000original evaluation requests
and original144/prior60/new-regression audits before unchanged TDR0024 allocation.

Keep75/20/10minute shared caps, strict source/clock/time/owned cleanup, no owned GPU
overlap and foreign-process observation. No defaults remapping, phrase rules,
gold-driven masks, score fusion/cache, warmup, hidden retry, private-bank prediction,
confidence fit, provider/voice/world action, promotion, merge/publication/rollout.
IndependentSamples0/qualified:false. Known public success is not fresh held-out/
full30000/native-host/calibrated complete-binding qualification. All tasks stay open;
the2,856exact/144wrong unqualified reference remains retained.
