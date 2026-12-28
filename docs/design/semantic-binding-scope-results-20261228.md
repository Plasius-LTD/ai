# Binding-scope instructions: full failed comparison

Task ai#72 / ai-game#154 / Story site#2614 / Feature site#2606. TDR0014.
The requested elimination of 144 wrong proposals, including 60 regressions,
is NOT complete. Retain the completed convergence baseline; retain none of the
three new instruction profiles. All actor flags remain off and PR92 held/draft.

All profiles scored every one of the same 3,000 public development cases. Saved
weights, choices, knowledge, row order and gold labels stayed fixed. Static
contracts were prepended to the complete context; each original packet is kept
in the raw record. There was no word-dependent answer selection, output repair,
score reuse, retry or prefix-based selection. Every error remains in the result.

| Metric | Baseline | Identity/prohibition | Target/predicate | Combined |
| --- | ---: | ---: | ---: | ---: |
| Exact intent | 2,856 | 2,750 | 2,741 | 2,483 |
| Wrong raw ACT proposals | 144 | 245 | 252 | 285 |
| Withheld clear requests | 0 | 0 | 4 | 24 |
| Other wrong interpretations | 0 | 5 | 3 | 208 |
| Deadline misses | 0 | 1 | 0 | 0 |
| Execution errors | 0 | 0 | 0 | 0 |
| Fixed baseline errors | — | 41 | 33 | 43 |
| Remaining baseline errors | 144 | 103 | 111 | 101 |
| New regressions against baseline | — | 147 | 148 | 416 |
| Fixed members of prior 60 regressions | — | 22 | 19 | 22 |

Incorrect inactive interpretations and withheld actions are failures too. The
combined contract's unresolved-field mistakes explain much of its large decline;
none is hidden by counting only wrong ACT proposals. Fixing selected old errors
while creating many new ones is not progress against the acceptance criteria.

Observed interpretation p95/max milliseconds: identity152.549/252.138,
target162.836/182.725, combined152.990/200.387. One measured deadline miss is
retained. Timings include complete tokenisation/scoring/selection/IR assembly,
not the full native catalogue/target/action host. Shared-resource observations
are not an exclusive performance claim or proof of a full host SLA.

An independent artifact audit verifies all 9,000 actual forwards, unchanged IDs,
labels, knowledge/menus and original packets, exact suffix transformations,
complete raw token accounting and exact-intent flags. Each arm's guard exited0
with source integrity and successful owned cleanup. Other Python candidates were
observed without admission veto; actual GPU activity was not inferred from them.
No calibrated confidence was supplied or fitted; qualified:false throughout.

Study:33c4a30c2e2c8ba3471fb77410e1caf2a7bb6b2b62e321b6179606a71c258037.
Weights:7b43d1d454c47e6b89807d8a77fbb450a8cd689133ce6f090793197a7bbb4fb5.
Raw identity:65525c14ee4354181d69f2ae279c845b6b9a9f23c3cc53526bfbc91a169536fb.
Raw target:e01cb763a353abc1a2e57549f76faabc4e07fb56243a073e5cbc455abf367bb2.
Raw combined:ba8cdae3379a2267b3bd1f6a0f9779199df068c04a57a97b121a6433d6252642.
Private artifacts:output/semantic-binding-scope-v1/execution-1, including full
case lists and evidence manifest. Previous models, failures and source paths stay
intact. These are exposed public constructions, not fresh/independent tests.

Executable-source CI52255304120 passed for4bc10a0 before all model scoring.
229TS+116CPU tests,94.46%real combined line coverage/all changed executables,
unchanged80%gates/types/lint/build/pack/audit passed. The separate TDR0015 binding
curriculum has subsequently passed229TS+119CPU tests and exact source
CI52257615784 for c61a4dc before training. Its fixed fresh-base6,000-update
candidate keeps architecture/query/optimizer/seed/batch count unchanged; it does
not use a prefix winner. Actual new training quality remains unmeasured.

>=.90 independently calibrated complete binding, full250ms,100%-exact-clear and
zero wrong raw proposals/dispatches remain unchanged. No private bank, fit,
paid provider, voice, world operation, merge, publication or rollout. Tasks and
model/full-suite qualification remain open. Result-document CI is verified after
its own push; source CI does not qualify the failed model.
