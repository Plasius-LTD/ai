# ADR0019: Distinguish fresh-data plans from completed training evidence

Status: accepted for repository-only CPU research implementation; tracked scope
confirmed before source changes. Real model admission remains separately gated.
Task ai#72 / ai#93 / ai-game#154; Feature site#2606 / Story site#2614.
Inherited harmony.actor.services.enabled and all actor flags remain off.

## Context

The existing matched-role-training.v1 constructor requires an admitted completed
unprofiled6,000-update parent plus its sibling train checkpoint, verified against
that exact parent's corpus/configuration. A newly authored16,472-row corpus has
no such checkpoint. Relabelling old data/control metadata would falsify provenance
and violate the existing checkpoint contract. Training from a verified original
base with fresh data does not require a completed model on those data.

## Decision

Add repository-only fresh_role_training.py with construct(data_plan_path,
data_plan_sha256) and prepare(data_plan_path,data_plan_sha256,destination), and
exact version fresh-data-role-training.v1. Its explicit CLI prepares with
--data-plan/--data-plan-sha/--destination. Fix the input profile to the existing
literal-mentions.v1; this constructor admits no other profile or runtime change.

Require an immutable public-language-trial.v1 data plan admitted by
language_trial.verify: updates3,000, rate0.0001, exact public-ontology-contrast.v1
manifest with ontology-contrast-control or ontology-contrast-grid,16,472 rows,
10,295ACT/4,118WAIT/2,059CLARIFY and bound original12,000=>15,000 retained byte/hash
evidence. Reject booleans/floats for integer counts and altered declarations.
That verified plan establishes original legacy-control/base/source provenance.
No sibling checkpoint for the new data is required, read, invented or claimed.

Record dataPlan/dataPlanSha256, fixed profile, complete source closure, exact
horizons3,000/4,500/6,000, existing profiled-loop reference policy, shared resource
mode and qualified:false. Do not label the data plan a completed parent.

Add only explicit new-version dispatch to role_training.verify after validating
the full sealed source closure, before dynamically importing the new constructor.
The new constructor/verification must reject foreign cached authorship/provenance
modules before dynamic dependencies load. Return the verified plan/configuration
and original factory through the same worker-facing verification interface.
Include fresh_role_training.py in the new plan's sealed source closure.

Preserve matched-role-training.v1 completed-parent constructor, preparation,
checkpoint checks and behavior exactly. Reuse worker/evaluator/state/selection/
clock/time/owned-cleanup mechanics unchanged. Every fresh-data plan requires its
own source/profile/data-bound real50 versus25+restore+25 continuation proof before
candidate training. A completed old model, another arm's proof or failed checkpoint
cannot initialise or qualify the new study.

## Validation and consequences

Requirements-first failing CPU tests cover a verified fresh plan without a sibling
train checkpoint; exact declaration/count/rate/retention validation; source and
cached-origin rejection before dependency imports; fixed-profile and no-model
admission; unchanged old completed-parent behavior; and all existing proof gates.
Full tests, actual changed-file LCOV>=80%, exact source/design CI/all six checks,
CPU audits and predecessor completion precede any real model use.

This is a separate provenance boundary, not evidence of completed training or
semantic accuracy. It adds no public package export, dependency, runtime behavior,
capability or actor authority. All90%/full250ms/accuracy and shared75/20/10minute
caps remain. PR92draft/tasksopen; no private bank, confidence fitting, provider,
voice/world action, promotion, merge, release or rollout.
