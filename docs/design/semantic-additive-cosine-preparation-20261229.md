# Retained-data/cosine combination: CPU preparation

Reported 29 December 2026 UTC. Tasks ai#72 / ai-game#154, support ai#93;
Feature site#2606 / Story site#2614. [TDR0036](../tdrs/tdr-0036-combine-retained-data-with-fixed-cosine.md)
specifies a configuration experiment using existing source and data. All actor
flags remain off; the 90% confidence requirement, 250 ms deadline and every
accuracy check are unchanged.

The best completed model has 37 wrong proposals. The separate cosine first stage
fixes 32 of those cases, shares five failures and regresses 102 previously correct
cases. That comparison motivates a new data/schedule experiment; it does not
combine predictions or turn evaluation cases into training labels. Already
declared cosine continuations and the learned-evidence experiment keep their
unchanged schedules. The new combination has made no model calls.

The separate semantic-additive-cosine-v1 study uses clean, locked source108c6a3
and its existing literal-cosine-training.v1 profile. It inherits the already
authored 15,000-row corpus, preserving the original 12,000-row byte prefix and
existing 3,000 additional binding rows. No new examples, labels or aliases.

An independent comparison verifies that the only runtime configuration differences
from the original-data cosine control are dataRoot, dataManifestDigest and
dataFiles. Development bytes, the original runtime legacy/factory/base files,
profile, schedule, horizons and every other runtime setting are identical.
Provenance includes the retained data's older authoring-source closure; those
files do not replace the identical original runtime. All 37 declared source files
are rehashed and admitted.

Every original 3,000-request token sequence, position, range and digest matches
admitted literal mentions and the original-data cosine study. Maximum input is
1,394 tokens, with no truncation; the combination adds no prompt tokens. Every
one of the 6,000 effective rates equals the declared t-first cosine formula,
without tolerance or rounding changes. All seven supported profiles pass separate
fresh-process preparation/admission with zero MLX, numpy or transformers imports.
The separate local-tokenizer audit imports no MLX and constructs no model.

- Study SHA256: `73c0620c2c8b5c9454ee8ad9a7e15e99140cafd79ff06326282c79ce1ad4f3b9`.
- Training SHA256: `38fd9ae5835cf781fb0095f3449adb8eb73923bed1d206a0a0072d83155e90c7`.
- Unchanged development SHA256: `b4f696d94e8f3e69344bbdfdd13e40da07f653334e8582ce896ffd7299a8352a`.

Source108c6a3 previously passed 414 local tests, types/lint/build/package/dependency
checks, actual combined LCOV covering every changed executable, and exact
CI52396356211/all six checks. No source or dependency changes. Independent CPU
artifact auditors retain the 15,000-row batch-plan check, add every-step schedule
verification, and preserve all original case/token/state/latency checks. Their
syntax checks do not establish a model result.

Model use must wait for successful predecessor cleanup, this design's exact CI,
reverified source checks and this configuration's own real full-state continuation
proof. Any perfect/on-time predecessor skips more training pending independent
qualification. No failed model or other configuration's proof can initialise or
admit this study. Every accepted training horizon still requires all original
3,000 requests and independent audits before further allocation.

Public development is not fresh held-out, full 30,000-action catalogue, native-host
or independently calibrated complete-binding qualification. Confidence/binding
remain null, independentSamples0, qualified:false. PR92 remains draft and tasks
open. No model promotion, provider/voice/world action, merge, publication or rollout.
