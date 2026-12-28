# TDR0021: Match field-role instructions in training and inference

Task ai#72 / ai-game#154, Feature site#2606, Story site#2614. Design precedes
implementation; all actor flags/90%/250ms/accuracy/resource protections unchanged.

The existing field-context.v1 defines authority, requested versus excluded
resources, literal identities, target policies, conditions and canonical unused
protocol fields. Earlier instruction probes changed inference context on an
already trained model. Test matching this existing static profile during both
training and evaluation, rather than assuming the inference-only failures settle
its usefulness. It supplies interface semantics, never request-specific golds.

Reuse context_profiles.declaration, original frozen factory/loss/AdamW/evaluator,
full-state storage and shared guard. Keep all G source data bytes, original
requests/golds/menus/knowledge, base/query, batch4/seed17, optimiser0.0001 and
3,000/4,500/6,000fixed horizons. Start fresh from the original base. Explicitly
record the input-profile declaration/digest in configuration, admissions and raw
compute accounting. No old failed checkpoint is warmstarted or relabelled.

Use a stateless tokenizer view: only the original structured context segment gets
the fixed prefix; internal protocol field-choice segments remain unchanged. No
player phrase interpretation, field choice, defaults remapping or answer repair.
Prefixing/tokenisation stays inside the original per-request timer. Preserve raw
original packets and record the actual profiled token digest/count separately.
Reject unknown/mismatched profiles and unsupported segment schemas; do not truncate.

A separately admitted compatibility check uses a clearly labelled new-loop
uninterrupted50reference versus25+restore+25 with the same profiled inputs. This
is not called the unmodified original-runner control: the immutable original
runner has no input-profile hook. The original factory/maths remain reused and
previous unprofiled exact parity remains preserved. Compare every loss/batch and
all final weights/moments/PRNG; deliberately perturb PRNG before restore. Any
mismatch blocks candidate use. IndependentSamples0/qualified:false.

Requirements-first tests cover profile identity/hash, exact static context prefix,
unchanged query encoding, generic structured contexts, no gold/body mutation,
unknown schema rejection, identical train/evaluation encoding, pinned source/
config/data/base/runtime identity, complete CLI/admissions/cleanup, correct
reference labels, exact continuation and all3,000original requests. Real combined
LCOV>=80 includes every changed executable; full local/sourceCI beforeGPU.

Train75minute/evaluate20minute/compatibility10minute shared caps, strict clocks/
source/time/owned cleanup, other-process observation and owned GPU serialization
stay. Complete all original3,000requests at every selected horizon; no partial
selection, warmup, score cache, hidden retries, provider/voice/world action, private
bank, confidence fit, merge/publication/rollout. Public-development success alone
is not fresh held-out/full30,000catalogue/native-host or calibrated qualification.
