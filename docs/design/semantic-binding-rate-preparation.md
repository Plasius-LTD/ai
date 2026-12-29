# Declared learning-rate candidate: sealed preparation

Task ai#72 / ai-game#154 / Story site#2614 / Feature site#2606. TDR0017
precedes source. The active intermediate-horizon run remains unchanged in its
separately sealed tree. This candidate has no model result yet.

The original G corpus gives 2,692 exact at 3,000 updates and 2,856 at 6,000.
The binding corpus's full 6,000 result regressed to 2,807 with 19 withheld clear
requests. Test a higher declared learning rate on the stronger original G
surfaces: fixed 3,000 updates and AdamW learningRate0.0002 versus the completed
3,000 control's0.0001. Every other optimiser setting, original base/architecture/
query/seed17/batch4, character knowledge, menus, labels and development case stays.
Reuse the verified optimiser/factory/trainer/evaluator; no implementation override.

The default optimiser and old study shape remain. Optional explicit0.0001/0.0002
values are bound in study/config identity; bools, strings, nonfinite/undeclared
values, drift and runtime overrides are rejected. No global optimiser mutation.
All existing3,000/4,500/6,000 schedule cases remain. The active model is untouched.

CPU preparation rebuilt G under the current provenance contract. Independent
byte comparisons verify training.jsonl, development.jsonl and training-inventory
match the original G artifacts exactly. Only outer provenance changes. Config
comparison verifies only the declared rate and data path/manifest provenance
differ from G's3,000control; all other optimiser/config fields are identical.

Requirements-first tests failed on the absent explicit-rate argument, then
passed default/config/rate isolation, mutation rejection, invalid rates, changed
plan identity, CLI admission and runtime-override rejection. All prior cases and
accuracy oracles remain. Local229TS+121CPU tests, strict source/research types,
lint, dual build, package policy and runtime audit(zero vulnerabilities) pass.
Real combinedLCOV:3,384/3,580lines(94.53%),1,908/2,237branches(85.29%),
503/535functions(94.02%); changed language_trial.py is present. The80%gate stays.
No dependencies, public API, game source, guard or inference implementation changes.

Study:dffdae03c288c9e082a7c8fd2af9c64891f60845108a26faa080ce1b230fee47.
Corpus manifest:3eb6c4db98d6748108eae601b560405e1b6718a81e538851dbd1eb41959b3607.
20sources/data/base/control identities are sealed before model imports. Exact
pushed source CI is required before model execution. Execute serially after the
prior full audit, only if further improvement is needed; no prepared result is
presented as a measurement. Fresh base, full fixed plan, no missing-state resume,
early selection, score cache, private bank, confidence fit or output repair.

Every executed candidate evaluates all3,000original public cases, including the
144errors/60regressions, retaining all wrong/withheld/late/error results. Bucket32,
shared75/20minute caps and strict clock/source/time/owned cleanup remain. Other
processes are observations, never vetoes; no new reservation. Allactorflagsoff,
>=.90independentlycalibratedcompletebinding/full250ms/100%-exact-clear/zero-wrong
rawproposal/dispatch unchanged. Known public debugging is not fresh/native-host
qualification. No provider/voice/world action, merge, publication or rollout;
PR92 held/draft, tasks remain open.
