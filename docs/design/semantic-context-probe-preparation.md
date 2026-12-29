# Paired context probe preparation

Task ai72 / ai-game154 / Story site2614 / Feature2606.
[TDR0007](../tdrs/tdr-0007-paired-context-probe.md) precedes implementation.
The [full public baseline](semantic-full-development-20261227.md) is complete
and failed. These new probe variants have **no actual model result yet**.

The repository-only `experiments/semantic-intent/context_probe.py` seals three
serial arms: control, authorization-context.v1 and field-context.v1. Every arm
uses the same existing3000-update weights and first60 public development IDs,
ten per original phrasing family. Changing instructions only at inference is
an explicit distribution shift, not a retrained model or new held-out bank.
No outcome-based sampling or fitted confidence is involved.

The outer adapter reuses the frozen checkpoint verifier, runtime loader,
per-request evaluator, resource guard and owned-worker cleanup. It checks the
original study and complete source closure before importing dependencies from
the verified frozen directory. Conflicting cached modules are refused; no
module globals, old source files or checkpoint metadata are replaced.

The completed baseline admission, raw hash, full request/gold identity and both
prepared profile datasets are verified before model loading. The exact outer
closure is checked before importing the profile module, then all source/data/
checkpoint identities are checked again after scoring. Workers bind the exact
study hash and a separate current resource window. Missing/drifted entries,
incomplete baselines and prior execution/output directories stop the arm.

Every request uses the unchanged evaluator, retaining raw fields, scores,
errors, late results, first-call timing and observed backbone counts. Token
processing remains unknown on failed forwards. Runtime cleanup and a truthful
completion marker run even on interruption or model-load failure. Every result
is qualified:false/independentSamples:0, including perfect CPU doubles.

## Concrete CPU preparation — 27 December 2026

The actual completed baseline and both12000/3000-row profile datasets passed
the new CLI's metadata verification in a fresh CPU-only process. It imported
dependencies from the original frozen experiment and no mlx/torch/transformers/
mlx_lm modules. Preparation took9.903seconds and sealed14 source files,60 rows
per arm and resourceWindow:pending. No model/tokenizer/provider was loaded.
The prepared execution1 is outside version control and public packages.
Its study SHA256 is
`d50bf5991c603a72f8b3e596fd77deac5a7a549964e12d823b462c39068205fd`.

CLI preparation accepts the immutable legacy study/hash, completed checkpoint
and baseline directory, adjacent reviewed context_profiles.py, both prepared
profile roots and a new destination. Once source CI and a new exclusive window
are available, run one declared arm at a time:

```sh
python experiments/semantic-intent/context_probe.py run \
  --study <prepared-study.json> --window <new-confirmed-window.json> \
  --arm control
```

The other arm names are `authorization-context.v1` and `field-context.v1`.
Do not reuse the expired15-minute baseline window, overwrite a failed arm,
perform warmups/retries, or run concurrent timed model arms. A new immutable
epoch is required for a repeated execution; repeated inputs remain known data.

## Validation

Requirements-first tests failed when the new module was absent. Seven new CPU
tests cover original dependency/bootstrap conflicts, baseline/source/profile/
checkpoint drift, rehashed packet/gold/ID edits, immutable worker binding,
prior-output preservation, all three literal60-row arms, forward-count errors,
interruption, expired windows, post-scoring data drift and load-failure cleanup.
CPU doubles are explicitly labelled and never model-quality evidence. Imported
TestCase aliases were removed so the counts do not duplicate existing tests.

229 TypeScript and75 unique CPU Python tests pass. New outer module coverage is
91% including branches. Actual combinedLCOV2594/2774lines(93.51%),
1725/2013branches(85.69%),437/469functions(93.18%); all16 changed executables
are present.80% gates and all original accuracy oracles remain unchanged.
Source/research strict types, lint, dual build and actual package policy pass.

No additional GPU/model call, fit, private-bank prediction, paid provider,
voice, world action, publication or actor activation occurred during preparation.
All actor flags remain off. The >=.90 calibrated complete-binding threshold,
full250ms budget,100%-exact-clear and zero-wrong raw-action/target/dispatch gates
still apply. A promising60-row probe requires further complete-population,
private-bank and native host qualification; it cannot promote a model by itself.
