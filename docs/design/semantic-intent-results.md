# Semantic intent qualification status

Work remains in progress under [ai#72](https://github.com/Plasius-LTD/ai/issues/72)
and [ai-game#154](https://github.com/Plasius-LTD/ai-game/issues/154).
No production semantic model is qualified or enabled.

The [27 December controlled continuation](semantic-factor-window-20261227.md)
completed3,000 training updates. On the same249-row public-development prefix,
complete-intent accuracy improved5→116, but66 requests missed250ms and every
cancellation still proposed ACT. The evaluation is partial and unqualified;
the original failures below remain preserved.

## Public host checks

The deterministic catalogue contains exactly 10,000 known spells, 5,000 known
other actions, 10,000 dynamic spells and 5,000 dynamic actions. It combines five
operations, ten resources, twenty directed role pairs, three forms and ten
magnitudes. The model receives none of these tests' expected results.

All 30,000 complete semantic queries and all 30,000 reversed-role counterparts
matched their expected identity. Twenty-four ambiguity, prohibition and unknown
contrasts and ten supplied-IR current-target/condition checks also passed. No
neural model was called by these tests.

A frozen test-file run recorded forward lookup p95 0.334 ms / max 2.622 ms and
reverse lookup p95 0.335 ms / max 1.529 ms. Registration took 249.290 ms and occurs
outside request resolution. These are CPU lookup observations under potentially
concurrent validation, not isolated end-to-end SLA or language-model evidence.
Its local receipt SHA256 is
`9cb244f3edc13ed96c741fb3c4c1599b1ef63dd4893726f5a3f899898291e216`.
An overlapping coverage run observed test-source drift and is retained as such;
it is not the final frozen-source qualification receipt.

Core regressions cover scoped verified learning, moving targets, fact changes,
revocation, explicit corrections, correction/authority races, missing flags,
unknown conditions, role direction, effect co-occurrence, phrase collisions,
model/pipeline calibration identity and the unchanged admission policy.
Unit-calibration examples are synthetic test fixtures, not production fits.

Final local source validation passed 132 TypeScript tests and 40 CPU-only Python
contract/diagnostic tests. Combined line coverage is 90.52%, with every changed
runtime/experiment source present in LCOV. Typecheck, strict test-file checking,
lint, ESM/CJS build, public-package validation and the runtime npm security audit
passed; the audit reported zero runtime dependency vulnerabilities. These are
host/tooling checks and do not qualify the failed language model. Branch CI is
verified separately after push.

## Real pretrained development probe

A public four-request zero-shot probe used the local pretrained Qwen0.5B model,
with one actual transformer-backbone invocation per request and no generated text.
The host scored candidate semantic fields using the pretrained tied-embedding
Yes/No directions and assembled their values. This is a baseline, not the former
fine-tuned action-binding checkpoint relabelled as a semantic model.

| Measure | Original development result |
| --- | --- |
| Complete semantic-field accuracy | **0/4 — failed** |
| Input tokens | 978–980 per request |
| Generated tokens | 0 |
| Actual backbone invocations | 1 per request |
| Interpretation elapsed time | 87.914–186.371 ms |
| Interpretation deadline misses | 0 |
| Confidence fit / dispatch admission | None |
| Private calibration/final inputs read | 0 |
| Qualification | **Blocked by accuracy** |

Timing includes packet construction, tokenization, the model and semantic
assembly. It excludes the TypeScript catalogue/target/confidence/authority path
and transport, so it does not prove the full 250 ms requirement. Model loading was
recorded separately. No warmup, retry or score cache preceded the recorded calls.
All original predictions, source/model hashes and resource checks are retained in
an immutable local development epoch; failed results are not overwritten.

## Fine-tuned pilot and interrupted development prefix

The first monitored training attempt stopped after 97/200 updates when a foreign
Python process appeared; no checkpoint was produced. A separately recorded second
attempt completed all 200 updates with no resource-monitor violation and saved a
new semantic-factor checkpoint. It used 800 training observations from the frozen
12,000-row training bank. Training tokenization audited all 12,000 training and
3,000 development rows, with a maximum of 1,157 tokens and no truncation. Token
auditing made no development backbone calls.

The subsequent public development run was interrupted by another unidentified
Python process after 496 recorded observations. The process had disappeared before
inspection; neither CPU-only nor competing GPU use has been established. No full
development summary was produced. The prefix is **failed, interrupted development
evidence**, not a completed test bank or a fresh held-out result.

| Measure | Recorded 496-observation prefix |
| --- | --- |
| Exact semantic IR | **10/496 — failed** |
| Exact complete latent field selection | 5/496 |
| Exact ACT semantic IR | 5/249 |
| Wait requests proposed as ACT | 158/165 |
| Clarification requests with correct unresolved marker | 0/82 |
| Deadline misses | **198/496 — failed** |
| Actual encoded input tokens | 1,094–1,154 per completed observation |
| Total recorded encoded input tokens | 556,587 |
| Interpretation p50 / p95 / maximum | 160.482 / 1,024.222 / 2,522.258 ms |
| Fit, admitted game dispatch, private inputs | None |

Any in-flight interrupted observation is not assigned fabricated token counts or
an inferred outcome. Earlier outcomes remain immutable if development resumes.
The latency scope remains interpretation only, not a complete game decision.
The absent fit and dispatch do not convert wrong raw intentions into successes.

The failure is broader than output formatting. Authorization, unresolved meaning,
prohibition roles and conditions need improvement. Exact input-shape compilation
may contribute to latency, but repeated shapes were also late, and latency worsened
over the observed prefix. Padding alone is not an established solution. See
[TDR 0002](../tdrs/tdr-0002-semantic-factor-ablations.md) for controlled next tests.

## Resource diagnostics

A 120-second CPU-only observation captured no recurrence of the unidentified
processes. A separately controlled, source-known CPU-only Python child nevertheless
showed generic Metal-related `vmmap` mappings. These mappings cannot prove active
GPU or model use. The minimal observer retains classifications and path hashes,
without arguments, environment variables or file contents; it does not silently
exempt unknown jobs or change the existing guards. Resource-window coordination
remains required before further actual-model experiments.

## Remaining gates

A grouped-loss fine-tuning experiment needs a declared training exposure inventory
and construction-disjoint development set. The demonstration scorer covers one
composite effect and a bounded ontology; it cannot establish support for arbitrary
multi-effect input, registered phrase extraction or the whole core IR contract.
These limitations remain failures for any corresponding clear requirement.

Independent held-out language banks remain metadata-only until development gates
and exposure audits are ready. Confidence calibration, frozen first-pass tests,
chronological verified-learning episodes, complete provider latency, package CI and
released-package game integration remain outstanding. Earlier Lantern/C600 raw
failures remain preserved and do not become successes under this new path.

The minimum confidence is still 0.90, the whole-decision deadline is still 250 ms,
and clear/exact accuracy remains 100% with zero wrong raw action/target proposals
or incorrect dispatches. Withholding a clear action does not satisfy accuracy.
