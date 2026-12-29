# Matched field-role training preparation

Task ai#72 / ai-game#154, Feature site#2606, Story site#2614; TDR0021 design4c598b8
preceded implementation. All actor flags off; unchanged90%/250ms/accuracy gates.

`role_profile.py` reuses the existing field-context.v1 declaration and unchanged
original model factory. A stateless tokenizer view prefixes only original
structured-context segments; internal protocol field-choice segments pass through
unchanged. It interprets no player phrases and chooses no field/action/target.
Original requests/golds/menus/knowledge/source bytes remain unchanged. The added
text defines interface roles, including identity/prohibition/authority/target/
condition and canonical unused protocol fields, without request-specific answers.

Training and inference use the same view. Context validation/prefixing/tokenisation
are inside the original request timer. Raw packets remain original; records bind
the declared profile and actual encoded token SHA/count. A CPU-only audit using
the pinned real tokenizer checked every3,000development request: exactly310added
tokens; original maximum1,157,profiled maximum1,467,all complete below4,096. No
model was loaded; token fit is not a latency or quality result.

`role_training.py` seals the completed unprofiled G6,000/rate0.0001control, then
derives fresh3,000/4,500/6,000stages with only the declared input profile added.
Reuse original base/query/factory/loss/AdamW, batch4/seed17, exact full-state storage
and strict shared guards. No failed parent weights are warmstarted or promoted.

Compatibility uses explicitly labelled **profiled-loop uninterrupted50** reference
versus25+restore+25, including deliberate PRNG perturbation. The original frozen
runner lacks this input hook, so this is not described as its unmodified control.
Previous unprofiled original-loop parity remains preserved. Shared comparison and
continuation helpers accept explicit verified adapters while keeping legacy
defaults unchanged. Verify every loss/batch/final tensor/moment/PRNG; any mismatch
blocks candidate use. All evidence remains independentSamples0/qualified:false.

CLI: `prepare --parent <completed-G-study> --parent-sha <sha> --destination <new-root>`;
then serial `run` roles reference50,part25,resume50,`compare`, and only after exact
proof `run --role candidate --updates 3000`, followed by `evaluate`. All run/evaluate
commands require sealed study/hash, immutable destination and current shared budget;
continuations also bind prior snapshot/proof. Full3,000original requests at every
completed horizon.75minute train/20minute evaluate/10minute compatibility caps,
strict clocks/source/time/owned cleanup and other-process observation unchanged.

Requirements-first CPU tests cover exact context-only encoding/unchanged queries,
profile/hash/schema rejection, no source mutation, identical train/inference
representation, source-before-import checks, labelled reference parity, exact
synthetic continuation, factory/runtime cleanup, full original3,000records and
actual token accounting, immutable CLI/budgets/guard failures and legacy defaults.
229TS+141semantic+7resource CPU tests pass; lint, public/research types, dual build,
public package checks and runtime audit pass. Actual combinedLCOV4,162/4,362lines
(95.41%),2,145/2,589branches(82.85%),584/616functions(94.81%); every changed
executable present. Exact post-push[CI52313609287](https://github.com/Plasius-LTD/ai/actions/runs/52313609287)
passed for2690eae before the real profiled compatibility check began. Exact
profiled parity remains required before candidate training.

This document records preparation and admission, not a candidate quality result.
No confidence fitting, subset, warmup, score cache,
hidden retry, private bank, provider/voice/world action, merge/publication/rollout.
Success on known public development would still require independent confidence,
fresh held-out/full30,000catalogue/native-host qualification. PR92/tasks stay open.
