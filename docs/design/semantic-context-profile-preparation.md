# Role-context profile preparation

Task ai72 / qualification ai-game154 / Story site2614 / Feature2606.
[TDR0006](../tdrs/tdr-0006-role-context-profile-preparation.md) preceded source.
This is CPU preparation of two controlled variants, **not measured model
improvement**. The failed cancellation, clear-command and latency results in the
[prior GPU experiment](semantic-factor-window-20261227.md) remain unchanged.

The repository-only `experiments/semantic-intent/context_profiles.py` adds either
an authorisation-focused or all-field semantic instruction prefix. Each prefix
is static across all requests in that profile. The original context is retained
byte-for-byte as a suffix; original generic per-choice query bytes are unchanged.
No request words or labels determine the profile or an answer. Model selection,
intent assembly, confidence, deadline and authority checks are unchanged.

The module reuses protocol validation/digests, public dataset validation and
training split validation. No runtime/model adapter, phrase recogniser, scorer,
post-prediction defaulting, package export or world-action path is introduced.
The all-field profile describes the experiment's already-declared inactive
labels, but the model must still predict all11 fields and face the same literal
oracles. Every original row ID, family, menu/order, field label and gold IR is
preserved. A changed prefix or request ID does not make public data independent.

## Prepared artifacts — 27 December 2026

Both variants contain the complete original12000 training and3000 development
rows. Generation binds the preserved source study SHA256
`5fae7f15b466df68969049f35578b107db7282ee16d44fd65e2f6ca0dd361b60`
and its known public manifest SHA256
`122187157e071455544cb01ca6bedb1bf32924a79073cc7dafa58e43f693cde4`.
It neither discovers nor reads additional private/calibration/final-bank files.

| Profile | Prepared manifest SHA256 |
| --- | --- |
| authorization-context.v1 | `584f1e0af03fe6a5caa02b5cc204b9ecc74ec663b8c07a1442c85529373fbb8e` |
| field-context.v1 | `10ad64ad41789773ee34f067f6e0584f7fae559550610c46f0cb3027ebf1e067` |

Each manifest binds original file hashes, generator source hashes, profile text
and text digest, output hashes and complete partition inventories. Verification
reconstructs the declared transformation and compares entire rows with source;
rehashing a modified label, menu or intent cannot make it valid. Output requires
a new directory and cannot be nested inside the source inventory. Root/file
symlinks, extra files, oversized inputs, unexpected partitions and source drift
are rejected. All artifacts remain resourceWindow:pending, qualified:false and
modelCalls:0. No model/tokenizer/provider library was loaded during preparation.

For explicit CPU preparation, import the repository module and pass a previously
bound source manifest identity, an explicit profile and a new destination:

```python
context_profiles.write_dataset(
    public_source, new_destination, "authorization-context.v1", known_manifest_sha256
)
```

Do not replace the known seal with a newly calculated hash to accept source
drift. This API does not authorise model execution or supply a complete model
runner admission. Generated corpora and model artifacts stay outside published
packages and version control.

## Validation

Requirements-first tests initially failed because the new module was absent.
An inventory verification test then caught Python tuple/JSON-array round-trip
differences; comparison now uses canonical JSON identity, preserving every data
and accuracy oracle. Nine new tests cover static prefix independence, unchanged
literal inputs/query tails/labels, deterministic identities, row/split validity,
source and output drift, rehashed gold modification, overwrite/nesting/symlink
protection, file bounds and pending resource state. The small CPU fixtures are
contract tests, not language-recognition results.

229 TypeScript and68 CPU Python tests pass. New generator coverage is112/113
statements,99% including branches. Combined actualLCOV2432/2603lines(93.43%),
1682/1961branches(85.77%),425/457functions(93.00%); every changed executable is
present, including the new module. TypeScript statements89.76%;80% gates stay.

## Remaining execution gates

The [full saved-checkpoint baseline](semantic-full-development-20261227.md) has
since completed and failed. A [separate paired probe adapter](semantic-context-probe-preparation.md)
is now CPU-prepared for the inference-only variants; retrained C arms still
require their own admission. The preparation-time pending state below remains
historical context, not a claim that the completed baseline is still missing.

The previous45-minute GPU reservation expired. The prepared evaluation-only
execution3 can replay all3000 public rows using the saved3000-update checkpoint,
without retraining, but requires a new known exclusive window. Its first249-row
interrupted prefix remains preserved and cannot be relabelled fresh.

These C variants additionally need a separately sealed outer runner, complete
source/config/checkpoint/data admission and actual token audit before training
or inference. Fake CPU tokenizers establish preservation only; real token counts,
additional latency and accuracy are unmeasured. Preserve the fixed training
controls and measure each single before promising combinations. No confidence
fit, private-bank prediction, new GPU/model call, paid provider, voice, dispatch,
merge, release or rollout occurred during this preparation.

All four actor flags were reread default-disabled/target-disabled/0%. The >=.90
independently calibrated complete-binding threshold, full250ms budget,
100%-exact-clear and zero-wrong raw-action/target/dispatch checks are unchanged.
The one-effect pilot and all native host/multi-effect qualification gaps remain
open. Prepared corpora and passing CPU contracts do not qualify the Analyst.
