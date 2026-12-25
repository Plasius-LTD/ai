import type {
  AdaptiveCanonicalIntent,
  AdaptiveRecognitionTemplate,
  AdaptiveEvidenceAssessment,
  AdaptiveDecisionLease,
  AdaptiveFreshnessContext,
  AdaptiveResolvedPlan,
  AdaptiveWorkMetrics,
  AdaptiveFieldClaim,
} from "./adaptive-intent.contract.js";
import { ADAPTIVE_INTENT_LIMITS as L } from "./adaptive-intent.contract.js";
import {
  freezeAdaptive,
  parseAdaptiveClaims,
  parseAdaptiveEvidence,
  parseAdaptiveEvidenceReceipt,
  parseAdaptiveResolvedPlan,
  parseAdaptiveWorkMetrics,
  parseAdaptiveDecisionLease,
  parseAdaptiveCanonicalIntent,
  parseAdaptiveTemplate,
} from "./adaptive-intent.validation.js";

const canonical = (value: unknown): string =>
  Array.isArray(value)
    ? "[" + value.map(canonical).join(",") + "]"
    : value !== null && typeof value === "object"
      ? "{" +
        Object.keys(value)
          .sort()
          .map(
            (key) =>
              JSON.stringify(key) +
              ":" +
              canonical((value as Record<string, unknown>)[key]),
          )
          .join(",") +
        "}"
      : JSON.stringify(value);

/** Compare definitions without allowing recognition to redefine stable meaning. */
export function compareAdaptiveMeaning(
  a: AdaptiveCanonicalIntent,
  b: AdaptiveCanonicalIntent,
): "same-meaning" | "meaning-conflict" | "different-intent" {
  const first = parseAdaptiveCanonicalIntent(a),
    second = parseAdaptiveCanonicalIntent(b);
  if (first.intentId !== second.intentId) return "different-intent";
  return first.originatingCharacterId === second.originatingCharacterId &&
    canonical([first.meaning, first.parameters]) ===
      canonical([second.meaning, second.parameters])
    ? "same-meaning"
    : "meaning-conflict";
}

/** A template may narrow canonical variability, never redefine it. */
export function assessAdaptiveTemplate(
  input: AdaptiveRecognitionTemplate,
  definition: AdaptiveCanonicalIntent,
): readonly string[] {
  const t = parseAdaptiveTemplate(input),
    c = parseAdaptiveCanonicalIntent(definition);
  const issues = new Set<string>();
  if (t.intent.intentId !== c.intentId || t.intent.revision !== c.revision)
    issues.add("intent-reference-mismatch");
  for (const slot of t.slots) {
    const parameter = c.parameters.find((p) => p.name === slot.name);
    if (!parameter) {
      issues.add("undeclared-slot");
      continue;
    }
    if (slot.kind !== parameter.kind) issues.add("slot-kind-mismatch");
    if (parameter.required && !slot.required)
      issues.add("required-slot-weakened");
    if (canonical(slot.defaultValue) !== canonical(parameter.defaultValue))
      issues.add("default-changed");
    if (
      (parameter.minimum !== undefined &&
        (slot.minimum === undefined || slot.minimum < parameter.minimum)) ||
      (parameter.maximum !== undefined &&
        (slot.maximum === undefined || slot.maximum > parameter.maximum))
    )
      issues.add("slot-bounds-widened");
  }
  for (const parameter of c.parameters) {
    if (
      parameter.required &&
      parameter.defaultValue === undefined &&
      !t.slots.some((s) => s.name === parameter.name)
    )
      issues.add("required-slot-missing");
  }
  for (const guard of t.guards) {
    if (guard.equals.kind !== "parameter") continue;
    const name = guard.equals.parameter;
    const parameter = c.parameters.find((p) => p.name === name);
    if (!parameter) issues.add("undeclared-guard-parameter");
    else if (
      parameter.defaultValue === undefined &&
      !t.slots.some((s) => s.name === name)
    )
      issues.add("unbound-guard-parameter");
  }
  for (const kind of t.supportedScope.outputKinds) {
    if (!t.slots.some((s) => s.kind === kind))
      issues.add("unsupported-output-kind");
  }
  return Object.freeze([...issues]);
}

const fieldIdentity = (claim: AdaptiveFieldClaim): string =>
  canonical([claim.scope, claim.path]);

/** Host-verified snapshots are inputs, not authentication manufactured here.
 * A field needs the exact source/scope and one coherent transaction context.
 * Ambiguous transaction contexts remain pending rather than selecting a winner. */
export function assessAdaptiveEvidence(
  requiredInput: readonly unknown[],
  eventInput: readonly unknown[],
  receiptInput: readonly unknown[],
): AdaptiveEvidenceAssessment {
  if (
    eventInput.length > L.evidenceEvents ||
    receiptInput.length > L.evidenceEvents
  )
    throw new RangeError("Evidence assessment limit");
  const required = parseAdaptiveClaims(requiredInput);
  const events = eventInput.map(parseAdaptiveEvidence),
    receipts = receiptInput.map(parseAdaptiveEvidenceReceipt);
  const byId = new Map(events.map((e) => [e.eventId, e]));
  if (
    byId.size !== events.length ||
    new Set(required.map(fieldIdentity)).size !== required.length ||
    new Set(receipts.map((r) => r.receiptId)).size !== receipts.length
  )
    throw new TypeError(
      "Duplicate evidence, receipt or required field identity",
    );

  const verified = new Map(
    events.map((e) => [
      e.eventId,
      receipts.find(
        (r) =>
          r.independent &&
          r.receiptId === e.receiptId &&
          r.eventId === e.eventId &&
          r.transactionId === e.transactionId &&
          r.issuerId === e.issuerId &&
          r.requestId === e.requestId &&
          r.requestDigest === e.requestDigest &&
          canonical(r.identity) === canonical(e.identity) &&
          canonical(r.payload) === canonical(e),
      ),
    ]),
  );

  // Establish independent derivation before applying withdrawals. A signature
  // or a claimed non-model label cannot prove missing or tainted ancestry.
  const lineage = (revoked: ReadonlySet<string>) => {
    const memo = new Map<string, boolean>();
    const independent = (
      id: string,
      path: ReadonlySet<string> = new Set(),
    ): boolean => {
      if (path.has(id)) return false;
      const cached = memo.get(id);
      if (cached !== undefined) return cached;
      const e = byId.get(id);
      if (
        !e ||
        revoked.has(id) ||
        !verified.get(id) ||
        e.derivation.kind !== "non-model" ||
        e.sourceKind === "model-proposal" ||
        e.sourceKind === "execution-result"
      ) {
        memo.set(id, false);
        return false;
      }
      const next = new Set(path);
      next.add(id);
      const valid =
        e.derivation.parentEventIds.every((parent) =>
          independent(parent, next),
        ) &&
        e.derivation.rootEventIds.every((root) =>
          root === id
            ? e.derivation.parentEventIds.length === 0
            : independent(root, next),
        );
      memo.set(id, valid);
      return valid;
    };
    return independent;
  };
  const independentlyDerived = lineage(new Set());
  const revoked = new Set<string>();
  for (const correction of events) {
    if (
      correction.sourceKind !== "correction" ||
      !independentlyDerived(correction.eventId)
    )
      continue;
    const grant = verified.get(correction.eventId)?.revocationGrant;
    if (
      !grant ||
      grant.characterId !== correction.identity.characterId ||
      grant.characterExperienceId !== correction.identity.characterExperienceId
    )
      continue;
    for (const targetId of correction.revokes) {
      const target = byId.get(targetId);
      if (
        target &&
        grant.eventIds.includes(targetId) &&
        target.identity.characterId === grant.characterId &&
        target.identity.characterExperienceId === grant.characterExperienceId
      )
        revoked.add(targetId);
    }
  }
  // Authorized withdrawals also remove descendants; model echoes cannot
  // withdraw either an independently established root or its derived claims.
  const independent = lineage(revoked);
  const groups = new Map<string, typeof events>();
  for (const e of events) {
    if (!independent(e.eventId)) continue;
    const key = canonical([
      e.transactionId,
      e.requestId,
      e.requestDigest,
      e.identity,
    ]);
    const group = groups.get(key) ?? [];
    group.push(e);
    groups.set(key, group);
  }
  const evaluations = [];
  const used = new Set<string>();
  for (const group of groups.values()) {
    const supported = new Set<string>(),
      conflicting = new Set<string>();
    let relevant = false;
    for (const wanted of required) {
      const key = fieldIdentity(wanted);
      for (const e of group)
        for (const claim of e.claims) {
          if (
            fieldIdentity(claim) !== key ||
            canonical(claim.source) !== canonical(wanted.source)
          )
            continue;
          relevant = true;
          if (canonical(claim.value) === canonical(wanted.value)) {
            supported.add(key);
            used.add(e.eventId);
          } else conflicting.add(key);
        }
    }
    if (relevant) evaluations.push({ supported, conflicting });
  }
  const supported: string[] = [],
    missing: string[] = [],
    conflicts: string[] = [];
  for (const wanted of required) {
    const key = fieldIdentity(wanted);
    const contradicted = evaluations.some((e) => e.conflicting.has(key));
    // Intersection prevents separate transactions becoming a complete command,
    // including a full+partial pair whose intended transaction is ambiguous.
    const proved =
      evaluations.length > 0 && evaluations.every((e) => e.supported.has(key));
    if (contradicted) conflicts.push(wanted.path);
    if (proved && !contradicted) supported.push(wanted.path);
    else missing.push(wanted.path);
  }
  return freezeAdaptive({
    status: conflicts.length
      ? "conflict"
      : required.length > 0 && !missing.length
        ? "supported"
        : "pending",
    supportedPaths: supported,
    missingPaths: missing,
    conflictingPaths: conflicts,
    evidenceIds: [...used],
  });
}

/** Validate semantic argument compatibility separately from plan/tree shape.
 * Defaults must already be materialized; this helper never rewrites a plan. */
export function assessAdaptivePlan(
  input: AdaptiveResolvedPlan,
  definitions: readonly AdaptiveCanonicalIntent[],
): readonly string[] {
  const p = parseAdaptiveResolvedPlan(input),
    canonicalDefinitions = definitions.map(parseAdaptiveCanonicalIntent);
  const key = (id: string, revision: string) => canonical([id, revision]);
  const byReference = new Map(
    canonicalDefinitions.map((c) => [key(c.intentId, c.revision), c]),
  );
  if (byReference.size !== canonicalDefinitions.length)
    throw new TypeError("Duplicate canonical reference");
  const issues = new Set<string>();
  for (const n of p.nodes) {
    if (n.kind !== "action") continue;
    const c = byReference.get(key(n.intent.intentId, n.intent.revision));
    if (!c) {
      issues.add(
        canonicalDefinitions.some((d) => d.intentId === n.intent.intentId)
          ? "intent-revision-mismatch"
          : "canonical-intent-missing",
      );
      continue;
    }
    for (const argument of n.arguments) {
      const parameter = c.parameters.find(
        (parameter) => parameter.name === argument.name,
      );
      if (!parameter) {
        issues.add("undeclared-argument");
        continue;
      }
      if (argument.value.kind !== parameter.kind)
        issues.add("argument-kind-mismatch");
      if (
        argument.value.kind === "number" &&
        ((parameter.minimum !== undefined &&
          argument.value.number < parameter.minimum) ||
          (parameter.maximum !== undefined &&
            argument.value.number > parameter.maximum))
      )
        issues.add("argument-out-of-bounds");
    }
    for (const parameter of c.parameters) {
      if (
        (parameter.required || parameter.defaultValue !== undefined) &&
        !n.arguments.some((a) => a.name === parameter.name)
      )
        issues.add("required-argument-missing");
    }
  }
  return Object.freeze([...issues]);
}

/** Order inspection only. Pending consent never becomes game authorization. */
export function orderedAdaptiveOccurrences(
  input: AdaptiveResolvedPlan,
): readonly string[] {
  const p = parseAdaptiveResolvedPlan(input),
    nodes = new Map(p.nodes.map((n) => [n.occurrenceId, n])),
    result: string[] = [];
  const visit = (id: string) => {
    result.push(id);
    const n = nodes.get(id)!;
    if (n.kind === "delegate") n.children.forEach(visit);
  };
  p.roots.forEach(visit);
  return Object.freeze(result);
}

/** Pure current-state comparison; only the host can atomically consume a lease. */
export function assessAdaptiveFreshness(
  input: AdaptiveDecisionLease,
  current: AdaptiveFreshnessContext,
): readonly string[] {
  const lease = parseAdaptiveDecisionLease(input),
    issues: string[] = [];
  if (
    !Number.isFinite(current.nowMs) ||
    current.clockId !== lease.clockId ||
    current.nowMs < lease.issuedAtMs
  )
    issues.push("clock-mismatch");
  if (current.nowMs >= lease.expiresAtMs) issues.push("expired");
  if (canonical(current.identity) !== canonical(lease.identity))
    issues.push("principal-changed");
  if (canonical(current.dependencies) !== canonical(lease.dependencies))
    issues.push("dependency-changed");
  if (current.planDigest !== lease.planDigest) issues.push("binding-changed");
  if (current.requestDigest !== lease.requestDigest)
    issues.push("request-changed");
  return Object.freeze(issues);
}

/** Fixed gates flag observed failures without erasing their actual measurements. */
export function assessAdaptiveWorkMetrics(
  input: AdaptiveWorkMetrics,
): readonly string[] {
  const m = parseAdaptiveWorkMetrics(input),
    issues = new Set<string>();
  const complete = [
    m.backbonePasses,
    m.generatedTokens,
    m.inputTokens,
    m.processedTokens,
    m.paddingTokens,
  ].every((n) => n !== undefined);
  if (m.telemetry !== "complete" || !complete)
    issues.add("incomplete-telemetry");
  if (m.elapsedMs >= L.maximumDecisionMs) issues.add("deadline-exceeded");
  if (m.modelCalls > 1 || (m.backbonePasses ?? 0) > 1)
    issues.add("repeated-model-work");
  if (
    m.route !== "model" &&
    (m.modelStatus !== "not-invoked" ||
      m.modelCalls !== 0 ||
      [
        m.backbonePasses,
        m.generatedTokens,
        m.inputTokens,
        m.processedTokens,
        m.paddingTokens,
      ].some((n) => n !== 0))
  )
    issues.add("unexpected-model-work");
  if (m.route === "model") {
    if (m.modelStatus === "before-forward") issues.add("incomplete-model-work");
    if (m.modelStatus === "timed-out") issues.add("model-timed-out");
    if (
      m.modelStatus === "completed" &&
      (m.modelCalls !== 1 || m.backbonePasses !== 1 || !m.inputTokens)
    )
      issues.add("incomplete-model-call");
    if (
      m.modelStatus === "not-invoked" &&
      (m.modelCalls !== 0 ||
        [
          m.backbonePasses,
          m.generatedTokens,
          m.inputTokens,
          m.processedTokens,
          m.paddingTokens,
        ].some((n) => n !== 0))
    )
      issues.add("unexpected-model-work");
    if (
      m.backbonePasses === 1 &&
      m.processedTokens !== undefined &&
      m.inputTokens !== undefined &&
      m.paddingTokens !== undefined &&
      m.processedTokens !== m.inputTokens + m.paddingTokens
    )
      issues.add("token-accounting-mismatch");
    if (m.backbonePasses === 0 && (m.processedTokens ?? 0) > 0)
      issues.add("token-accounting-mismatch");
    if (m.modelStatus === "before-forward" && m.backbonePasses !== 0)
      issues.add("backbone-status-mismatch");
    if ((m.backbonePasses ?? 0) > m.modelCalls)
      issues.add("backbone-status-mismatch");
    if ((m.generatedTokens ?? 0) > 0) issues.add("unexpected-generated-tokens");
  }
  return Object.freeze([...issues]);
}
