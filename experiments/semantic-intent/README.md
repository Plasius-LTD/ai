# Public semantic-factor development experiment

This directory contains CPU-tested experiment protocols, not a qualified runtime
model. Ordinary package consumers do not load Python, MLX or model weights.
The reusable actor-facing API lives in `src/semantic-intent.ts`.

## CPU validation

```sh
python -m pip install -r experiments/semantic-intent/requirements-dev.txt
python -m coverage run --branch --source=experiments/semantic-intent --omit='*/test_*.py' -m unittest discover -s experiments/semantic-intent -p 'test_*.py' -v
python -m coverage run --append --branch --source=experiments/resource-diagnostics --omit='*/test_*.py' -m unittest discover -s experiments/resource-diagnostics -p 'test_*.py' -v
python -m coverage report --fail-under=80
python -m coverage lcov -o coverage/python.lcov
```

Tests use explicit lightweight array/model/tokenizer doubles. They validate
packing, group labels/loss, optimizer arithmetic, split custody, admission checks,
checkpoint compatibility and raw-result accounting. They do not measure model
understanding, GPU performance or game dispatch. CI requires no model download,
MLX import, Ollama service or adjacent Lantern fixture.

## Data and model development

`dataset.py` generates public construction-disjoint training/development data and
an exposure inventory. It keeps gold field maps and semantic IR outside model
packets. These public inputs may be revisited during development; they must never
be renamed as independent calibration or final held-out data.

```sh
python experiments/semantic-intent/dataset.py output/semantic-factors/data-1
```

The model experiment has a deliberately limited vocabulary and one composite
effect per request. It cannot establish general support for arbitrary multi-effect
commands, registered phrases or new world laws. New resource names whose supplied
definitions repeat familiar properties do not count as new semantic concepts.

Actual GPU execution requires the separately admitted local macOS MLX environment,
the frozen local Qwen0.5B base, and the audited QueryScorer factory from the adjacent
Lantern fixture at `../lantern-guide/experiments/scorer_v7.py`. This external
architecture prerequisite is recorded in source/base hashes; it is not a public
package dependency or a model downloaded during CI. CPU tests substitute an
explicit architecture fixture only for their synthetic admission metadata.

`training.py` reuses that factory's architecture and supplies a new factor protocol,
new grouped cross-entropy loss and bias-corrected clipped AdamW. It does not reuse
the old action-binding label map or claim old checkpoints understand semantic IR.
`evaluate_checkpoint.py` separately verifies the new checkpoint and records every
public development prediction, token count, error and deadline miss. Its model-stage
latency excludes the TypeScript catalogue/authority path and transport.

Freeze the complete source/data/config/base identity and verify exclusive model
resources before invoking either actual-model entry point. Record every execution
under a new destination; never overwrite failed or interrupted epochs. Model load
is setup, not an unreported warmup inference. Do not retry individual game decisions.
No experiment here creates an independent confidence fit or enables a remote flag.

See [the measured status](../../docs/design/semantic-intent-results.md),
[the core design](../../docs/design/semantic-intent.md) and
[the qualification TDR](../../docs/tdrs/tdr-0001-semantic-intent-qualification.md).


## Controlled public-development continuation

[TDR0003](../../docs/tdrs/tdr-0003-public-factor-execution.md) predeclares the
preserved200-update control, future-padding diagnostic A and fixed3000-update
training horizon B. `factor_study.py` is additive: original pilot sources, data,
checkpoint and failed/interrupted outcomes stay unchanged. It reuses the original
checkpoint verification, scorer, full evaluator and resource metadata parser.

Prepare on CPU after validation, from the owning repository root:

```sh
python experiments/semantic-intent/factor_study.py prepare \
  --checkpoint output/semantic-factors-v1/pilot-1/execution-2 \
  --destination output/semantic-factor-study-v1/execution-1
```

The sealed study stays `resourceWindow: pending`. Actual model/tokenizer imports
require a separately confirmed exclusive window. Its private local JSON has
`id`, `approvalRef`, literal boolean `confirmed`, `startUtcMs` and `endUtcMs`.
Only record confirmation after the current resource reservation is established;
an old release, idle snapshot or elapsed time is insufficient. No game or remote
feature flag is enabled by this metadata.

After that reservation, run arms serially with `run --study .../study.json
--window .../confirmed-window.json --arm A`, then `--arm B`, then
`--arm B-evaluate`. B uses the original base/seed/batch/optimizer/query and exact
batch prefix, not a missing-state checkpoint resume. B-evaluate always requests
the full3000-row public development population. The parent stops only its owned
worker session on window expiry, source drift or foreign candidate processes;
unknown jobs are not silently exempted or terminated. A worker failure, including
a post-result failure, cannot become success. Interrupted receipts remain incomplete.
Every arm requires a new unused output/execution path; prepare a new immutable
epoch to repeat a stopped arm and preserve all previous artifacts.

A records8correlated public inputs in both arms, with one actual backbone call per
arm/request. Original encoded tokens, padding, prepared model input and known
processed counts remain separate. Failed/unobserved/multiple forwards retain
unknown processed-token accounting; they cannot establish compatibility. Raw
score/selection/IR agreement is not semantic correctness, independence, confidence
or host latency qualification. Its timing is a paired diagnostic, never a warmup
or proof of the whole250ms SLA. CPU tests use explicitly labelled lightweight
runtime doubles and do not import an actual model or GPU backend.

Independent calibration/final banks, confidence fitting, actor/world dispatch,
production publication and all rollout remain held. C/D/E and useful bundles
follow the predeclared factor plan within15profiles per cycle; no failed case,
field, original accuracy oracle or90%/250ms/zero-wrong gate may be weakened.

### Matched flow-language contrast (unqualified, TDR0047)

The research-only `language_coverage.py --variant flow-language-contrast`
prepares a paired alternative to the existing additive-binding corpus. It
changes only alternating active request surfaces in each of the four flow
directions, with three direction-preserving natural constructions per flow.
It uses the same sealed public original training source and copies development
bytes unchanged. All other labels, candidate ordering, character knowledge,
inactive rows and the original control are retained. This is not runtime
recognition, confidence calibration, or an approved new trained model.
A prepared corpus/study is metadata only; no model calls occur on preparation.
Any real training and independent held-out test require explicit separate
admission and exact-source CI/coverage gates. The 48 exposed probes are not
training material, and all release gates remain unchanged.

To bind both fresh arms before execution, prepare their study manifests at the
same declared rate, seed, batch size and update horizon. Run
`paired_flow_trial.py --control <study.json> --control-sha <sha256>
--candidate <study.json> --candidate-sha <sha256>` and retain its JSON receipt
and exact digest in a new private run directory. It verifies both existing
sealed studies without model imports, then additionally checks unchanged
non-data config, menus, classes, row identities, development bytes, and the
actual trainer's scheduled batch row IDs. It rejects arms with pre-existing
execution artifacts. Receipt is evidence of the declared pair, not resource
permission, model readiness, independent accuracy, or trusted time-stamping.

For either arm's guarded `language_trial.py` phase, pass `--paired-bindings`
pointing to JSON with keys `receipt`, `receiptSha`, `control`, `controlSha`,
`candidate`, and `candidateSha` (file paths and SHA256 strings). The new flow
candidate requires this binding. The additive control remains backwards
compatible for unrelated prior experiments; a matched experiment should use
the same pair receipt for every arm. The guarded executor verifies the receipt
before and after execution and records its hash with the existing immutable
phase evidence. This does not grant resource authority or train a model.
