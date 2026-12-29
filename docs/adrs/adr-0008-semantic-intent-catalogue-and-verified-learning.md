# ADR 0008: Semantic intent, full-catalogue matching and verified learning

Status: Superseded package-placement proposal; retained for research history. ADR0014 keeps this prototype outside the published foundation, in accordance with ADR0006. Its algorithms and qualification requirements below remain research requirements, not a published API or production implementation.

## Context

Harmony needs to resolve player language against 10,000 known spells, 5,000 known
other actions and capacity for a further 10,000 dynamic spells and 5,000 dynamic
actions. Existing actor-safe request, rollout, usage and budget contracts live in
`@plasius/ai`; scorecards live in `@plasius/ai-evals`. Neither package supplies a
semantic catalogue or verified resolver-learning implementation. The local
Lantern interpreter has strong historical grammar coverage but an unqualified
learned fallback. More grammar rules cannot establish unseen-meaning accuracy.

## Decision

Add a provider-independent semantic path to `@plasius/ai`. Interpret the original
request into a typed semantic intent with requested/forbidden effects, conditions,
target selectors and unresolved fields. Effect identities and role bindings are
host-supplied data, not a fixed list of spell IDs. Game mechanics owns catalogue
validation and executable actions. The resolver proposes; it never executes.

Maintain an immutable, versioned catalogue with exact semantic posting indexes.
Match the intent against the full character-known catalogue. Never truncate the
catalogue to eight actions before the semantic decision. Preserve ambiguity and
unknown conditions; an unknown fact is not false. The language provider receives
bounded character-visible context and concept definitions, not 30,000 expanded
action descriptions. Unsupported new concepts remain explicit unknowns.

Reuse AI request envelopes, metrics and rollout contracts. A missing or disabled
actor-services flag prevents new requests. The existing foundation flag alone
does not enable this feature. Inherit `harmony.actor.services.enabled`, default
off, from Feature plasius-ltd-site#2606. Its live registration/integration remains
site#2622; offline qualification does not activate the feature or change flags.

The entire decision budget is 250 ms, including copying, model work, catalogue
matching, target resolution, confidence and authority checks. At most one model
interpretation attempt is permitted. No retries, warmups or hidden proposal
replacements. Retain raw semantic and action proposals before rejection. An
accepted action requires independently calibrated confidence >=0.90, exact
current-catalogue matching and host mechanical authority. Model self-reported
confidence, unique matches and successful execution do not establish intent truth.

Every valid typed model interpretation creates an actor-scoped learning candidate. Verified
intent feedback automatically promotes a semantic resolver entry; no manual
grammar patch is required. Store the semantic plan and target-selection rule,
not the previous target ID or execution result. Re-resolve current targets,
conditions, catalogue versions and authority on every reuse. Bind confirmation
to actor, request, proposal and semantic interpretation. Mechanical success alone,
unconfirmed model output, stale/mismatched feedback and cross-actor feedback cannot
promote an entry. Conflicts quarantine learned reuse; fresh requests can still reach the model.
Verified correction events can clear quarantine. Rejection revokes promoted entries
and invalidates learned proposals still awaiting authority. World laws are never learned
or modified by this mechanism.

## Qualification

Freeze the catalogue, development, confidence-calibration and held-out manifests
before predictions. Separate unseen spell identities, unseen effect compositions,
unseen effect concepts with supplied definitions, and unseen phrasing families.
Use the full 30,000 entries during every catalogue-scale decision. Measure
candidate omission, raw complete accuracy, wrong action/target proposals,
admission coverage, actual tokens, model passes and end-to-end p50/p95/max.

All exact/clear requirements remain 100% correct with zero wrong raw actions or
dispatches; 90% is a per-proposal confidence threshold, not aggregate accuracy.
No timeout, wait, confidence rejection or missing candidate counts as a clear
success. Preserve all earlier failures and regression oracles.

First-pass held-out tests use a frozen resolver with promotion disabled. Evaluate
online learning separately as chronological episodes: prediction, verified
feedback, then a later observation. Learned test inputs remain consumed history;
they never become fresh under another ID. Cached entries receive no new
independence or confidence samples. A real-provider failure or deadline miss
blocks qualification even when deterministic host tests pass.

## Consequences

The core can support new catalogue entries and semantic combinations without
retraining a spell-ID classifier. Language understanding and calibrated
generalisation still require actual provider measurements. Pure contract tests,
synthetic providers and successful full-catalogue lookup are separate evidence;
none proves that a language model understands unseen effects within 250 ms.
