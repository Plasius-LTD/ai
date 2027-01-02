# TDR 0003: Adaptive intent boundary validation

Status: implementation under ai#74; Story2665/Feature2606.

Use versioned additive contracts, existing `@plasius/schema` structural validation,
bounded values and pure cross-field invariants. Runtime storage, authentication,
receipt verification, qualification fitting and model invocation stay downstream.
No raw evidence is logged or emitted by this package.

Acceptance cases precede implementation: non-model evidence ingestion without a
model candidate; rejection of malformed/untrusted/model-derived receipts;
field-scoped partial evidence; transaction/context/source binding; canonical
meaning and slot consistency; spatial frames and finite values; ordered repeated
occurrences; bounded delegation; stale expiry/revocation versions; truthful zero
versus one actual model-pass metrics. Parsing must not mint receipt trust or live
confidence. Independently verified evidence support is not independent template
qualification or permission to execute.

Live whole-path timing starts at host receipt before request-specific queueing
and ends at final control-handoff acceptance. Keep the >=0.90/250ms/exact-clear
and zero-wrong-action checks unchanged. Every new executable source appears in
LCOV, coverage stays >=80%, and existing APIs/regressions remain intact. Generic
contract unit tests do not qualify a language model or reusable template release.

Dependency qualification found that schema1.5.8 omits whole-object validators on
array members. Repair that behavior in schema#104/PR105 and adopt its reviewed
public release; no duplicate array-validation engine or local patched dependency
is added here. Keep the original failing default/range and intent-only plan tests
as release regressions.

For ai#77, [ADR0010](../adrs/adr-0010-evidence-origin-and-withdrawal-assessment.md)
adds origin/withdrawal assessment without changing existing field coverage.
Requirements-first tests cover claim-free corrections, receipt/target binding,
controller handover, missing records versus known denial, cyclic tainted ancestry
in every input order, non-resurrection, later independent learning and immutable
deterministic output. Propagate known denial before resolving independent nodes;
bounded graph queues avoid recursive provisional-state caching.

Boundary regressions additionally retain 1–256-character identifiers and 1–128
unique correction-grant targets alongside custom predicates. Apply predicates
before min/max constraints using the released schema builder, rather than
duplicating schema logic or allowing a later setter to erase the bounds.

### Cross-source contradictions in a coherent transaction (Task #107)

The existing exact-source check correctly restricted positive evidence but also
discarded independently verified, contradictory values from other source
events/spans for the same scoped field. A coherent relevant transaction must
retain conflicts across its independent effective source claims; exact source
matching still determines positive support and group relevance. Regression
fixtures distinguish separate transactions/occurrences, missing or invalid
receipts, model provenance and authorized withdrawal. This changes only pure
field-coverage assessment, not receipt authentication, confidence, the 250ms
receipt limit or activation. Both separately installed ESM/CJS baseline and
candidate fixtures repeat the comparison against the focused package entry.
