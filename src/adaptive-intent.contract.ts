import type { AIRolloutControl } from "./agentic-foundation.js";

/** First additive adaptive-intent wire contract; it is not a runtime release. */
export const ADAPTIVE_INTENT_VERSION = "1.0.0" as const;
/** The host evaluates this remote flag. Foundation enablement is insufficient. */
export const ADAPTIVE_INTENT_ROLLOUT: Readonly<AIRolloutControl> =
  Object.freeze({
    featureFlag: "harmony.actor.services.enabled",
    evaluator: "remote-flag-service",
    defaultEnabled: false,
    fallbackMode: "fail-closed",
  });
/** Structural bounds, not measured supported runtime capacity. */
export const ADAPTIVE_INTENT_LIMITS = Object.freeze({
  parameters: 32,
  effects: 32,
  arguments: 32,
  claims: 128,
  evidenceEvents: 256,
  planNodes: 128,
  planDepth: 8,
  templateSegments: 128,
  requestCharacters: 8192,
  maximumDecisionMs: 250,
  minimumAdmissionConfidence: 0.9,
  unitLengthTolerance: 1e-6,
});
/** One explicit normalization policy must be used for claims and lookup. */
export const ADAPTIVE_NAME_NORMALIZATION = "nfkc-lower-whitespace.v1" as const;

/** Authenticated roles stay distinct across profile and NPC handover. */
export interface AdaptiveIdentityContext {
  readonly playerId?: string;
  readonly speakerId: string;
  readonly controllerId: string;
  readonly characterId: string;
  readonly playerProfileId?: string;
  readonly characterExperienceId: string;
  readonly experienceContext: {
    /** Opaque host-owned tag; game experience modes are not core world laws. */
    readonly kind: string;
    readonly contextId: string;
    readonly revision: string;
  };
  readonly embodiment?: {
    readonly kind: string;
    readonly revision: string;
    readonly entityId?: string;
    readonly contextId?: string;
  };
}
/** Current dependencies used for a decision; changing a cache is not forgetting. */
export interface AdaptiveDependencyStamp {
  readonly registryRevision: string;
  readonly catalogueRevision: string;
  readonly templateRevision: string;
  readonly knowledgeRevision: string;
  readonly worldRulesRevision: string;
  readonly observationRevision: string;
  readonly controlRevision: string;
  readonly revocationRevision: string;
  readonly evidenceRevision: string;
  readonly profileRevision?: string;
  readonly experienceRevision: string;
  readonly interpreterRevision: string;
  readonly modelRevision?: string;
}
/** Coordinates are game-supplied. Unit vectors/quaternions retain Float32 wire
 * values within 1e-6 of unit length; validation never normalizes their values. */
export interface AdaptiveCoordinateFrame {
  readonly coordinateSpace: "world" | "actor-relative";
  readonly worldId: string;
  readonly observationRevision: string;
  readonly anchorEntityId?: string;
}
/** A complete typed value; parameters occur only in canonical meanings. */
export type AdaptiveValue =
  | {
      readonly kind: "entity";
      readonly entityId: string;
      readonly revision: string;
    }
  | {
      readonly kind: "action";
      readonly actionId: string;
      readonly revision: string;
    }
  | {
      readonly kind: "actor";
      readonly actorId: string;
      readonly controlRevision: string;
    }
  | {
      readonly kind: "point";
      readonly frame: AdaptiveCoordinateFrame;
      readonly coordinates: readonly [number, number, number];
      readonly units: "metres";
    }
  | {
      readonly kind: "region";
      readonly frame: AdaptiveCoordinateFrame;
      readonly regionId: string;
      readonly revision: string;
    }
  | {
      readonly kind: "direction";
      readonly frame: AdaptiveCoordinateFrame;
      readonly vector: readonly [number, number, number];
      readonly units: "unit-vector";
    }
  | {
      readonly kind: "orientation";
      readonly frame: AdaptiveCoordinateFrame;
      readonly quaternion: readonly [number, number, number, number];
      readonly units: "unit-quaternion";
    }
  | { readonly kind: "text"; readonly text: string }
  | {
      readonly kind: "number";
      readonly number: number;
      readonly units?: string;
    }
  | { readonly kind: "boolean"; readonly boolean: boolean }
  | { readonly kind: "parameter"; readonly parameter: string };
/** Resolved values never contain an unbound canonical parameter. */
export type AdaptiveResolvedValue = Exclude<
  AdaptiveValue,
  { readonly kind: "parameter" }
>;
/** Supported declared slot kinds; this list does not grant world capabilities. */
export type AdaptiveSlotKind = AdaptiveResolvedValue["kind"];
/** Defaults and numeric bounds are deliberate canonical declarations. */
export interface AdaptiveParameter {
  readonly name: string;
  readonly kind: AdaptiveSlotKind;
  readonly required: boolean;
  readonly defaultValue?: AdaptiveResolvedValue;
  readonly minimum?: number;
  readonly maximum?: number;
}
/** Named argument roles preserve source/destination distinctions. */
export interface AdaptiveArgument {
  readonly name: string;
  readonly value: AdaptiveValue;
}
/** Arbitrary game-defined concepts avoid an embedded spell/effect taxonomy. */
export interface AdaptiveEffect {
  readonly conceptId: string;
  readonly arguments: readonly AdaptiveArgument[];
}
/** A predicate is a requested condition, not a claim that it holds. */
export interface AdaptiveCondition {
  readonly factId: string;
  readonly equals: AdaptiveValue;
}
/** Meaning remains stable; changing its substance requires a new intent. */
export interface AdaptiveCanonicalMeaning {
  readonly effects: readonly AdaptiveEffect[];
  readonly conditions: readonly AdaptiveCondition[];
  readonly prohibitions: readonly AdaptiveEffect[];
}
/** Immutable canonical identity and attribution, distinct from wording. */
export interface AdaptiveCanonicalIntent {
  readonly type: "adaptiveCanonicalIntent";
  readonly version: typeof ADAPTIVE_INTENT_VERSION;
  readonly intentId: string;
  readonly revision: string;
  readonly originatingCharacterId: string;
  readonly meaning: AdaptiveCanonicalMeaning;
  readonly parameters: readonly AdaptiveParameter[];
}
/** A deliberate name claim. Parsing does not reserve it in a global store. */
export interface AdaptiveIntentRegistration {
  readonly type: "adaptiveIntentRegistration";
  readonly version: typeof ADAPTIVE_INTENT_VERSION;
  readonly eventId: string;
  readonly transactionId: string;
  readonly definition: AdaptiveCanonicalIntent;
  readonly displayName: string;
  readonly normalizedName: string;
  readonly normalizationVersion: typeof ADAPTIVE_NAME_NORMALIZATION;
  readonly identity: AdaptiveIdentityContext;
  readonly creationEvidenceId: string;
}
/** A host-issued atomic claim result. Duplicate deliveries retain the receipt. */
export interface AdaptiveNameClaimReceipt {
  readonly type: "adaptiveNameClaimReceipt";
  readonly version: typeof ADAPTIVE_INTENT_VERSION;
  readonly receiptId: string;
  readonly eventId: string;
  readonly normalizedName: string;
  readonly normalizationVersion: typeof ADAPTIVE_NAME_NORMALIZATION;
  readonly winningIntentId: string;
  readonly originatingCharacterId: string;
  readonly serverSequence: number;
}
/** Operation outcomes wrap the original immutable winning receipt. */
export interface AdaptiveNameClaimResult {
  readonly type: "adaptiveNameClaimResult";
  readonly version: typeof ADAPTIVE_INTENT_VERSION;
  readonly requestedEventId: string;
  readonly status: "claimed" | "duplicate-delivery" | "collision";
  readonly receipt: AdaptiveNameClaimReceipt;
}
/** Exact identity is separate from the current definition's public label. */
export interface AdaptiveIntentReference {
  readonly intentId: string;
  readonly revision: string;
}
/** The game selects an available executable action; canonical identity is not it. */
export interface AdaptiveActionReference {
  readonly actionId: string;
  readonly revision: string;
}
/** Literal and typed segments do not permit an unconstrained wildcard. */
export type AdaptiveTemplateSegment =
  | { readonly kind: "literal"; readonly text: string }
  | { readonly kind: "slot"; readonly slot: string };
/** Receipts are references to independently verified gates, not numeric confidence. */
export interface AdaptiveQualificationReferences {
  readonly status: "pending" | "qualified" | "revoked";
  readonly rawReceiptId?: string;
  readonly calibrationReceiptId?: string;
  readonly admittedReplayReceiptId?: string;
}
/** Recognition maps wording into an existing canonical meaning. */
export interface AdaptiveRecognitionTemplate {
  readonly type: "adaptiveRecognitionTemplate";
  readonly version: typeof ADAPTIVE_INTENT_VERSION;
  readonly templateId: string;
  readonly revision: string;
  readonly intent: AdaptiveIntentReference;
  readonly segments: readonly AdaptiveTemplateSegment[];
  readonly slots: readonly AdaptiveParameter[];
  readonly guards: readonly AdaptiveCondition[];
  readonly supportedScope: {
    readonly outputKinds: readonly AdaptiveSlotKind[];
    readonly maximumOccurrences: number;
    readonly maximumDelegationDepth: number;
  };
  readonly evidenceIds: readonly string[];
  readonly dependencies: AdaptiveDependencyStamp;
  readonly qualification: AdaptiveQualificationReferences;
  readonly publication: "shadow" | "shared-disabled" | "shared";
}
/** Coordinates explicitly distinguish raw input, normalized input and host data. */
export type AdaptiveEvidenceSource =
  | {
      readonly coordinateSpace: "raw-request" | "normalized-request";
      readonly requestId: string;
      readonly requestDigest: string;
      readonly start: number;
      readonly end: number;
      readonly text: string;
    }
  | { readonly coordinateSpace: "host-typed"; readonly eventRef: string };
/** A source proves this field/value only, never all surrounding clauses. */
export interface AdaptiveFieldClaim {
  readonly scope: AdaptiveIntentReference & { readonly occurrenceId: string };
  readonly path: string;
  readonly value: AdaptiveValue;
  readonly source: AdaptiveEvidenceSource;
}
/** Raw access-controlled journal data; do not publish this as template content. */
export interface AdaptiveIntentEvidence {
  readonly type: "adaptiveIntentEvidence";
  readonly version: typeof ADAPTIVE_INTENT_VERSION;
  readonly eventId: string;
  readonly transactionId: string;
  readonly requestId: string;
  readonly requestDigest: string;
  readonly identity: AdaptiveIdentityContext;
  readonly sourceKind:
    | "registration"
    | "direct-selection"
    | "correction"
    | "typed-host"
    | "model-proposal"
    | "execution-result";
  readonly issuerId: string;
  readonly receiptId: string;
  readonly derivation: {
    readonly kind: "non-model" | "model" | "mixed";
    readonly parentEventIds: readonly string[];
    readonly rootEventIds: readonly string[];
  };
  readonly claims: readonly AdaptiveFieldClaim[];
  readonly revokes: readonly string[];
  readonly occurredAtMs: number;
  readonly recordedAtMs: number;
}
/** Supply only after host authentication/chronology checks. Shape is not trust. */
export interface AdaptiveEvidenceReceipt {
  readonly receiptId: string;
  readonly eventId: string;
  readonly transactionId: string;
  readonly requestId: string;
  readonly requestDigest: string;
  readonly identity: AdaptiveIdentityContext;
  readonly issuerId: string;
  readonly independent: boolean;
  readonly payload: AdaptiveIntentEvidence;
  readonly revocationGrant?: {
    readonly characterId: string;
    readonly characterExperienceId: string;
    readonly eventIds: readonly string[];
  };
}
/** Pure coverage assessment; supported does not mean published or admitted. */
export interface AdaptiveEvidenceAssessment {
  readonly status: "supported" | "pending" | "conflict";
  readonly supportedPaths: readonly string[];
  readonly missingPaths: readonly string[];
  readonly conflictingPaths: readonly string[];
  readonly evidenceIds: readonly string[];
}
export type AdaptiveEvidenceOrigin = "independent" | "pending" | "denied";
export type AdaptiveEvidenceAuthorityReason =
  | "missing-event"
  | "missing-receipt"
  | "receipt-binding-mismatch"
  | "non-independent-source"
  | "non-independent-ancestry"
  | "incomplete-lineage";
/** Pure assessment of supplied host-verified snapshots, never authentication,
 * current action permission, semantic confidence or publication admission.
 * Origin precedes withdrawals; withdrawn IDs include dependent descendants.
 * Hosts must supply relevant withdrawal history and resolve issuer-qualified IDs.
 */
export interface AdaptiveEvidenceAuthorityAssessment {
  readonly eventId: string;
  readonly origin: AdaptiveEvidenceOrigin;
  readonly reasons: readonly AdaptiveEvidenceAuthorityReason[];
  readonly authorizedTargetIds: readonly string[];
  readonly pendingTargetIds: readonly string[];
  readonly deniedTargetIds: readonly string[];
  readonly withdrawnEventIds: readonly string[];
  readonly effectiveEventIds: readonly string[];
}
/** Complete coverage is structural source accounting, not semantic confidence. */
export interface AdaptiveInputCoverage {
  readonly type: "adaptiveInputCoverage";
  readonly version: typeof ADAPTIVE_INTENT_VERSION;
  readonly requestId: string;
  readonly requestDigest: string;
  readonly coordinateSpace: "raw-request" | "normalized-request";
  readonly sourceText: string;
  readonly status: "complete" | "partial";
  readonly regions: readonly {
    readonly start: number;
    readonly end: number;
    readonly text: string;
    readonly kind:
      "literal" | "slot" | "operator" | "constraint" | "punctuation";
    readonly proofRef: string;
  }[];
  readonly uncovered: readonly {
    readonly start: number;
    readonly end: number;
    readonly text: string;
    readonly reason: string;
  }[];
}
/** A plan is a bounded ordered tree; each occurrence belongs to exactly one parent. */
export type AdaptivePlanNode =
  | {
      readonly kind: "action";
      readonly occurrenceId: string;
      readonly executorCharacterId: string;
      readonly intent: AdaptiveIntentReference;
      readonly action: AdaptiveActionReference;
      readonly arguments: readonly {
        readonly name: string;
        readonly value: AdaptiveResolvedValue;
      }[];
    }
  | {
      readonly kind: "delegate";
      readonly occurrenceId: string;
      readonly executorCharacterId: string;
      readonly delegateCharacterId: string;
      readonly children: readonly string[];
      readonly consent: "pending" | "granted";
      readonly consentReceiptId?: string;
    };
/** Roots/children carry order; two identical actions still have distinct IDs. */
export interface AdaptiveResolvedPlan {
  readonly type: "adaptiveResolvedPlan";
  readonly version: typeof ADAPTIVE_INTENT_VERSION;
  readonly planId: string;
  readonly requestId: string;
  readonly characterId: string;
  readonly dependencies: AdaptiveDependencyStamp;
  readonly roots: readonly string[];
  readonly nodes: readonly AdaptivePlanNode[];
}
/** Host final admission must atomically verify/consume current authority. */
export interface AdaptiveDecisionLease {
  readonly type: "adaptiveDecisionLease";
  readonly version: typeof ADAPTIVE_INTENT_VERSION;
  readonly decisionId: string;
  readonly requestId: string;
  readonly requestDigest: string;
  readonly planId: string;
  readonly planDigest: string;
  readonly identity: AdaptiveIdentityContext;
  readonly dependencies: AdaptiveDependencyStamp;
  readonly authorityReceiptId: string;
  readonly clockId: string;
  readonly hostReceivedAtMs: number;
  readonly issuedAtMs: number;
  readonly expiresAtMs: number;
}
/** Compare a lease with current authoritative state, never a cached notification. */
export interface AdaptiveFreshnessContext {
  readonly nowMs: number;
  readonly clockId: string;
  readonly requestDigest: string;
  readonly planDigest: string;
  readonly identity: AdaptiveIdentityContext;
  readonly dependencies: AdaptiveDependencyStamp;
}
/** Actual measured work, including failures; these numbers do not admit actions. */
export interface AdaptiveWorkMetrics {
  readonly type: "adaptiveWorkMetrics";
  readonly version: typeof ADAPTIVE_INTENT_VERSION;
  readonly route: "registered" | "template" | "learned" | "model";
  readonly modelStatus:
    "not-invoked" | "before-forward" | "completed" | "timed-out";
  readonly telemetry: "complete" | "incomplete";
  readonly modelCalls: number;
  readonly backbonePasses?: number;
  readonly generatedTokens?: number;
  readonly inputTokens?: number;
  readonly processedTokens?: number;
  readonly paddingTokens?: number;
  readonly elapsedMs: number;
}
/** Explicit no-action states never masquerade as a successful clear command. */
export type AdaptiveResolutionOutcome =
  | {
      readonly status: "proposed";
      readonly plan: AdaptiveResolvedPlan;
      readonly coverage: AdaptiveInputCoverage;
      readonly metrics: AdaptiveWorkMetrics;
    }
  | {
      readonly status:
        | "pending"
        | "ambiguous"
        | "denied"
        | "stale"
        | "timeout"
        | "unsupported"
        | "disabled";
      readonly reasons: readonly string[];
      readonly metrics: AdaptiveWorkMetrics;
    };
/** Conditional-write guarantees belong to the authoritative storage implementation. */
export interface AdaptiveOperationContext {
  readonly signal: AbortSignal;
  readonly clockId: string;
  readonly hostReceivedAtMs: number;
  readonly deadlineAtMs: number;
}
/** Implementations own bounded I/O and must honor cancellation/deadline context. */
export interface AdaptiveRegistrationStorePort {
  claim(
    registration: AdaptiveIntentRegistration,
    context: AdaptiveOperationContext,
  ): Promise<AdaptiveNameClaimResult>;
  read(
    intent: AdaptiveIntentReference,
    context: AdaptiveOperationContext,
  ): Promise<AdaptiveCanonicalIntent | null>;
}
/** Evidence can be ingested before any model interpretation exists. */
export interface AdaptiveEvidenceJournalPort {
  append(
    event: AdaptiveIntentEvidence,
    context: AdaptiveOperationContext,
  ): Promise<{
    readonly eventId: string;
    readonly receiptId: string;
    readonly duplicateDelivery: boolean;
  }>;
}
