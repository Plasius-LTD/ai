# Field-head nested-state correction, 28 December 2026

Tasks ai#72 / ai-game#154 and ai#93; Feature site#2606 / Story site#2614.
TDR0030 design6d41fab precedes code. All actor flags off; independently calibrated
90%complete-binding confidence, full250ms and all accuracy checks unchanged.

The v1 real reference source9d2ed27 failed after its first optimizer update, before
journal commit. New code incorrectly compared the100-key optimizer dictionary
with200flattened tensors; the CPU fixture had copied that incorrect representation.
The failed artifact has zero committed updates/no checkpoint/no candidate and does
not persist its internal forward counter. It must not be labelled zero computation.
Source integrity/owned cleanup passed; the original source/tree/trace stay intact.
Closed failure evidence SHA256:`69dc5ba3e8f3f18ecd1f7f0dfc991b4e2a00c09e2f4692f4e34dd61c0b966092` (19files).

The requirements-first regression calls the actual original AdamW helper with
100parameters. It returns the same100keys, each with an(m,v)pair:200moment tensors.
That regression failed before the fix. The new check requires exact key equality,
exactly two values per key and the unchanged declared200flattened total. It rejects
flat200-entry maps, absent/replaced keys, incomplete pairs and absent post-update
state. Parameter-only constructor/inference checks are explicit and cannot accept
optimizer state. Existing snapshot/restore signatures, dtype/finiteness and all
301saved tensors remain mandatory. Nothing defaults or repairs missing state.

CPU doubles now match the real original optimizer interface. A post-update check
failure carries its returned observed backbone count and an uncommitted-update
marker in the exception diagnostic, without writing an invalid journal/snapshot.
This changes representation validation/diagnostics only: head architecture, model
maths, original G data/tokens/menus/knowledge, grouped loss, optimizer/learning rate,
seed, batch, source/clock/time/cleanup and expected answers remain unchanged.

All403local tests passed:229TypeScript/167semantic/seven resource, plus public and
research types, lint, dual build, package policy and production dependency audit
(zero reported vulnerabilities). Actual combinedLCOV 4,358/4,558lines
(95.61%), 2,209/2,669branches(82.77%), 609/641functions
(95.01%). Every changed executable appears among57unique source files.
LCOV SHA256:`43c015f29747256436bc5f5bb68d128dbfd7002991fef96cd4aa6468d4455ee4`.

All five profiles pass separate fresh-process CPU prepare/verify with zero model
imports. New v2 token/routing audits are byte-identical to v1 and original tokens:
all3,000requests, delta0,max1157tokens,no truncation/model loads/calls.

- New study file SHA256:`ab4bead7c59a78843d23ed185cde62a88533888ec66935bd651dbc3810615d1f`;34bound sources.
- Token audit SHA256:`72afd769ed9d77efd94667f7b8749884cbb24dce42e1627d5f445eca59b35518`.
- Routing audit SHA256:`a0e21b97bfbf3114f0a03bfc0e6699caa6e772ba2490304e9f7a50b6847cab3c`.

Local roots: semantic-field-heads-v2 and semantic-field-moments-preflight-v1 under
semantic-intent-ai/output. The failedv1tree remains separate; no weights/state are
reused. Exact pushed-sourceCI remains required before GPU use. Then run this exact
source/profile/config's own real50versus25+restore+25proof with100parameters,
200moments, PRNG and every loss/batch/clipping record exact, deliberately perturbing
PRNG before restore. Only success permits fresh3,000training/full original3,000
inference and unchanged TDR0024 allocation. No new real proof or candidate quality
result exists yet. Independent confidence/freshheldout/full30,000/nativehost
qualification remains open; no model promotion, publication or rollout.
