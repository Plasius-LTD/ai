# Exact identity/value profile: local source validation

Reported 29 December 2026 UTC. Tasks ai#72 / ai-game#154 and ai#93;
Feature site#2606 / Story site#2614. TDR0037. All actor flags off;
90% confidence, full250ms deadline and every accuracy check unchanged.

The new literal-exact-values.v1 profile prefixes existing literal mentions with
the fixed ontology contract defined in TDR0037. Its text hash and named policy
are source-bound. The complete original context, mention records, every candidate
question/choice, original scalar factory/backbone/LoRA, optimizer and evaluator
remain. All eight older declarations are pinned against their admitted canonical
hashes. No spell-specific parsing, alias mapping, pruning or answer repair.

Six new contract tests cover declaration/policy identity, legacy pinning, complete
context and every query/candidate preserved under a
request-independent prefix; tampered policies rejected; unchanged scalar factory,
training/runtime and defaults; and explicit CLI/source admission. The existing
full-original-case CPU evaluation loop now covers all nine supported profiles.
Five new-profile tests fail before implementation while the legacy-pinning test
passes; all six pass afterwards.

The first complete suite exposed an existing fixture leak: RoleProfileTests.fixture
left factor_study's verify_sources, inventory and stop_owned replaced after cleanup.
Its earlier position in the test order made five existing guard tests fail. A new
regression first fails for all three unrecovered callbacks. Scoped patches with
registered cleanup fix the fixture; the guard implementation and its assertions
are unchanged. The focused26-test regression sequence and a fresh complete suite
pass. The failed run is not used as coverage or a model result.

Final local validation:

- 229 TypeScript,197 semantic and seven resource tests pass:433 total.
- Types, research types, lint, dual build, public package policy and runtime
  dependency audit pass; zero reported runtime dependency vulnerabilities.
- Actual combined V8/Python LCOV has59 unique sources and every changed executable.
- Lines4557/4757:95.795670%; branches2276/2739:83.096020%; functions635/667:95.202399%.
- Combined LCOV SHA256: `fe078e45a317da5e6faf9afd4a176b2e13a8bcc7f65f959fb9ca8c97501d2f3c`.

Source files were held unchanged during the final coverage run. Resource coverage
was appended after the semantic run completed; final reports use the settled
combined data. Generated build cache changes are excluded from the change set.
No dependency, package-export, runtime flag or site setting changes.

These CPU doubles establish software contracts only. This profile has no real
model proof or accuracy result yet. Exact pushed-source CI, complete real-tokenizer
audits, fresh-process admission and its own real50versus25+restore+25 proof remain
mandatory before fresh training after successful unchanged predecessor cleanup.
The selected retained15,000-row corpus and every original3,000development case stay.

The active TDR0036 combined4,500stage completed2,937exact/34wrongACT/29withheld,
zero other/late/errors; its6,000continuation remains in progress. No running or frozen
source was edited. No model promotion or private-bank prediction. Known public
development is not fresh held-out/full30,000catalogue/native-host or independently
calibrated complete-binding confidence qualification. Confidence/binding remain
null,independentSamples0,qualified:false. PR92draft/tasksopen; no provider/voice/
world action, merge, publication or rollout.
