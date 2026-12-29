# Exact semantic training-state preparation

Task ai#93, Feature site#2606, Story site#2614, ADR0015 and TDR0018. Reuse the
frozen experiment factory, grouped loss, AdamW, batch plan, forward observer and
legacy evaluator. The new modules add storage/orchestration only; no public
package export, game service, model promotion or rollout. All actor flags stay off.

`training_state.py` commits owner-only complete snapshots via fsync and atomic
directory rename under a nonblocking publication lock. An expected manifest SHA
binds exact regular-file inventories. Validate configuration/runtime/source/data/
base identities, tensor signatures/finiteness, every moment, PRNG, cursor and
entire batch-prefix journal before restoring. Original frozen failures remain.

`durable_training.py` rebuilds only immutable base tensors and uses original
training math. Snapshot every1,000updates plus declared horizon. New executions
report new physical forwards separately from historical committed updates.
Interrupted snapshots resume their same target after owned cleanup; completed
snapshots extend only3,000->4,500->6,000 after full prior evaluation. A resume-only
snapshot cannot be evaluated. Full horizon writes legacy-compatible completion
artifacts so the existing sealed rate runner scores all3,000original requests.

`durable_trial.py` seals all parent/current sources before dependency/model
imports. Parent is the already prepared G-data rate0.0002 study, SHA
 dffdae03c288c9e082a7c8fd2af9c64891f60845108a26faa080ce1b230fee47.
A fixed role/target, immutable new execution, bound study and current shared
operator budget are mandatory. Original shared-resource clock/source/monotonic/
wall-time/owned-cleanup guards are reused unchanged. Other processes never veto.

Execution sequence, after source CI passes:

1. `prepare --parent <rate-study> --parent-sha <sha> --destination <outer-study-root>`.
2. `run --role original --updates 50` and `run --role part --updates 25`, serially.
3. `run --role resume --updates 50 --resume '["<part-snapshot>","<manifest-sha>","<part-states-root>"]'`.
4. `compare --original <root> --part <root> --resumed <root> --destination <proof.json>`.
5. Only after exact proof, `run --role candidate --updates 3000 --parity '["<proof.json>","<proof-sha>"]'`.
6. Use the immutable parent rate runner's `evaluate-padded` on the completed stage's
   `study.json`; full original requests/golds/90%/250ms/accuracy gates unchanged.

Every run also needs `--study`, `--expected-sha`, `--destination`, `--budget`.
Compatibility workers have10minute shared caps; candidate75minutes, evaluation20.
The original50 diagnostic uses a passive Python trace to retain final local
parameters/moments without modifying the immutable function, loader or maths.
The resume diagnostic deliberately perturbs PRNG before restoring it. Compare
all50losses/batches, final trainable tensors, both moments and PRNG exactly.
Byte-identical state/weight files and bound cleanup/source receipts are required;
a mismatch blocks all candidate use. Independent samples remain0, qualified:false.
Compatibility success proves state continuation, never model accuracy or host SLA.

CPU tests include corruption/rehashed incompatible states, incomplete inventory,
source/runtime/config/cursor/shape/dtype/PRNG/moment drift, write/rename failures,
symlink/escape/overwrite protections, interruption, exact synthetic continuation,
legacy artifact verification, fixed role/target/admissions, guard receipts,
compatibility proof and CLI binding failures. CPU engines are explicit doubles.
Real MLX parity is an additional mandatory gate before candidate execution.

Local source validation:229TypeScript tests and126semantic+7resource CPU tests
pass. Lint, public/research types, build, public pack checks and runtime dependency
audit pass. Actual combinedLCOV:3,802/4,002lines(95.00%),2,049/2,443branches
(83.87%),545/577functions(94.45%). All three new executable files appear with
>=97%line coverage each; doubles do not count as real compatibility or accuracy.
Exact post-push CI and real compatibility are still required before model use.
