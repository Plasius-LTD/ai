# TDR0038: Append ontology-authored role and strength contrasts

- Status: Accepted for repository-only CPU research implementation; tracked scope
  and ADR0019 extension confirmed before their respective source changes.
- Date: 29 December 2026; recorded before implementation or new model execution.
- Work: ai#72 / ai-game#154, support ai#93; Feature site#2606 / Story site#2614.
- Related: ADR0014/0015/0019, TDR0019/0024/0032/0037.
- Inherited remote flag: harmony.actor.services.enabled. All four actor flags off.
- Independently calibrated 90% complete-binding confidence, full 250 ms deadline,
  100%-exact-clear/zero-wrong proposal and dispatch checks remain unchanged.

## Evidence and hypothesis

The best completed public-development reference remains literal-mentions.v1 on
the retained 15,000-row corpus at 6,000 updates: 2,963 exact, 37 wrong ACT and zero
withheld/other/late/errors. It fixes 139 original144 failures and all prior60
regressions, leaving five original failures and introducing 32 new regressions.
Its single-field errors are resource15, strength10, forbidden8, target2 and
condition2. Eleven resource errors expect base identities; all eight forbidden
errors expect base identities. Eight strength errors select1 and two select10.
These public diagnostic observations supply no new training labels or phrases.

CPU inspection of the retained corpus finds 9,375 ACT rows but 7,499 distinct
complete ACT gold assignments, the same distinct count as the 7,500-ACT retained
prefix. The 1,875 appended ACT binding rows change language, not semantic
combinations. Dynamic-resource ACT labels occur31--54 times per identity, versus
747--809 for base identities. Ten of460 resource/strength cells are absent and
158 have fewer than four rows. Marginal coverage of all identities and strengths
therefore does not establish compositional coverage. ACT strength marginals are
already approximately balanced at888--963 per value; rare-name oversampling alone
does not explain or promise to fix these failures.

Hypothesis: training-authored examples which vary exact strength and exchange
desired/excluded identity roles while holding other meaning fixed improve literal
binding beyond equally sized independently sampled additions. Property similarity
does not establish identity equivalence. This principally tests the33 resource,
strength and forbidden failures; it promises no specific repair or acceptance.

TDR0037's first3,000 stage is2,693 exact with zero late/errors and passes the
unchanged2,692 budget screen by one. Its declared continuations and all other
admitted predecessor horizons run untouched. Their later outcomes are unknown
when this design is recorded. No new model use precedes all required predecessor
horizons, audits and owned cleanup; a perfect/on-time predecessor stops new
training pending independent qualification.

## Stable meaning, authorship and retained bytes

Use the existing public training ontology, character context, templates and
seed17. Registered identities keep their existing definitions consistently under
the original public-factor-knowledge.v1/public-factor-rules.v1 revisions. Never
silently redefine an identity, vary its properties, invent an alias, alter world
rules or supply conflicting meanings within one revision. This study needs no new
identity or synthetic revision. A future meaning-change study would require fresh
consistently defined identities or explicitly isolated revisions and another design.

The model receives character-visible request, vocabulary, knowledge and complete
candidate menus only. Construction IDs, gold fields, pair/grid identity, sampler
origin and any other authorship metadata never enter packets or runtime profiles.
New golds are authored from the new training constructions and existing ontology;
they are not copied from development labels or derived from predictions.

Retain the complete original15,000-row training file as the exact byte prefix of
each new corpus. Rebuild that prefix deterministically from the original12,000-row
public training source through the existing retained/additive authorship, then
require exact bytes against the admitted retained corpus before writing additions.
The retained training SHA256 is
`38fd9ae5835cf781fb0095f3449adb8eb73923bed1d206a0a0072d83155e90c7`.
Copy original development byte for byte; its SHA256 is
`b4f696d94e8f3e69344bbdfdd13e40da07f653334e8582ce896ffd7299a8352a`.
Preserve every original row, gold, request, menu, candidate order and character
knowledge. Preserve first errors and every failed source/data/candidate artifact.
Never modify an active/frozen worktree or any closed evidence.

The authoring function uses training ontology/templates/seed only: no development,
private, calibration or final bank, predictions, error-ID lists or copied evaluation
sentences are generation inputs. Subsequent CPU split validation may compare with
the original public development file solely to reject complete-sentence/observation
overlap. It must reject overlap rather than fit the generator to individual errors.

## Two exact data variants

Both manifests use the exact shared version `public-ontology-contrast.v1`.
The exact control variant ID is `ontology-contrast-control`; the exact treatment
variant ID is `ontology-contrast-grid`. These strings identify authoring, CLI
selection, inventory, manifests, sealed admissions and the selection tie-break.
No aliases or inferred variant IDs are admitted.

Append exactly1,472 rows to each retained prefix:920 ACT,368 WAIT and184 CLARIFY.
Each complete corpus has16,472 rows:10,295 ACT/4,118 WAIT/2,059 CLARIFY, preserving
the5:2:1 ratio. Both arms have the same prefix, identical368 WAIT/184 CLARIFY
additions, training grammar, counts, ontology and fixed seed. Namespace every new
row identity; the two original partitions and old row identities remain unchanged.

Treatment authors460 contrast pairs:46 identity anchors times10 integer strengths
times2 requested/excluded roles, yielding920 ACT rows. For a dynamic anchor its
foil is the distinct base resource named in its existing properties definition.
For a base anchor its foil is the next distinct base in the fixed domain.RESOURCES
cycle. Every packet retains all ten base resources and exactly two existing dynamic
identities with their unchanged definitions; choose any remaining dynamic fillers
deterministically from the public inventory, independently of evaluation outcomes.

Within each pair, keep vocabulary, character knowledge, menus/ordering, construction
and all other semantic parameters identical. Exchange desired and excluded names
in the authored text and the resource/forbidden gold fields only. Recompute request
identity and gold IR from that authored meaning. Within each anchor's ten-strength
block keep the other parameters fixed, changing the explicit strength and its gold
only. Both roles include every strength1--10 for every anchor. Distribute other
parameters and existing training constructions deterministically across anchors;
record the full resulting joint/marginal inventory before model use.

Control authors920 independent ACT constructions from the same public ontology
and training grammar using the declared seed and ordinary independent sampling,
without the treatment's contrast-grid schedule. It is not copied development,
another model's output or duplicated treatment rows. Validate its own authored
golds and complete inventory before admission.

This comparison tests the complete controlled-coverage addition versus an equally
sized independently sampled addition. Resource, foil, strength, template and other
marginals may differ; report them. Do not claim that pairing alone caused an effect
or that a single factor is causally isolated unless those marginals actually match.
New additions intentionally enrich training exposure; existing source populations
and the complete original development population remain authoritative and unchanged.

## Implementation boundaries after tracked-scope confirmation

Reuse @plasius/ai research authorship, domain/protocol validation, sealed trials,
original scalar factory/base/backbone/LoRA, literal-mentions.v1 profile, labelled
per-field loss, AdamW, snapshots, evaluator and resource guards. Keep constant
learningRate0.0001, batch4 and seed17. No failed candidate weights, failed-model
warmstart, proof reuse, new query/profile, schedule, architecture, dependency,
public export, runtime parser, mask, answer repair/default mapping or score fusion.

Prospective source scope is one training-only authorship module and its tests,
language_coverage.py variant/CLI dispatch, inventories, exact count verification
and generation-source closure; language_trial.py complete source closure and
cached-module origin guards; durable_trial.py exact version/variant/count admission
for these two16,472-row variants at0.0001. Inspection confirms its existing
validate_declared_rate admits only public-additive-binding.v1/additive-binding/
15,000 rows at that rate, so add explicit alternatives, never a generic bypass.
Pin legacy behavior and semantic declarations. Regenerate new immutable corpora,
source closures and manifests; never loosen or rehash old frozen evidence to make
it admit changed source. Rebuild the prefix through existing additive authorship
under the new source; do not attempt to admit or rewrite the old15,000-row frozen
manifest under changed source. Actual preparation and admission must bind the
original12,000-row source, its deterministic15,000-row reconstruction and the
exact retained prefix hash. Existing generators retain their semantic outputs.

This extends the established data-only research boundary under ADR0014/0015; no
new package/system boundary, actor capability or production control is introduced.
Rollback is to leave all actor flags off and retain prior admitted code/evidence;
these research corpora never become a runtime default.

### Explicit fresh-data provenance plan

[ADR0019](../adrs/adr-0019-fresh-data-profile-provenance.md) records a separate
research provenance boundary: existing matched-role-training.v1 requires a real
completed unprofiled6,000 parent and matching sibling checkpoint. Newly authored
data cannot honestly satisfy that contract. Keep all existing completed-parent
requirements; never forge completion or relabel old checkpoint/config metadata.

The separately tracked and confirmed additional scope is
fresh_role_training.py plus requirements-first tests and a minimal explicit
new-version dispatch/closure in role_training.py. The exact version is
fresh-data-role-training.v1. Expose construct(data_plan_path,data_plan_sha256),
prepare(data_plan_path,data_plan_sha256,destination), and CLI prepare with
--data-plan/--data-plan-sha/--destination. Admit only verified language_trial data
plans at3,000/rate0.0001 with the exact new16,472-row version/variants/mode counts
and original12,000=>15,000 retention. Bind original legacy-control/base provenance
through language_trial.verify without requiring or claiming a new-data checkpoint.

The new study uses dataPlan/dataPlanSha256 rather than a completed-parent label,
fixed literal-mentions.v1, exact horizons/reference policy, full source closure and
qualified:false. Full source hash admission precedes dynamic imports; reject cached
foreign modules. Existing role_training workers/evaluator/state/guards and old
matched-role-training.v1 behavior remain. Each arm still needs its own real proof;
the constructor grants no proof/completion/model acceptance. No extra training.

## Requirements-first tests and CPU admission

After tracked scope is confirmed, write tests which fail before implementation:

1. Deterministic reconstruction of the exact15,000-row byte prefix from original
   12,000; original IDs/order/packets/golds/IR retained; development bytes unchanged.
   Small unit fixtures may derive their own expected hashes; real preparation and
   admission must enforce the full original12,000=>15,000 byte/hash retention.
2. Exact version `public-ontology-contrast.v1` and variant IDs
   `ontology-contrast-control`/`ontology-contrast-grid`,16,472 counts and mode
   distribution; unique namespaced addition IDs, identical non-ACT additions,
   grammar and ontology across arms.
3. All46 anchors times10 strengths times2 roles present; pair-local role swaps
   preserve other parameters/knowledge/menus; strength-block changes preserve all
   other meaning; labels belong to complete supplied menus and assemble exact IR.
4. Same registered identity always has its original definition under each revision;
   reject conflicting definitions, changed knowledge, accidental aliasing, missing
   vocabulary, requested/forbidden collisions and conflicting visible observations.
5. No development/prediction input to authorship, no authoring metadata in packets,
   no complete development-sentence/observation overlap, no cross-arm copied ACT
   observations; reject rather than silently repair corruption or overlap.
6. Independent control generation and full prospective marginal/joint inventory;
   authentic declared sampler/batch-plan provenance for each16,472-row variant.
7. Reject malformed/rehashed incompatible manifest versions, variants, counts,
   rates, source closures and cached foreign modules. New alternatives admit only
   exact new declarations; every existing variant/admission retains its behavior.
8. Fresh-process CPU admission imports no model/MLX/numpy/transformers; original
   scalar selection and all nine existing profile declarations remain unchanged.

Run the full existing433 CPU tests plus new tests, package/research/resource
checks, public and research typechecks, lint, both builds, package policy and
dependency audit. Actual combined LCOV must include every changed executable and
meet at least80%; missing files are failures. Perform real-tokenizer CPU audits
for both complete new training populations and every original3,000 input: no
truncation, unchanged original profile/query/candidate bytes, complete ranges,
choice positions, padding, token counts and digests. Declare each source/data/
config and complete181-tensor state schema before model execution. Require exact
design and pushed-source CI/all six checks, not another revision's success.

## Prospective model sequence and unchanged budget gates

CPU design/preparation only while TDR0037 continues. Complete every declared
predecessor horizon and independent audit, then verify owned cleanup. Integrity,
proof or execution failure stops admission; an inaccurate but completely audited
stage does not become a pass. A perfect/on-time predecessor skips both new arms.

After all prerequisites, use the TDR0032 sequence:

1. Control's own real profiled-loop50 versus25+restore+25 proof, with deliberate
   pre-restore perturbation and every loss/batch/clipping, all60 parameter/120
   optimizer-moment and PRNG byte comparisons. Failure stops without a retry.
2. Fresh control3,000 updates from the original pretrained base; score all original
   3,000 development requests and audit complete source/state/token/clock/time/
   owned-cleanup evidence. Perfect/on-time stops further training for qualification.
3. Otherwise treatment's own separate real proof, then fresh3,000 training and
   all original3,000 inference/audits under its own immutable declarations.
4. Compare completed first stages using the unchanged predeclared eligibility
   screen: at least2,692/3,000 exact and zero late/errors. Choose the eligible arm
   with higher exact, then lower p95, then lexicographically smaller variant ID.
   The fixed IDs above make control the final tie-break winner. Continue only that
   arm to fixed4,500/6,000 horizons with its verified full parameters/moments/PRNG. Other
   extensions are deferred, never described as executed/passed. If neither is
   eligible, defer both. A perfect/on-time stage stops additional training.

Each horizon scores every original3,000 request and independently audits original144
failures, prior60 regressions, new regressions and the37-error best reference, with
actual physical forwards and honest restored-prefix accounting. Budget selection
is not model acceptance. No post-result waiver, changed screen or special extension.

Keep the existing shared caps: each training segment75 minutes, scoring20 minutes
and compatibility10 minutes. One owned GPU study at a time; no overlap with any
owned model/training/evaluation work. Foreign Python processes are observations,
not a veto or termination target. Preserve source/data/state/config/token/clock/
time/owned-cleanup guards. Every request's tokenization, profile construction,
padding, scoring, selection and IR assembly stays inside its original250ms timer.

No warmup, hidden retry, cached predictions, confidence fitting, private-bank
access, provider, voice or world actions, model promotion, merge, release or rollout.
Confidence/binding remain null, independentSamples0 and qualified:false. Known
public development is not fresh held-out, full30,000-action catalogue, native-host
or independently calibrated complete-binding qualification. PR92 stays draft and
Tasks72/154/93 remain open/In Progress. All flags/90%/250ms/accuracy gates unchanged.
