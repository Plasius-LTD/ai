# ADR 0009: Adaptive intent contracts and authoritative evidence

- Date: 2026-12-25
- Status: accepted design; qualification and rollout remain gated.
- Work: ai#74; site Story2665 / Feature2606.

## Context

The accepted adaptive recognition plan separates canonical intent meaning from
reusable language templates. Players may deliberately name new intents; background
learning may discover expressions for existing intents without asking for routine
phrase confirmation. Shared templates cannot grant abilities or hidden knowledge.
The isolated semantic draft PR73 does not establish qualified model performance.

## Decision

Follow accepted ADR0006: this package owns provider-independent contracts and pure
validation/helpers. `@plasius/ai-game` owns recognition orchestration; the site
backend owns authenticated storage, evidence capture and final admission;
`@plasius/ai-evals` owns independent qualification; `@plasius/game-runtime` consumes
recorded accepted commands/outcomes outside the recognition lifecycle. Do not add
provider invocation, databases, queues, caches, gameplay or online training here.
The orchestration proposed in PR73 must move downstream before release, without
an ai↔ai-game dependency cycle. Existing released APIs stay source-compatible.

Add versioned DTOs for character-attributed canonical registrations, separate
recognition templates with typed slots, authenticated principal contexts,
transaction-linked field-level evidence, spatial and ordered/delegated bindings,
version/expiry leases and actual model-work metrics. Reuse `@plasius/schema` for
boundary validation and existing AI rollout/request vocabulary. Structural
validation is never authentication, independent calibration or permission to act.

Evidence includes issuer AND derivation. Host-verified independent origins must
cover each semantic claim and declared variability in the same intent transaction.
A model or host-signed model echo, successful execution, nearby input and silence
cannot become its own truth. Unsupported evidence stays pending; source objects
without trusted host verification cannot promote anything. Ingestion does not
require a preceding model candidate. Raw private evidence is not public telemetry.

Deliberate name registration claims a universal name atomically at the host using
one versioned normalization policy; the first valid server acceptance wins.
Canonical meaning and originating-character credit stay stable across controllers.
Ordinary phrasing is contextual and does not reserve names. Player familiarity
follows the player; character experience survives NPC handover separately.

Entity, point, region, direction/orientation and ordered/delegated outputs retain
frames, roles, current observations and occurrence identities. Do not silently
widen the old entity-ID-only binding. Repeated intentions are ordered occurrences;
only transport redelivery of a transaction is idempotent.

## Gates and consequences

Use the separate remote `harmony.actor.services.enabled` descriptor, default off
and fail closed. Its production registration is site#2622. No model or player
route is enabled by contracts. Model-free metrics report zero actual work;
model invocation permits one actual attempt/backbone pass, without retries or
warmup substitution. Literal registration is not automatic confidence1.0.

Every live route still requires independent >=0.90 calibrated admission, complete
host receipt-to-final-authority <=250ms,100%clear success and zero wrong raw
bindings/dispatches. Current-model failures remain preserved. All-route revocation
and final authoritative lease checks are host responsibilities; pure helpers do
not close asynchronous races or establish an atomic transaction.

The site backend's create-only/CAS and same-logical-table/partition Cosmos batch
are the storage primitives. Claim/receipt/journal/outbox are atomic within that
aggregate; player/character projections reconcile asynchronously. No cross-table
or Cosmos/Blob distributed-ACID guarantee is claimed. Its reviewed containers,
writer/consistency/RBAC/capacity and authentic producers precede storage delivery.
