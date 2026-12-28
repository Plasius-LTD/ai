# TDR0018: Exact checkpoint and continuation validation

Task ai#93 / Feature site#2606 / Story site#2614. Before implementation; current 4,500 plan
continues in its sealed source tree. All actor flags and services flag remain off.

Build repository-only full-state storage/orchestration under ADR0015. Reuse the
original verified maths/factory/preparation/evaluator. A new loop is needed because
the immutable original runner has no checkpoint hooks; do not patch its source,
loader, optimiser or inference. Do not evaluate or reconstruct the old interrupted
5,249 state. Ordinary legacy runs and all prior artifact identities stay intact.

Predeclare exact candidate horizons [3,000,4,500,6,000] on the already sealed G-data
learning-rate candidate (0.0002,seed17,batch4,originalbase/query/architecture and
other optimiser fields). First horizon matches TDR0017. Advance only after a full
prior result if more improvement is needed. Restore full state, never reset or
approximate moments/RNG. Each stage and snapshot has a separate immutable admission.
Source/data/base/optimiser/architecture/runtime invariants remain identical;
only declared target horizon/cursor changes. Shared75/20minute caps and strict
clock/source/owned cleanup remain; other processes never veto and no new resource
reservation is needed. Every executed candidate scores all3,000original public
cases with unchanged golds/caps/90%confidence/250ms/accuracy checks and bucket32.

Checkpoint every1,000 accepted updates and at the declared horizon. Atomically
commit tensors, moments, PRNG, exact prefix, cursor and digests, with no symlinks,
overwrite, incomplete inventory or unbound state accepted. A completed-horizon
artifact may be evaluated; a resume-only intermediate may not. Retain every old
failed/uncommitted journal. Report new physical forwards and logical committed
prefix separately; copied training provenance is not fresh compute or score reuse.

Requirements-first CPU tests: roundtrip/atomic publication, missing/corrupt or
rehashed state, source/config/rate/data/base/runtime drift, tensor shape/dtype/
finiteness, missing moments/RNG, cursor/plan/journal changes, overwrite/symlink/
path protections, interrupted writes, failure cleanup, exact continuation and
immutable legacy-compatible completion artifacts. All changed executables in
actual combinedLCOV>=80; full tests/types/lint/build/pack/audit/exactCI beforeGPU.

Then run a separately admitted compatibility diagnostic on the same public corpus:
50 original uninterrupted updates versus25new-loop updates plus exact restore and
25more. Same seed/batches/learning rate; compare every loss/batch, final trainable
weights, moments and RNG exactly. Three owned workers run serially with10minute
shared caps, no inference quality claim or confidence fit. Any mismatch blocks
candidate continuation; retain every failure. Only after parity may the fixed
candidate stages execute. No early selection, private bank, provider/voice/world
action, merge, publication or rollout. Tasks/model qualification remain open.

Checkpoint compatibility additionally records a passive trace of the unchanged original50 runner's final local tensors/moments; it never replaces its function or alters arithmetic. New resume worker deliberately advances PRNG once before restoring25, then exact final state proves that restore replaces the perturbation. This is a compatibility diagnostic, not a latency or independent accuracy benchmark.

## Installed-runtime adapter correction

The first real original50 control completed; part25 stopped before any updates
because the installed MLX0.33 random state is an iterable `_RandomState` sentinel,
not a mutable Python list. Guard/cleanup/source checks passed and no candidate
ran. Preserve that entire failure; do not reinterpret it as compatible.

Read the actual one-key uint32[2] state through iteration. Restore its exact two
32-bit words via the public `random.seed(uint64)` API, which maps the high/low
32-bit words directly into the key; this restores the saved current key, never
the initial training seed. Validate representation/range and exact resulting key.
No private setter, module shadowing, slice assignment or approximate PRNG state.
Requirements-first CPU sentinel doubles cover nonmutable state and high-word
preservation; rerun full source/coverage/CI, then a fresh original50/part25/resume50
comparison under a new outer source identity. Old snapshots remain immutable.

The pinned upstream [random.cpp](https://github.com/ml-explore/mlx/blob/v0.33.0/python/src/random.cpp)
exposes the iterable sentinel and public seed update on the calling thread;
[key construction](https://github.com/ml-explore/mlx/blob/v0.33.0/mlx/random.cpp)
uses the high and low32bits without changing their values. Real parity remains
mandatory regardless of API/source evidence.
