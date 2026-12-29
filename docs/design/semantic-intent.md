# Semantic intent and full-catalogue resolution

This is an isolated implementation under [ai#72](https://github.com/Plasius-LTD/ai/issues/72),
linked to [ai-game#154](https://github.com/Plasius-LTD/ai-game/issues/154) and
[Feature 2606](https://github.com/Plasius-LTD/plasius-ltd-site/issues/2606).
It is not a qualified production language model or a game integration. Current
measured evidence and failures are recorded in [the results](./semantic-intent-results.md).

## Decision path

1. Snapshot the original request and character-visible context. The model receives
   the original text, known concepts, current target observations and known facts.
2. Interpret meaning into `SemanticIntent`: desired and forbidden effects,
   source/destination roles, conditions, target-selection policy and explicit unknowns.
   A named action or registered phrase may also constrain the catalogue match.
   An explicit clarification may retain its missing-meaning fields; unresolved
   executable intent cannot become an action.
3. Intersect exact semantic indexes across the **entire** character-known catalogue.
   Verify that each requested effect's attributes co-occur in one actual effect;
   do not assemble a fictitious effect from unrelated attributes.
4. Resolve the target policy against current observations. Preserve ties and
   missing referents. Check requested conditions and mechanical preconditions.
5. Retain the raw interpretation and complete binding, independently assess
   confidence and ask the host for authority. The package never executes actions.

The reusable contract accepts arbitrary effect keys and values. It does not contain
an MCC spell taxonomy or infer game laws. The host owns the catalogue's truth,
actor knowledge, learning evidence, physics, permissions and actual dispatch.
An immutable catalogue snapshot must remain stable during a decision. Registration
and indexing happen outside the per-decision request budget.

A natural description with several valid matching actions remains ambiguous in
this implementation. Selecting among equivalent actions by cost, utility or an
NPC's preferences belongs to a later planner policy. Multiple queued commands
also require their own ordered plan contract; this resolver returns one binding.

## Automatic learning

A valid model interpretation automatically creates a bounded, actor-scoped
learning candidate. The host can submit verified player confirmation, an explicit
registered intent, or another authoritative intent-feedback event. The resolver
then automatically promotes the typed semantic plan. No hand-written grammar
patch is necessary. Mechanical execution success alone is not confirmation that
the player intended the action. Unconfirmed guesses remain candidates.

Store target policies such as "nearest enemy", rather than the previous target ID.
Re-run catalogue matching, target selection, conditions, confidence and authority
on every learned request. Scope entries by actor, normalized complete input,
knowledge/world-rule revisions, known concepts, meaning-bearing actor facts and
model revision. A moved target can be selected afresh; changed knowledge/facts
force reinterpretation. Unseen wording still uses the model.

`feedback(...)` returns whether an entry was promoted. `intent-rejected` removes
an existing entry and quarantines learned reuse, even after promotion. A later
request may still use the model; it is not a retry within the original decision.
Only verified `intent-corrected` feedback clears that quarantine. A correction
arriving during authority checking invalidates the in-flight learned proposal.
The host verifier must enforce evidence authenticity, chronology and scope; an
arbitrary string supplied by a client is not valid evidence.

The current store is bounded and in memory. It is not the actor's durable memory
system. A game host must retain authoritative feedback events and implement
reviewed persistence/replay integration before learning survives process restarts.
Do not serialize another actor's entries into a shared unscoped cache.

## Confidence and timing

The entire resolution allowance is at most 250 ms. A caller may request a shorter
budget or a higher confidence threshold, but cannot extend the deadline or lower
0.90. Model work is attempted at most once, with cancellation and a bounded wait.
There are no same-request retries, hidden warmups or cached neural scores.

`fitSemanticConfidence` is a pure statistical utility. It does not verify dataset
custody or register a calibration receipt. The host must independently verify the
original successful receipt and frozen model/pipeline identity before calling it.
It requires independent original calibration observations. Correctness requires
both exact semantic IR and the full action/target binding. Model and learned
routes have separate populations. Shape and binding-kind strata use a 95% Wilson
lower bound with a 30-observation minimum; 35 flawless observations are needed to
reach 0.90. Missing/blocked predictions do not manufacture positive samples.

A unique catalogue match, model logits and a successful animation are not
confidence evidence. No fit means zero admitted confidence; raw proposals and
authority results remain inspectable. An admitted binding still needs a final
world-state validation at the host's transactional dispatch boundary.

## Qualification boundaries

- `tests/semantic-intent.tests.ts` checks core contracts with supplied model
  outputs, including verified learning, corrections, deadlines and authority.
- `tests/semantic-catalogue-scale.tests.ts` constructs exactly 10,000 known spells,
  5,000 known actions, 10,000 dynamic spells and 5,000 dynamic actions. It queries
  every entry and every reversed source/destination counterpart, plus ambiguity,
  prohibition and spatial contrasts. These are supplied-IR tests, not language tests.
- `experiments/semantic-intent/` holds the public single-pass semantic-factor
  development protocol and a zero-shot pretrained probe. Its small demonstration
  ontology covers one composite effect; it cannot establish support for the full
  core contract, arbitrary multi-effect requests or novel game laws.
- Public development predictions are not held-out evidence. Private calibration
  and final language banks remain sealed until the development path and exposure
  inventory are ready. Frozen first-pass tests disable promotion. Separate
  chronological episodes measure verified learning without rewriting early errors.

All exact/clear cases must remain correct, with zero wrong raw actions or
incorrect dispatches. A wait, clarification, timeout or confidence rejection does
not count as success for a clear request. The 90% admission threshold does not
reduce the accuracy requirement to 90%.

## Rollout

`SEMANTIC_INTENT_ROLLOUT` uses remotely controlled
`harmony.actor.services.enabled`, default off and fail closed. The foundation flag
alone cannot activate it. Live flag registration and production integration remain
[site#2622](https://github.com/Plasius-LTD/plasius-ltd-site/issues/2622).
Local tests explicitly supply synthetic flag snapshots. No production flag or
runtime has been changed. Release through the existing reviewed package pipeline
before consuming this API in another package.


Integration status: the TypeScript prototype now resides under experiments/semantic-intent/runtime and is excluded from the published foundation. ADR0014 supersedes its original package placement. Host orchestration, authoritative evidence integration and real language-model qualification remain open; no model run or rollout follows from CPU tests.
