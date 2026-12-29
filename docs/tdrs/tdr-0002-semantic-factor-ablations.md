# TDR 0002: Controlled semantic-factor improvements

Status: proposed experiments; no qualified model or confidence fit.

Resource policy update: [TDR0008](tdr-0008-shared-resource-functional-trials.md)
supersedes the exclusive-window/Python-presence prerequisite for functional
trials by user direction. Historical controlled runs remain unchanged.

The 200-update public development checkpoint failed interpretation and latency
gates. Preserve its model, data, source identities, interrupted raw prefix and
the earlier zero-shot baseline. Do not consume independent calibration/final
banks to debug these failures.

Test each factor independently before combining promising factors. Every arm
needs a new immutable source/config/model/execution identity. Revisited public
development requests remain known development inputs; they do not become fresh
under new IDs. A completed run cannot erase an earlier interrupted first run.

| Factor | Controlled change | Evidence required |
| --- | --- | --- |
| A: inference buckets | Right-pad future positions to training's 32-token buckets; preserve original query indices | Compare actual logits, selections and IR against the same checkpoint; report encoded, padding and processed token counts; measure all latency, including first calls |
| B: training exposure | Increase update count with identical data, seed, batch order prefix, optimizer and query bytes | Show per-field and complete-IR learning curves; no training loss presented as held-out accuracy |
| C: semantic query wording | Explain field role, absence and authorization rather than generic candidate correctness | Measure prohibition/desired-role leakage and condition polarity; include the additional real token/latency cost |
| D: class weighting | Derive mode/unresolved class weights only from frozen training counts | Measure wait/clarify recall and false blocking; retain every original literal field and IR oracle |
| E: field readouts | Use a field-specific scalar readout shared across that field's dynamic choices | Keep the same complete context, dynamic menus, one backbone pass and all labels; measure query-order and cross-field interference |

Do not add a request grammar that decides the answer before the model, narrow
choices using the expected outcome, repair predictions from gold, default away
wrong fields, omit difficult cases, or replace wrong ACTs with automatic success
labels. Keep the 0.90 calibrated admission threshold, full 250 ms limit, 100%
clear/exact requirements and zero wrong raw action/target proposals or dispatches.

No score cache, hidden warmup or per-request retry may conceal compilation or
latency failures. Shape padding is a hypothesis: repeated shapes were late too.
Any model execution requires a known exclusive GPU window. CPU contract tests and
metadata-only preparation can continue while actual-model work is paused.
