# Independent field-head preparation, 28 December 2026

Tasks ai#72 / ai-game#154, support ai#93; Feature site#2606 / Story site#2614.
ADR0016/TDR0029 design7d4e22f precedes code. All actor flags off; independently
calibrated90%complete-binding confidence, full250ms and accuracy gates unchanged.

The separately declared field-typed-heads.v1 profile keeps the original unprofiled
context/query encoding byte-for-byte and introduces11independent128-wide MLP heads
on one shared original backbone. Only host group IDs, ranges and menu/padding
counts route heads. Every candidate is scored; no gold, phrase, score, confidence
or outcome chooses a head or repairs an answer. Unknown/missing/duplicate fields,
invalid ranges and tampered/non-integer field tensors reject before inference.

Reuse the admitted original factory/backbone/last4rank8LoRA, original grouped loss,
collator, AdamW/clipping, snapshot/restore and evaluator code through local explicit
adapters. Evaluator globals are copied for a protocol dependency, never mutated;
its original code and timer include routing construction/scoring/selection/IR.
The original factory draws its old shared head and LoRA, then11new independent
heads are initialised and the old shared head discarded. New architecture maths
and PRNG draw order are explicit, not an original-model equivalence claim.
Expected real geometry is100trainable tensors/200moments/one PRNG key. Actual real
counts, signatures, all state and trajectory must pass before candidate training.
Older profiles stay60parameters/120moments and retain their exact encoder bytes.

Requirements-first tests failed before the new module/profile existed. A numerical
runtime tampering test then failed when Python booleans equalled integer IDs;
strict integer routing now rejects that case before any backbone call. Tests cover
field/menu permutations, dynamic counts, padding, label-independent routing,
independent head outputs, numeric RMS normalisation, one observed backbone call,
strict missing/corrupt weights, actual failure counts and cleanup. CPU doubles do
not qualify the real model.

All401local tests passed:229TypeScript/165semantic/seven resource, plus public and
research types, lint, dual build, package policy and production dependency audit
(zero reported vulnerabilities). Actual combinedLCOV 4,347/4,547lines
(95.60%), 2,202/2,659branches(82.81%), 609/641functions
(95.01%). Every changed executable is included among57unique sources.
LCOV SHA256:`e274b32d5fa5a3db2f61bb9feae5d57021b3ab3770af4609421b337787c39efb`.

All five profiles passed actual preparation and verification in separate fresh
CPU processes with zero model imports/loads/calls. New profile real-tokenizer
preparation covers every original3,000request: all tokens/positions match the
unprofiled original, delta0for every row, maximum1157tokens, no truncation. The
separate routing audit records host-derived field IDs for every candidate; no gold
or predicted choice is consulted.

- Study file SHA256:`bd5b09f4050ba45cb54e4dafc961af7da169038fbc55405f9fd64fa6118aa9ca`;34bound sources.
- Token audit SHA256:`72afd769ed9d77efd94667f7b8749884cbb24dce42e1627d5f445eca59b35518`.
- Routing audit SHA256:`a0e21b97bfbf3114f0a03bfc0e6699caa6e772ba2490304e9f7a50b6847cab3c`.

Local roots: semantic-field-heads-v1 and semantic-field-heads-preflight-v1 under
semantic-intent-ai/output. Original G12,000training rows/base/query/knowledge/
menus/seed17/batch4/learningRate0.0001and other optimizer settings stay fixed.
No training data or development expected answers changed.

Exact pushed-source CI is still required. No new GPU work before the selected
mentions4,500/6,000sequence finishes all full audits and owned cleanup. Then require
this exact source/profile/config's own real labelled profiled-loop50 versus
25+restore+25 proof, including deliberate PRNG perturbation and every loss/batch/
clipping plus all100parameters/200moments/PRNG identical. Any mismatch blocks fresh
candidate training. Only after success may fresh3,000training/full original3,000
model evaluation run under unchanged TDR0024 allocation and strict guards.

No real model load, forward, parity, accuracy or latency result exists for this
profile yet. No model is accepted or promoted. Confidence/binding remain null,
independentSamples0/qualified:false. Known public development is not freshheldout,
full30,000catalogue/nativehost or independent complete-binding qualification.
No provider/voice/world actions, merge, publication or rollout. PR92 stays draft;
Tasks72/154/93 remain open.
