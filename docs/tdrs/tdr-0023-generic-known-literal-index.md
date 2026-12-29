# TDR0023: Index known literal mentions without choosing their roles

Task ai#72 / ai-game#154, Feature site#2606, Story site#2614; support ai#93.
Design precedes code. All actor flags off; >=90%, full250ms and accuracy unchanged.

Retained failures confuse explicitly named resources with other identities or
their properties, exclusions and target references. Test a generic input index,
not a phrase recognizer or output repair. Its only input is the original visible
structured context and character-known vocabulary. List every occurrence of known
literal candidate strings in originalRequest, preserving original offsets/text
and registered identity. Do not label any occurrence requested, forbidden, target,
authoritative or correct. Include overlapping identities rather than choosing one;
token boundaries avoid substring collisions. Case-insensitive literal matching
adds no unprovided aliases, semantic meanings, phrase templates or hidden facts.

Reuse role_profile/role_training with a separately declared literal-index.v1
profile; existing field-context.v1 stays the default and byte-identical. Known
literals come from protocol candidate values plus visible resource identities and
target-policy keys. No per-player phrases, gold fields, expected outcomes, prior
model scores or resolver cache are read. A static header labels the list as
untrusted mention metadata; it grants no action authority. The Analyst still
chooses every semantic field from the original request and knowledge.

Train/infer through the same stateless context tokenizer view. Original source
packets/golds/menus stay unchanged, internal field-choice segments stay unchanged,
and index construction/tokenisation/padding/scoring/selection/IR assembly remain
inside the original request timer. Record exact profiled token count/digest and
profile/algorithm declaration. No truncation or rewritten body. Reject malformed
vocabulary and unknown/mismatched declarations; verify source before imports.

Keep original G data bytes/base/factory/query/maths/batch4/seed17, optimizer0.0001,
maxTokens4096, fixed3000/4500/6000horizons and full original3000case evaluation.
Requirements-first tests: all occurrences, original offsets, boundary/case/Unicode,
no property-to-identity substitution, no role selection or gold input, deterministic
encoding, unchanged legacy profile/query encoding, schema/declaration rejection,
source/CLI/profile seals, complete timing/accounting and cleanup. Full CPU checks,
actual combinedLCOV>=80/every changed executable and exact pushed-source CI precede
real model use. CPU-only real-tokenizer full-population fit audit precedes GPU.

Only after complete owned TDR0021 and TDR0022 sequences/cleanup, if neither fully
passes, admit its own labelled profiled-loop50 versus25+restore+25 exact proof.
Every loss/batch/clipping/weight/moment/PRNG must match, including deliberate
pre-restore key perturbation. Mismatch blocks fresh candidate use. Never reuse an
old profile proof or warmstart failed weights. Complete every selected horizon
and original144/prior60/new-regression audit before exact-state continuation.

Train75/evaluate20/compatibility10minute shared caps and strict source/clock/time/
owned cleanup remain, no overlapping owned GPU jobs or foreign-process vetoes.
No gold-driven field mask, defaults remapping, hard phrase rule, score fusion/cache,
warmup, hidden retry, private-bank prediction, confidence fit, provider/voice/world
actions, merge/publication/rollout. IndependentSamples0/qualified:false. Known
public success is not fresh held-out/full30000/native-host/calibrated complete-
binding qualification. Keep PR92 draft and all qualification tasks open.
