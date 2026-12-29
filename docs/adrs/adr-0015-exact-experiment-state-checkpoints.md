# ADR0015: Exact state checkpoints for admitted ML experiments

Status: accepted for repository-only research tooling.
Task ai#93 / Feature site#2606 / Story site#2614; services flag harmony.actor.services.enabled
remains off. No public foundation export, game service or world authority changes.

## Context

The binding trial lost 5,249 completed updates when the mandatory clock guard
stopped its worker. Final weights alone cannot resume AdamW exactly. Existing
@plasius/training checkpoints describe game progression, not ML optimiser state.
The reusable AI experiment maths/factory/evaluator exist; durable orchestration
and full-state storage do not. Frozen sources and every old failure must remain.

## Decision

Add opt-in research orchestration reusing the verified original preparation,
collation, loss, AdamW, model factory, forward counter and evaluator. Preserve
legacy entry points. Store trainable tensors, every AdamW moment, actual training-thread
PRNG state, completed step, exact batch-prefix journal and pinned configuration,
base, data, source and runtime identities. Supported architecture is the existing
stateless full-context lora4-r8-mlp with zero dropout and no attention cache.
Frozen base tensors are reconstructed only from the pinned immutable base files.

Commit complete snapshots in an owner-only temporary directory, flush files,
then atomically rename the directory. Require the expected manifest digest and
exact inventories before loading. Validate tensor keys/shapes/dtypes/finiteness,
moment completeness, RNG structure, journal/plan cursor and identity invariants.
Reject weights-only, partial, stale, rehashed incompatible and cross-runtime state.
Never reconstruct missing optimiser moments or use an incomplete checkpoint.

Resume into a new immutable execution directory. Retain old uncommitted update
logs and failures. Distinguish actual new forwards from the committed historical
trajectory; never substitute historical inference scores. Continuation to a
predeclared horizon is exact state continuation, not a weight-only warmstart.
Periodic snapshots and declared completed horizons are distinct artifact kinds.

Keep strict clock/source/budget checks, shared-resource observation and owned-only
cleanup unchanged. Source/CPU/coverage/CI gates precede GPU compatibility checks;
real uninterrupted-versus-resumed parity must pass before a candidate uses state
continuation. Every executed model still evaluates the full original population
and unchanged >=.90/full250ms/100%-clear/zero-wrong gates. No confidence fitting,
private-bank predictions, provider calls, voice, world dispatch or rollout.

## Consequences

Snapshots use additional disk and synchronous I/O, while avoiding full restarts.
Runtime/architecture changes require new compatibility evidence. Existing broken
runs lacking full state remain broken; this cannot recover their lost tensors.
Model quality remains independent of successful snapshot storage or parity.

The MLX [state-capture documentation](https://ml-explore.github.io/mlx/build/html/usage/compile.html)
includes random state alongside model and optimiser state. Capture and restore
it on the single owned training thread; runtime compatibility is measured.
