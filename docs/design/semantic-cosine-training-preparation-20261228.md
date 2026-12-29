# Fixed cosine training control prepared, 28 December 2026

Tasks ai#72 / ai-game#154 and ai#93; Feature site#2606 / Story site#2614.
ADR0017/TDR0034 at67b899a preceded requirements-first tests and implementation.
All four actor flags off;90%independently calibrated complete-binding confidence,
full250msdeadline and all accuracy checks unchanged.

The opt-in literal-cosine-training.v1 profile declares a fixed6,000global-step
cosine rate from0.0001to0.00001. It uses the restored committed optimizer step,
independent of the current worker target. The complete schedule stays in the
source/profile/config and every full-state contract. A local explicit training
facade copies only the effective learningRate into the unchanged original AdamW
function; every other optimizer setting and tensor/gradient/clipping/bias-correction
operation stays. Every update journals its effective rate. There is no mutable
scheduler cursor, extra model call, input-token change or inference schedule.

Tests first fail with six missing-module errors, then all six pass. They verify
rate endpoints/interior/strict monotonicity and invalid/bool/nonfinite/drift rejection;
original numeric AdamW/clipping composition; unchanged caller config/globals; a
numeric50versus25+restore+25trajectory with deliberate state perturbation and no
rate restart; identical literal context/query tokens; full-contract schedule binding;
original factory/local facade; CLI/source closure and unchanged older profiles.
These CPU arithmetic/double tests do not replace the separate real model proof.

All414local CPU tests pass (229TypeScript,178semantic,7resource), types/research
types/lint/build/pack/runtime audit (zero vulnerabilities). No dependency or public
API/package-content change. Actual combinedLCOV includes every changed executable,
including the new module and source-closure integration:4,392/4,592lines(95.644599%),
2,221/2,681branches(82.842223%),614/646functions(95.046440%),58unique sources.
Actual combined report SHA256:`9f615bacb73d0c40af5ec215984d0e788dfc42d8dacaffa9c002543ecb7b905e`.

All original3,000real-tokenizer sequences, positions, packet/ranges and digests are
byte-identical to admitted literal-mentions.v1. Max1394tokens, no truncation.
All6,000CPU effective rates match the explicit declared t-first formula exactly;
no tolerance/rounding added. All seven profiles separately prepare/verify in fresh
CPU processes with zero MLX/numpy/transformers imports. Token audit loads only the
local tokenizer. Model loads/training/inference calls remain zero.

The initial v1CPU checker associated pi multiplication before division, while the
written declaration and runtime compute t first. The exact check correctly caught
a last-bit difference. Preserve that partial v1tree/script/failure record. A separate
v2checker follows the declaration's operation order, retaining exact equality and
unchanged runtime source; no tolerance, model retry or relaxed check.

Study file SHA256:`c9a9a9a00eab627ca492f56ea2cb4bf45c10b7e7ccf2a0c91fc1a973837643d4`;35sealed source files.
Local evidence: semantic-intent-ai/output/semantic-cosine-training-v2, including
token-fit-audit.json,token-digests.jsonl,step-rate-audit.jsonl and seven fresh logs.

Exact pushed-source CI and clean source/study sealing precede any model use.
TDR0031/0032/0033 finish unchanged first. This configuration then needs its own
real labelled50versus25+restore+25proof after deliberate PRNG perturbation, including
every loss/batch/clipping/effective rate and all60parameter/120moment/PRNG bytes.
Only success permits fresh training/all original3,000evaluation and unchanged
budget allocation. This is changed optimizer maths, not parity with fixed-rate
training; the required proof compares its own uninterrupted and resumed trajectory.

No semantic quality, calibrated confidence or host-SLA claim. Known public data is
not freshheldout/full30,000catalogue/nativehost qualification. confidence/binding null,
independentSamples0/qualified:false. PR92draft/tasksopenInProgress; no promotion,
provider/voice/world action, merge, publication or rollout. Allflags0/90%/250ms/accuracy
unchanged; source/clock/time/owned-cleanup and one-backbone accounting remain.
