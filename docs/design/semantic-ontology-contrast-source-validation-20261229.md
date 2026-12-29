# Ontology contrast source validation

Task ai#72 / ai-game#154, support ai#93; Feature site#2606 / Story site#2614.
[TDR0038](../tdrs/tdr-0038-retained-ontology-contrast-grid.md) design21210df and
exact-ID amendmentec56e0d preceded implementation. The separate provenance
[ADR0019](../adrs/adr-0019-fresh-data-profile-provenance.md) and TDR amendmentb66ecf7
were tracked and confirmed before that extension's source changes. All four actor
flags remain off; independent90% complete-binding confidence, full250ms,
100%-exact-clear/zero-wrong proposal and dispatch checks are unchanged.

## Source and semantic boundaries

The new ontology_contrast.py authors only public training constructions, using
existing binding grammar, ontology, unchanged definitions and character knowledge,
seed17. No evaluation row, label, prediction or bank is an authoring input.
Both exact public-ontology-contrast.v1 variants, ontology-contrast-control and
ontology-contrast-grid, rebuild the existing15,000-row additive byte prefix from
original12,000. They append920ACT/368WAIT/184CLARIFY rows and retain all original
3,000 development bytes. Total16,472:10,295ACT/4,118WAIT/2,059CLARIFY.

Treatment covers46identity anchors times10strengths times2requested/excluded roles.
Control independently samples920ACT rows using the same public grammar/ontology;
non-ACT additions are identical. Inventories report every ACT field's actual
marginals/joint combinations and authored-template counts. Marginals may differ;
the comparison does not isolate pairing alone as a cause. Authorship metadata
stays outside packets. Existing generators retain their semantic populations.

Retained training SHA256:
`38fd9ae5835cf781fb0095f3449adb8eb73923bed1d206a0a0072d83155e90c7`.
Original development SHA256:
`b4f696d94e8f3e69344bbdfdd13e40da07f653334e8582ce896ffd7299a8352a`.
Real preparation checks both; small unit fixtures derive their own expected bytes.
New manifests bind original source hashes and exact retained/addition counts.
No old frozen manifest or closed evidence is rewritten or admitted under changed
source. Wrong seed/count/meaning, shortened development, rehashed incompatible
edits, source drift and foreign cached modules fail admission.

language_coverage.py adds only explicit variants/source inventories and its CPU
writer CLI; language_trial.py seals the new author and rejects foreign cached
authorship before dynamic imports. durable_trial.py admits only the exact new
version/variants/16,472 counts at0.0001, retaining its old declaration behavior.

fresh_role_training.py explicitly admits fresh-data-role-training.v1 from a
verified language_trial data plan. It binds original base/legacy-control evidence
without inventing a sibling completed checkpoint for new data. Fixed profile is
literal-mentions.v1. role_training.py dispatches only the explicit new version
after requiring the current verifier and constructor paths/hashes in the full
sealed closure; old matched-role-training.v1 constructor/checkpoint guards,
workers/evaluator/state/proof and resource mechanics remain.

## CPU validation

Final frozen-source validation passes453 CPU tests:229 TypeScript,217 semantic
(197 existing plus20 new) and7 resource contracts. Final semantic coverage runs
269.181seconds and resource coverage1.089seconds. Public/research types, lint,
dual ESM/CJS builds, public package policy and public artifact inventory pass;
runtime dependency audit reports zero vulnerabilities. The unchanged TypeScript/
code/package checks are reused after the final Python-only origin corrections.

Actual combined LCOV is generated only after the successful V8 and final Python/
resource processes complete. It has61 unique sources,4,788/4,993 lines(95.89%),
2,341/2,815 branches(83.16%) and656/688 functions(95.35%). Every changed executable,
including all six touched Python sources, appears; no changed source is missing.
LCOV SHA256:
`c843fd39fc0af62f40a59ce2cb5c4b8faba8e31579843eec6b7364fb75e51854`.
The actual reports remain in coverage/lcov.info, coverage/python.lcov and
coverage/combined-audit.json; their retained validation copy is
`/tmp/semantic-contrast-grid-validation/combined-release-lcov.json`.
The final six executable hashes are retained in final-source-hashes.json there.
These are CPU/source checks, not exact pushed-source CI or model qualification.

Requirements-first data tests initially fail on the absent ontology module;
provenance tests initially fail on the absent fresh-data module. An additional
full-development binding test initially fails on its absent constant. First data
implementation run passes11tests. The first provenance implementation run has
four errors because its test output directory is inside a protected fixture source
root. Only new fixture layout is corrected; the production protection is retained.

The first TypeScript coverage run starts before the clean worktree's build has
produced dist/dist-cjs:224pass/five package-entry failures. Preserve that failed
log and initial coverage directory. After the build completes, the unchanged
suite passes all229 tests. No assertion, source behavior or check is bypassed.

Independent review then reproduces a direct durable-admission cached-validator
gap. Its dedicated regression fails before a minimal origin check is added and
passes afterward. The214-test and215-test semantic coverage runs remain initial,
superseded evidence. A further first-entry review finds standalone new-variant
dispatch/inventory/writer and fresh-module role import equivalents: three dispatch
subcases plus one subprocess fail first. Minimal checks reject foreign cached
authors/verifiers before import; existing variants and completed-parent behavior
remain. Both regression methods pass after correction. All new first-entry imports
are reviewed before the final source freeze; final coverage uses that source.

An18-check preservation audit verifies byte-identical existing ontology, authoring,
profile and state files, and unchanged ASTs for the old completed-parent
construct/prepare, worker/evaluator/executor/CLI and proof-role functions.

The standalone new-variant guard now dominates dispatch, inventory, writer and
prepared-corpus verification imports. Direct durable declaration admission checks
the cached validator origin before import. The fresh module checks its initial
role verifier origin before import; subsequent plan/ontology imports follow its
full origin gate. Dynamic fresh-study dispatch requires current constructor and
verifier hashes in the complete sealed source closure before loading either plan.

Validation logs and fail-first evidence remain under
`/tmp/semantic-contrast-grid-validation/`. Dependencies are an isolated APFS clone
of the existing exact-values node_modules; matching lock SHA256
`55810ac2228a64d6a3264d6b5ad84a1dba6466eae590dd6dda032de60aac7d13`.
No install, package download or modification to frozen dependencies/source occurs.

## Immutable CPU preparation API and CLI

These are instructions for later preparation after source review/freeze/exact CI;
they have not been executed against real evidence by this change. Use a fresh
process for each construction. Existing immutable original public12,000/3,000
data, original legacy-study/control checkpoint and their admitted SHA256 bindings
are inputs. Never substitute an old failed model or relabel a completed checkpoint.
Choose new output directories outside source/data/base/control trees.

For each of the two literal variant IDs:

```sh
python experiments/semantic-intent/language_coverage.py \
  --source ORIGINAL_PUBLIC_DATA --source-sha ORIGINAL_MANIFEST_SHA256 \
  --destination NEW_CORPUS_DIRECTORY --variant ontology-contrast-control

python experiments/semantic-intent/language_trial.py prepare \
  --legacy-study ORIGINAL_LEGACY_STUDY --legacy-sha LEGACY_STUDY_SHA256 \
  --control ORIGINAL_LEGACY_CONTROL --corpus NEW_CORPUS_DIRECTORY \
  --updates 3000 --learning-rate 0.0001 --destination NEW_DATA_PLAN_DIRECTORY

python experiments/semantic-intent/fresh_role_training.py prepare \
  --data-plan NEW_DATA_PLAN_DIRECTORY/study.json \
  --data-plan-sha NEW_DATA_PLAN_SHA256 --destination NEW_FRESH_STUDY_DIRECTORY
```

Repeat in separate directories with `--variant ontology-contrast-grid`. Read the
actual SHA256 of each newly created study.json for the next argument; all output
directories must be new. Python APIs are language_coverage.write_dataset(source,
destination,source_seal,variant), language_trial.prepare(legacy_path,legacy_sha,
control,corpus,destination,updates=3000,learning_rate=0.0001), and
fresh_role_training.prepare(data_plan_path,data_plan_sha256,destination).
fresh_role_training.construct returns the exact study, verified plan and factory;
fresh_role_training.verify and role_training.verify return the verified plan/factory.

Existing role_training.py run/evaluate/compare entry points use the explicit fresh
study through the guarded verifier. Constructor success is not a real proof or
completed training. Every arm still needs its own real50 versus25+restore+25 proof,
predecessor horizons/audits/owned cleanup and original full3,000 evaluations.
Control first, treatment next unless perfect; unchanged2,692/zero-late/errors
eligibility and higher exact/lowerp95/variantID choose the one fixed4,500/6,000
continuation. Shared75/20/10minute caps and no owned GPU overlap remain.

No GPU/model/tokenizer preparation, private bank, confidence fit, provider, voice,
world action, model promotion, merge, release or rollout is performed. Public
development is not independent qualification; PR92draft/tasksopen remain.
