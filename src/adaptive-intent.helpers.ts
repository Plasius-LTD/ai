import type {
  AdaptiveCanonicalIntent,
  AdaptiveRecognitionTemplate,
  AdaptiveEvidenceAssessment,
  AdaptiveEvidenceAuthorityAssessment,
  AdaptiveEvidenceAuthorityReason,
  AdaptiveEvidenceOrigin,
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

interface EvidenceOriginState {
  readonly origin: AdaptiveEvidenceOrigin;
  readonly reasons: readonly AdaptiveEvidenceAuthorityReason[];
}
type TargetAuthority = "authorized" | "pending" | "denied";

/** One bounded graph kernel for origin, withdrawal and field coverage.
 * Known denial propagates before topological independent resolution: a cycle
 * cannot cache a provisional pending state that conceals a known tainted parent.
 */
function adaptiveEvidenceGraph(
  eventInput: readonly unknown[],
  receiptInput: readonly unknown[],
) {
  if (
    eventInput.length > L.evidenceEvents ||
    receiptInput.length > L.evidenceEvents
  )
    throw new RangeError("Evidence assessment limit");
  const events = eventInput.map(parseAdaptiveEvidence);
  const receipts = receiptInput.map(parseAdaptiveEvidenceReceipt);
  const byId = new Map(events.map((e) => [e.eventId, e]));
  const receiptById = new Map(receipts.map((r) => [r.receiptId, r]));
  if (byId.size !== events.length || receiptById.size !== receipts.length)
    throw new TypeError("Duplicate evidence or receipt identity");
  const origins = new Map<string, EvidenceOriginState>();
  const bound = new Map<string, (typeof receipts)[number]>();
  const verified = new Map<string, (typeof receipts)[number]>();
  const dependencies = new Map<string, readonly string[]>();
  const dependents = new Map<string, string[]>();
  const denied: string[] = [];
  for (const e of events) {
    const r = receiptById.get(e.receiptId);
    const matches =
      !!r &&
      r.eventId === e.eventId &&
      r.transactionId === e.transactionId &&
      r.issuerId === e.issuerId &&
      r.requestId === e.requestId &&
      r.requestDigest === e.requestDigest &&
      canonical(r.identity) === canonical(e.identity) &&
      canonical(r.payload) === canonical(e);
    if (matches) bound.set(e.eventId, r);
    if (matches && r.independent) verified.set(e.eventId, r);
    const tainted =
      e.derivation.kind !== "non-model" ||
      e.sourceKind === "model-proposal" ||
      e.sourceKind === "execution-result";
    const reasons: AdaptiveEvidenceAuthorityReason[] = [];
    if (tainted) reasons.push("non-independent-source");
    if (r && (!matches || !r.independent))
      reasons.push("receipt-binding-mismatch");
    if (reasons.length) {
      origins.set(e.eventId, { origin: "denied", reasons });
      denied.push(e.eventId);
    } else
      origins.set(e.eventId, {
        origin: "pending",
        reasons: r ? ["incomplete-lineage"] : ["missing-receipt"],
      });
    const deps = [
      ...new Set([
        ...e.derivation.parentEventIds,
        ...e.derivation.rootEventIds.filter(
          (id) => id !== e.eventId || e.derivation.parentEventIds.length !== 0,
        ),
      ]),
    ];
    dependencies.set(e.eventId, deps);
    for (const parent of deps) {
      const children = dependents.get(parent) ?? [];
      children.push(e.eventId);
      dependents.set(parent, children);
    }
  }
  for (let index = 0; index < denied.length; index++) {
    for (const child of dependents.get(denied[index]) ?? []) {
      if (origins.get(child)!.origin === "denied") continue;
      origins.set(child, {
        origin: "denied",
        reasons: ["non-independent-ancestry"],
      });
      denied.push(child);
    }
  }
  const remaining = new Map(
    [...dependencies].map(([id, deps]) => [id, deps.length]),
  );
  const independent: string[] = [];
  for (const e of events) {
    if (
      verified.has(e.eventId) &&
      origins.get(e.eventId)!.origin !== "denied" &&
      remaining.get(e.eventId) === 0
    ) {
      origins.set(e.eventId, { origin: "independent", reasons: [] });
      independent.push(e.eventId);
    }
  }
  for (let index = 0; index < independent.length; index++) {
    for (const child of dependents.get(independent[index]) ?? []) {
      const count = remaining.get(child)! - 1;
      remaining.set(child, count);
      if (
        count === 0 &&
        verified.has(child) &&
        origins.get(child)!.origin !== "denied"
      ) {
        origins.set(child, { origin: "independent", reasons: [] });
        independent.push(child);
      }
    }
  }
  const targets = new Map<string, ReadonlyMap<string, TargetAuthority>>();
  const withdrawn = new Set<string>();
  for (const e of events) {
    const statuses = new Map<string, TargetAuthority>();
    const origin = origins.get(e.eventId)!.origin;
    const grant = verified.get(e.eventId)?.revocationGrant;
    for (const id of e.revokes) {
      const target = byId.get(id);
      let status: TargetAuthority;
      if (
        e.sourceKind !== "correction" ||
        origin === "denied" ||
        (grant &&
          (grant.characterId !== e.identity.characterId ||
            grant.characterExperienceId !== e.identity.characterExperienceId ||
            !grant.eventIds.includes(id))) ||
        (grant &&
          target &&
          (target.identity.characterId !== grant.characterId ||
            target.identity.characterExperienceId !==
              grant.characterExperienceId)) ||
        (target && receiptById.has(target.receiptId) && !bound.has(id))
      )
        status = "denied";
      else if (origin === "pending" || !grant || !target || !bound.has(id))
        status = "pending";
      else status = "authorized";
      statuses.set(id, status);
      if (status === "authorized") withdrawn.add(id);
    }
    targets.set(e.eventId, statuses);
  }
  // Use pre-withdrawal origin/grants for the union. Withdrawing a correction
  // never restores its former targets; later independent learning needs a new ID.
  const withdrawalQueue = [...withdrawn];
  for (let index = 0; index < withdrawalQueue.length; index++) {
    for (const child of dependents.get(withdrawalQueue[index]) ?? []) {
      if (withdrawn.has(child)) continue;
      withdrawn.add(child);
      withdrawalQueue.push(child);
    }
  }
  const effective = new Set(independent.filter((id) => !withdrawn.has(id)));
  return { events, byId, origins, targets, withdrawn, effective };
}

/** Assess origin independently of positive field claims and current effectiveness.
 * Receipts must already be authenticated by the host; this never mints trust.
 * Missing history cannot prove an absence of withdrawals. IDs are sorted sets,
 * not an action queue, and must never be used to reorder repeated commands.
 */
export function assessAdaptiveEvidenceAuthority(
  eventId: string,
  eventInput: readonly unknown[],
  receiptInput: readonly unknown[],
): AdaptiveEvidenceAuthorityAssessment {
  if (
    typeof eventId !== "string" ||
    !eventId ||
    eventId.trim() !== eventId ||
    eventId.length > 256
  )
    throw new TypeError("Invalid selected evidence identity");
  const graph = adaptiveEvidenceGraph(eventInput, receiptInput);
  const state = graph.origins.get(eventId) ?? {
    origin: "pending" as const,
    reasons: ["missing-event" as const],
  };
  const targetIds = (status: TargetAuthority) =>
    [...(graph.targets.get(eventId) ?? [])]
      .filter(([, value]) => value === status)
      .map(([id]) => id)
      .sort();
  return freezeAdaptive({
    eventId,
    origin: state.origin,
    reasons: [...state.reasons].sort(),
    authorizedTargetIds: targetIds("authorized"),
    pendingTargetIds: targetIds("pending"),
    deniedTargetIds: targetIds("denied"),
    withdrawnEventIds: [...graph.withdrawn].sort(),
    effectiveEventIds: [...graph.effective].sort(),
  });
}

/** Host-verified snapshots are inputs, not authentication manufactured here.
 * A field needs the exact source/scope and one coherent transaction context.
 * Ambiguous transaction contexts remain pending rather than selecting a winner. */
export function assessAdaptiveEvidence(
  requiredInput: readonly unknown[],
  eventInput: readonly unknown[],
  receiptInput: readonly unknown[],
): AdaptiveEvidenceAssessment {
  const required = parseAdaptiveClaims(requiredInput);
  if (new Set(required.map(fieldIdentity)).size !== required.length)
    throw new TypeError("Duplicate required field identity");
  const graph = adaptiveEvidenceGraph(eventInput, receiptInput);
  const { events } = graph;
  const groups = new Map<string, typeof events>();
  for (const e of events) {
    if (!graph.effective.has(e.eventId)) continue;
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
          if (fieldIdentity(claim) !== key) continue;
          const exactSource =
            canonical(claim.source) === canonical(wanted.source);
          // Only the exact requested source can establish relevance/support.
          // Other independent effective sources within this group may still
          // contradict its interpretation of the same occurrence/field.
          if (exactSource) relevant = true;
          if (canonical(claim.value) !== canonical(wanted.value))
            conflicting.add(key);
          else if (exactSource) {
            supported.add(key);
            used.add(e.eventId);
          }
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
