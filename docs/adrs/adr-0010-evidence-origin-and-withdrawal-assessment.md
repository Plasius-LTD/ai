# ADR 0010: Assess evidence origin separately from withdrawal effectiveness

Status: accepted for ai#77, Story2665 / Feature2606.

## Decision

Expose an additive pure `assessAdaptiveEvidenceAuthority(eventId, events, receipts)`
helper. Reuse one graph calculation with `assessAdaptiveEvidence`; do not invent
field claims to admit a claim-free correction. Origin is independent, pending or
denied, separately from current effectiveness and scoped withdrawal targets.
Existing field coverage and empty-required-fields behavior remain unchanged.

Known taint propagates through the entire dependency graph before independent
origins are resolved. Missing records and unresolved cycles remain pending;
cycles cannot hide a known model, execution or mismatched-receipt ancestor.
Results are independent of input order and contain immutable sorted ID sets.

Withdrawals require an independent correction, an exact receipt-bound grant,
stable character/experience ownership and an exact target receipt/payload.
Compute their union from origin authority before applying withdrawals. Removing
a correction never resurrects its old targets. Descendants of withdrawn events
are ineffective. Later independent learning requires a new event identity.
An exactly bound model diagnostic may be withdrawn by an independent correction's
grant without the diagnostic acquiring evidence authority. Target removal rights
and the target's truth are separate checks.

## Host boundary and gates

Install custom schema predicates before min/max constraints so the declared
identifier and grant-array bounds remain composed. Fluent custom-validator
replacement must not silently remove those existing constraints. Test empty,
exact-limit, oversized and duplicate values at the public boundary.

These supplied snapshots do not authenticate themselves. Hosts verify receipts,
resolve issuer-qualified references, supply the relevant withdrawal history and
enforce current actor authority. Ambiguous bare event IDs fail closed. Recording
an event is not global withdrawal application, publication or permission to act.

No provider, storage, worker, model review, numeric confidence or gameplay law is
added here. The stored `harmony.actor.services.enabled` flag stays off. Keep the
>=0.90 confidence, original host-receipt-to-final-admission 250ms deadline and
exact-clear/zero-wrong recognition gates unchanged. Every changed executable must
appear in LCOV; package CI and approved publication precede backend consumption.

### Field conflict and source provenance clarification

An exact source reference is necessary for positive field-coverage evidence and
for relevance of a transaction group. A different source does not support the
requested source. Once a group is relevant, an independent effective claim with
the same intent/revision, occurrence and field path but a different value is a
conflict even when its verified event or input span differs. This prevents
choosing one otherwise-authoritative selection from unresolved competing
selections. Distinct transactions or occurrences, missing/mismatched receipts,
model ancestry and authorized withdrawals retain the existing behavior. This is
pure validation, not authentication, template publication or action permission.
