# TDR0019: Add binding language without removing earlier coverage

Task ai#72 / ai-game#154, Feature site#2606, Story site#2614. All four actor flags
remain off. This design precedes implementation and any new model execution.

Both replacing-curriculum runs fixed part of the144errors but regressed more
previously correct requests. Hypothesis: removing3,000G training rows loses useful
coverage. Test an additive corpus retaining all12,000G rows verbatim, then adding
only the3,000authored binding replacements with unique namespaced row IDs. Preserve
original menus/knowledge/labels and development bytes; no gold-driven output repair,
private data, evaluation phrases copied into training or inference heuristic.

Expected full training population15,000:9,375ACT/3,750WAIT/1,875CLARIFY, preserving
class proportions. The first12,000rows exactly equal G's dictionaries, including
IDs/order; appended binding rows preserve their complete authored packets and
semantic labels, with only row identity namespaced. No repeated inference score
or prior training step is claimed as new compute. Inventory records both authors.
Existing coverage/retained/binding variants keep their populations and semantics.

Use the established0.0002rate parent and stateless original model/factory/query/
AdamW/batch4/seed17. Data is the only new factor against the higher-rate candidate.
Predeclare horizons3,000/4,500/6,000 with exact full-state continuation and full
original3,000request evaluation at every completed horizon; only continue after
complete prior evidence if improvement is needed. No stage exceeds the unchanged
75minute shared training cap; scoring20minutes, compatibility10minutes. Strict
source/clock/time/owned cleanup, other-process observation and no model overlap
remain. Do not interrupt or mutate an already sealed running study.

Requirements-first tests: exact G retention, exactly quarter-per-mode additions,
unique row identities, unchanged golds/menus/knowledge/packets, copied development,
class balance, deterministic authorship, rejected corruption/source drift/overlap,
old variant behavior, complete source closure, immutable admitted configurations,
all changed executables in real combinedLCOV>=80. Full local/source CI beforeGPU.
Repeat real original50-versus25+restore+25 parity on the new sealed study before
candidate use. Failed controls/candidates stay immutable and unqualified.

Every model scores the entire original public population, including144remaining
errors and prior60regressions. Keep>=90%independently calibrated complete binding,
full250ms,100%-exact-clear/zero-wrong proposals and dispatch checks unchanged. No
confidence fit, private-bank prediction, warmup, cached score, retry, provider,
voice, world action, merge, publication or rollout. Public-development success
alone is not fresh held-out/full30,000catalogue/native-host qualification.
