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
