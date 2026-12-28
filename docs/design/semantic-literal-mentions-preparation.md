# Isolated literal-mention metadata preparation

Task ai#72 / ai-game#154, Feature site#2606, Story site#2614; TDR0025 design75007f9
preceded code. All actor flags off; >=90% confidence/full250ms/accuracy unchanged.

The complete matched-role trial failed2,189/3,000exact and its extensions are
deferred. The prepared literal-index.v1 combination has not run a model; its
schedule is explicitly deferred, not falsely failed or passed. Test the generic
mention index independently through literal-mentions.v1, with the identical neutral
header/index and no static role definitions. Original context instructions remain.
Default field-context.v1 and combined literal-index.v1 stay byte-identical.

The index preserves every known literal occurrence, identity, original text and
code-point offsets, including overlaps/repeats. No semantic roles, aliases,
authority, field choices, golds, hidden facts or property substitutions. Same
stateless encoding during training/inference, original raw packets/golds/menus,
unchanged query encoding and exact actual token count/digest accounting. All
index/prefix/tokenisation/padding/scoring/selection/IR cost stays inside250ms.

Reuse the original G data, base/factory/query/maths, batch4/seed17, optimizer0.0001,
maxTokens4096 and fixed3000/4500/6000horizons. Source-bound declaration/CLI reject
unknown or changed profiles; choose only at preparation via
`role_training.py prepare --input-profile literal-mentions.v1`. Runs/evaluation
use the sealed study, not an override. Never warmstart failed weights or reuse a
different profile's parity proof.

CPU-only real-tokenizer audit: all3,000original inputs fit, max1,394tokens,
43–250added per request, mean120.418667added, truncated0/modelLoads0/modelCalls0.
This is input fit, not semantic accuracy or latency qualification. Local evidence:
semantic-intent-ai/output/semantic-literal-mentions-v1, including original token
digests for later independent actual-input comparison.
Outer file SHA:c9078201f4c8dad42175067f724a2700557ec21457a14e5d9598684fd0936b5b.
Profile text SHA:5b506fd9d27b7d29352a25be5ed384ac557dc131da73c535bb93ffdf31b3eabc.
Bound sources33; independentSamples0/qualified:false.

The new requirement test failed first, then passed. Full local checks pass
229TypeScript+147semantic+7resource CPU tests, types, lint, dual build, package
policy and runtime audit. All three profiles retain every original3,000-row CPU
contract population; these stubs are not model-quality evidence. Actual combined
LCOV4,208/4,408lines(95.46%),2,160/2,611branches(82.73%),588/620functions(94.84%);
every changed executable is present. Exact pushed-sourceCI remains required.

After active additive TDR0022 complete selected stages/cleanup, if no prior arm
fully passes, require this exact profile/source's own labelled profiled-loop50
versus25+restore+25 real proof with deliberate PRNG perturbation. Every loss/batch/
clipping value and final weight/moment/key must match before fresh3000training.
Full3000scoring and original144/prior60/new-regression audits precede TDR0024's
unchanged continuation-budget rule. Retain all failing stages/deferred horizons.

Keep75/20/10minute shared caps, strict source/clock/time/owned cleanup and no owned
GPU overlap; other processes remain observations. No masks/defaults remapping,
phrase rules, output repairs, warmup, hidden retry, score cache/fusion, confidence
fit, private-bank prediction, provider/voice/world action, promotion, merge,
publication or rollout. No literal-mentions model has executed during preparation.
Known public success is not fresh held-out/full30,000/native-host/calibrated
complete-binding qualification. PR92/tasks remain open and all actor flags stay off.
