import { createSchema, field, type SchemaShape } from "@plasius/schema";
import {
  ADAPTIVE_INTENT_LIMITS as L,
  ADAPTIVE_INTENT_VERSION as V,
  ADAPTIVE_NAME_NORMALIZATION as N,
} from "./adaptive-intent.contract.js";
import type {
  AdaptiveCanonicalIntent,
  AdaptiveIntentRegistration,
  AdaptiveRecognitionTemplate,
  AdaptiveIntentEvidence,
  AdaptiveEvidenceReceipt,
  AdaptiveFieldClaim,
  AdaptiveResolvedPlan,
  AdaptiveDecisionLease,
  AdaptiveWorkMetrics,
  AdaptiveInputCoverage,
  AdaptiveNameClaimReceipt,
  AdaptiveNameClaimResult,
  AdaptiveValue,
  AdaptiveParameter,
} from "./adaptive-intent.contract.js";

const id = () =>
  field
    .string()
    .validator((v) => v.trim() === v)
    .min(1)
    .max(256);
const text = (max = 2048) => field.string().min(1).max(max);
const finite = () => field.number().validator(Number.isFinite);
const uint = () => finite().validator((v) => Number.isSafeInteger(v) && v >= 0);
const ids = (max = 128) => field.array(id()).max(max);
const distinct = (values: readonly string[]) =>
  new Set(values).size === values.length;
const kindValues = [
  "entity",
  "action",
  "actor",
  "point",
  "region",
  "direction",
  "orientation",
  "text",
  "number",
  "boolean",
] as const;
const intentRef = () => field.object({ intentId: id(), revision: id() });
const identity = () =>
  field
    .object({
      playerId: id().optional(),
      speakerId: id(),
      controllerId: id(),
      characterId: id(),
      playerProfileId: id().optional(),
      characterExperienceId: id(),
      experienceContext: field.object({
        kind: id(),
        contextId: id(),
        revision: id(),
      }),
      embodiment: field
        .object({
          kind: id(),
          revision: id(),
          entityId: id().optional(),
          contextId: id().optional(),
        })
        .optional(),
    })
    .validator((v) => {
      const x = v as unknown as {
        playerId?: string;
        playerProfileId?: string;
        embodiment?: { kind: string; entityId?: string; contextId?: string };
      };
      return (
        (x.playerProfileId === undefined || x.playerId !== undefined) &&
        (!x.embodiment || !!x.embodiment.entityId || !!x.embodiment.contextId)
      );
    });
const dependencies = () =>
  field.object({
    registryRevision: id(),
    catalogueRevision: id(),
    templateRevision: id(),
    knowledgeRevision: id(),
    worldRulesRevision: id(),
    observationRevision: id(),
    controlRevision: id(),
    revocationRevision: id(),
    evidenceRevision: id(),
    profileRevision: id().optional(),
    experienceRevision: id(),
    interpreterRevision: id(),
    modelRevision: id().optional(),
  });
const frame = () =>
  field
    .object({
      coordinateSpace: field.string().enum(["world", "actor-relative"]),
      worldId: id(),
      observationRevision: id(),
      anchorEntityId: id().optional(),
    })
    .validator((v) => {
      const x = v as unknown as {
        coordinateSpace: string;
        anchorEntityId?: string;
      };
      return x.coordinateSpace === "actor-relative"
        ? !!x.anchorEntityId
        : x.anchorEntityId === undefined;
    });
const vector = (n: number) => field.array(finite()).min(n).max(n);
const allowedValueKeys: Record<string, readonly string[]> = {
  entity: ["kind", "entityId", "revision"],
  action: ["kind", "actionId", "revision"],
  actor: ["kind", "actorId", "controlRevision"],
  point: ["kind", "frame", "coordinates", "units"],
  region: ["kind", "frame", "regionId", "revision"],
  direction: ["kind", "frame", "vector", "units"],
  orientation: ["kind", "frame", "quaternion", "units"],
  text: ["kind", "text"],
  number: ["kind", "number", "units"],
  boolean: ["kind", "boolean"],
  parameter: ["kind", "parameter"],
};
function valueInvariant(value: unknown): boolean {
  const x = value as Record<string, unknown>,
    keys = allowedValueKeys[String(x.kind)];
  if (!keys || Object.keys(x).some((k) => !keys.includes(k))) return false;
  if (keys.some((k) => k !== "units" && x[k] === undefined)) return false;
  if (x.kind === "point") return x.units === "metres";
  if (x.kind === "direction" || x.kind === "orientation") {
    const values = (
      x.kind === "direction" ? x.vector : x.quaternion
    ) as number[];
    return (
      x.units ===
        (x.kind === "direction" ? "unit-vector" : "unit-quaternion") &&
      Math.abs(Math.hypot(...values) - 1) <= L.unitLengthTolerance
    );
  }
  return true;
}
const valueField = () =>
  field
    .object({
      kind: field.string().enum([...kindValues, "parameter"]),
      entityId: id().optional(),
      actionId: id().optional(),
      actorId: id().optional(),
      regionId: id().optional(),
      revision: id().optional(),
      controlRevision: id().optional(),
      frame: frame().optional(),
      coordinates: vector(3).optional(),
      vector: vector(3).optional(),
      quaternion: vector(4).optional(),
      units: id().optional(),
      text: text().optional(),
      number: finite().optional(),
      boolean: field.boolean().optional(),
      parameter: id().optional(),
    })
    .validator(valueInvariant);
const argument = () => field.object({ name: id(), value: valueField() });
const condition = () => field.object({ factId: id(), equals: valueField() });
const effect = () =>
  field
    .object({
      conceptId: id(),
      arguments: field.array(argument()).max(L.arguments),
    })
    .validator((v) =>
      distinct(
        (v as unknown as { arguments: { name: string }[] }).arguments.map(
          (a) => a.name,
        ),
      ),
    );
const parameter = () =>
  field
    .object({
      name: id(),
      kind: field.string().enum(kindValues),
      required: field.boolean(),
      defaultValue: valueField().optional(),
      minimum: finite().optional(),
      maximum: finite().optional(),
    })
    .validator((v) => {
      const p = v as unknown as AdaptiveParameter;
      return (
        (!p.defaultValue || p.defaultValue.kind === p.kind) &&
        (p.kind === "number" ||
          (p.minimum === undefined && p.maximum === undefined)) &&
        (p.minimum === undefined ||
          p.maximum === undefined ||
          p.minimum <= p.maximum) &&
        (!p.defaultValue ||
          p.defaultValue.kind !== "number" ||
          ((p.minimum === undefined || p.defaultValue.number >= p.minimum) &&
            (p.maximum === undefined || p.defaultValue.number <= p.maximum)))
      );
    });
function canonicalInvariant(c: AdaptiveCanonicalIntent): boolean {
  const names = c.parameters.map((p) => p.name);
  if (!distinct(names)) return false;
  const values: AdaptiveValue[] = [];
  for (const e of [...c.meaning.effects, ...c.meaning.prohibitions])
    for (const a of e.arguments) values.push(a.value);
  for (const p of c.meaning.conditions) values.push(p.equals);
  return values.every(
    (value) => value.kind !== "parameter" || names.includes(value.parameter),
  );
}
const canonicalShape = () => ({
  type: field.string().enum(["adaptiveCanonicalIntent"]),
  version: field.string().enum([V]),
  intentId: id(),
  revision: id(),
  originatingCharacterId: id(),
  meaning: field.object({
    effects: field.array(effect()).min(1).max(L.effects),
    conditions: field.array(condition()).max(64),
    prohibitions: field.array(effect()).max(L.effects),
  }),
  parameters: field.array(parameter()).max(L.parameters),
});
const sourceField = () =>
  field
    .object({
      coordinateSpace: field
        .string()
        .enum(["raw-request", "normalized-request", "host-typed"]),
      requestId: id().optional(),
      requestDigest: id().optional(),
      start: uint().optional(),
      end: uint().optional(),
      text: text(L.requestCharacters).optional(),
      eventRef: id().optional(),
    })
    .validator((v) => {
      const s = v as unknown as Record<string, unknown>;
      if (s.coordinateSpace === "host-typed")
        return Object.keys(s).length === 2 && typeof s.eventRef === "string";
      return (
        s.eventRef === undefined &&
        typeof s.requestId === "string" &&
        typeof s.requestDigest === "string" &&
        typeof s.text === "string" &&
        typeof s.start === "number" &&
        typeof s.end === "number" &&
        s.start >= 0 &&
        s.end > s.start &&
        s.end - s.start === s.text.length &&
        s.end <= L.requestCharacters
      );
    });
const claimField = () =>
  field.object({
    scope: field.object({ intentId: id(), revision: id(), occurrenceId: id() }),
    path: id(),
    value: valueField(),
    source: sourceField(),
  });
function evidenceShape() {
  return {
    eventId: id(),
    transactionId: id(),
    requestId: id(),
    requestDigest: id(),
    identity: identity(),
    sourceKind: field
      .string()
      .enum([
        "registration",
        "direct-selection",
        "correction",
        "typed-host",
        "model-proposal",
        "execution-result",
      ]),
    issuerId: id(),
    receiptId: id(),
    derivation: field.object({
      kind: field.string().enum(["non-model", "model", "mixed"]),
      parentEventIds: ids(),
      rootEventIds: ids().min(1),
    }),
    claims: field.array(claimField()).max(L.claims),
    revokes: ids(),
    occurredAtMs: uint(),
    recordedAtMs: uint(),
  };
}
function evidenceInvariant(e: AdaptiveIntentEvidence) {
  return (
    e.recordedAtMs >= e.occurredAtMs &&
    distinct(
      e.claims.map(
        (c) =>
          `${c.scope.intentId}:${c.scope.revision}:${c.scope.occurrenceId}:${c.path}`,
      ),
    ) &&
    distinct(e.revokes) &&
    distinct(e.derivation.parentEventIds) &&
    distinct(e.derivation.rootEventIds) &&
    !e.derivation.parentEventIds.includes(e.eventId) &&
    e.claims.every(
      (c) =>
        c.source.coordinateSpace === "host-typed" ||
        (c.source.requestId === e.requestId &&
          c.source.requestDigest === e.requestDigest),
    )
  );
}
const receiptShape = () => ({
  receiptId: id(),
  eventId: id(),
  transactionId: id(),
  requestId: id(),
  requestDigest: id(),
  identity: identity(),
  issuerId: id(),
  independent: field.boolean(),
  payload: field
    .object({
      type: field.string().enum(["adaptiveIntentEvidence"]),
      version: field.string().enum([V]),
      ...evidenceShape(),
    })
    .validator((v) =>
      evidenceInvariant(v as unknown as AdaptiveIntentEvidence),
    ),
  revocationGrant: field
    .object({
      characterId: id(),
      characterExperienceId: id(),
      eventIds: field.array(id()).validator(distinct).min(1).max(128),
    })
    .optional(),
});

/** Detached immutable parsed DTOs; no host authentication is performed here. */
export function freezeAdaptive<T>(value: T): T {
  if (value !== null && typeof value === "object") {
    for (const child of Object.values(value)) freezeAdaptive(child);
    Object.freeze(value);
  }
  return value;
}
function contract<T>(
  type: string,
  shape: SchemaShape,
  invariant: (value: T) => boolean = () => true,
) {
  const schema = createSchema(shape, type, {
    version: V,
    unknownFields: "reject",
    identity: "exact",
    schemaValidator: (value, context) =>
      context?.wasProvided("type") === true &&
      context.wasProvided("version") &&
      invariant(value as unknown as T),
  });
  return (input: unknown): T => {
    if (
      input === null ||
      typeof input !== "object" ||
      Object.getOwnPropertyDescriptor(input, "type")?.value !== type ||
      Object.getOwnPropertyDescriptor(input, "version")?.value !== V
    )
      throw new TypeError("Invalid " + type + " envelope");
    const result = schema.validate(input);
    if (!result.valid) throw new TypeError("Invalid " + type);
    return freezeAdaptive(structuredClone(result.value)) as T;
  };
}
/** Exact source-independent versioned normalization, not fuzzy name matching. */
export function normalizeAdaptiveIntentName(value: string): string {
  if (typeof value !== "string" || !value.trim() || value.length > 256)
    throw new TypeError("Invalid intent name");
  const result = value
    .normalize("NFKC")
    .toLocaleLowerCase("en-GB")
    .trim()
    .replace(/\s+/gu, " ");
  if (!result || result.length > 256)
    throw new TypeError("Invalid normalized intent name");
  return result;
}
/** Validate canonical parameters, role references and stable character attribution. */
export const parseAdaptiveCanonicalIntent = contract<AdaptiveCanonicalIntent>(
  "adaptiveCanonicalIntent",
  canonicalShape(),
  canonicalInvariant,
);
/** Validates a name claim; only the authoritative store can actually claim it. */
export const parseAdaptiveRegistration = contract<AdaptiveIntentRegistration>(
  "adaptiveIntentRegistration",
  {
    eventId: id(),
    transactionId: id(),
    definition: field
      .object(canonicalShape())
      .validator((v) =>
        canonicalInvariant(v as unknown as AdaptiveCanonicalIntent),
      ),
    displayName: text(256),
    normalizedName: text(256),
    normalizationVersion: field.string().enum([N]),
    identity: identity(),
    creationEvidenceId: id(),
  },
  (value) =>
    value.normalizedName === normalizeAdaptiveIntentName(value.displayName) &&
    value.definition.originatingCharacterId === value.identity.characterId,
);
/** Validate an atomic receipt shape without asserting its issuer is authentic. */
const nameReceiptShape = () => ({
  receiptId: id(),
  eventId: id(),
  normalizedName: text(256),
  normalizationVersion: field.string().enum([N]),
  winningIntentId: id(),
  originatingCharacterId: id(),
  serverSequence: uint(),
});
export const parseAdaptiveNameClaimReceipt = contract<AdaptiveNameClaimReceipt>(
  "adaptiveNameClaimReceipt",
  nameReceiptShape(),
  (v) => normalizeAdaptiveIntentName(v.normalizedName) === v.normalizedName,
);
/** Duplicate delivery wraps its unchanged receipt rather than rewriting history. */
export const parseAdaptiveNameClaimResult = contract<AdaptiveNameClaimResult>(
  "adaptiveNameClaimResult",
  {
    requestedEventId: id(),
    status: field.string().enum(["claimed", "duplicate-delivery", "collision"]),
    receipt: field.object({
      type: field.string().enum(["adaptiveNameClaimReceipt"]),
      version: field.string().enum([V]),
      ...nameReceiptShape(),
    }),
  },
  (v) =>
    normalizeAdaptiveIntentName(v.receipt.normalizedName) ===
      v.receipt.normalizedName &&
    (v.status === "collision"
      ? v.requestedEventId !== v.receipt.eventId
      : v.requestedEventId === v.receipt.eventId),
);
/** Validate supported template structure; publication/calibration remain external. */
export const parseAdaptiveTemplate = contract<AdaptiveRecognitionTemplate>(
  "adaptiveRecognitionTemplate",
  {
    templateId: id(),
    revision: id(),
    intent: intentRef(),
    segments: field
      .array(
        field
          .object({
            kind: field.string().enum(["literal", "slot"]),
            text: text().optional(),
            slot: id().optional(),
          })
          .validator((v) => {
            const s = v as unknown as {
              kind: string;
              text?: string;
              slot?: string;
            };
            return s.kind === "literal"
              ? s.text !== undefined && s.slot === undefined
              : s.slot !== undefined && s.text === undefined;
          }),
      )
      .min(1)
      .max(L.templateSegments),
    slots: field.array(parameter()).max(L.parameters),
    guards: field.array(condition()).max(64),
    supportedScope: field.object({
      outputKinds: field
        .array(field.string().enum(kindValues))
        .min(1)
        .max(kindValues.length),
      maximumOccurrences: uint(),
      maximumDelegationDepth: uint(),
    }),
    evidenceIds: ids().min(1),
    dependencies: dependencies(),
    qualification: field.object({
      status: field.string().enum(["pending", "qualified", "revoked"]),
      rawReceiptId: id().optional(),
      calibrationReceiptId: id().optional(),
      admittedReplayReceiptId: id().optional(),
    }),
    publication: field.string().enum(["shadow", "shared-disabled", "shared"]),
  },
  (t) =>
    distinct(t.slots.map((p) => p.name)) &&
    distinct(t.evidenceIds) &&
    distinct(t.supportedScope.outputKinds) &&
    t.supportedScope.maximumOccurrences >= 1 &&
    t.supportedScope.maximumOccurrences <= L.planNodes &&
    t.supportedScope.maximumDelegationDepth <= L.planDepth &&
    t.segments.every(
      (s) => s.kind !== "slot" || t.slots.some((p) => p.name === s.slot),
    ) &&
    t.slots.every((p) =>
      t.segments.some((s) => s.kind === "slot" && s.slot === p.name),
    ) &&
    (t.qualification.status !== "qualified" ||
      (!!t.qualification.rawReceiptId &&
        !!t.qualification.calibrationReceiptId &&
        !!t.qualification.admittedReplayReceiptId)) &&
    (t.publication !== "shared" || t.qualification.status === "qualified"),
);
/** Validate transaction-linked journal data; this never grants evidence trust. */
export const parseAdaptiveEvidence = contract<AdaptiveIntentEvidence>(
  "adaptiveIntentEvidence",
  evidenceShape(),
  evidenceInvariant,
);
const receiptsSchema = createSchema(receiptShape(), "adaptiveEvidenceReceipt", {
  unknownFields: "reject",
});
/** Receipt shape validation does not replace host verification. */
export function parseAdaptiveEvidenceReceipt(
  input: unknown,
): AdaptiveEvidenceReceipt {
  const r = receiptsSchema.validate(input);
  if (!r.valid) throw new TypeError("Invalid evidence receipt");
  const copy = structuredClone(r.value) as unknown as Record<string, unknown>;
  delete copy.type;
  delete copy.version;
  return freezeAdaptive(copy) as unknown as AdaptiveEvidenceReceipt;
}
const claimsSchema = createSchema(
  { claims: field.array(claimField()).max(L.claims) },
  "adaptiveFieldClaims",
  { unknownFields: "reject" },
);
/** Validate claims supplied to pure coverage comparison. */
export function parseAdaptiveClaims(
  input: readonly unknown[],
): readonly AdaptiveFieldClaim[] {
  const r = claimsSchema.validate({ claims: input });
  if (!r.valid) throw new TypeError("Invalid field claims");
  return freezeAdaptive(
    structuredClone(r.value!.claims),
  ) as unknown as readonly AdaptiveFieldClaim[];
}

function planInvariant(p: AdaptiveResolvedPlan): boolean {
  const byId = new Map(p.nodes.map((n) => [n.occurrenceId, n]));
  if (byId.size !== p.nodes.length || !distinct(p.roots)) return false;
  const visited = new Set<string>();
  const visit = (id: string, executor: string, depth: number): boolean => {
    const n = byId.get(id);
    if (
      !n ||
      visited.has(id) ||
      depth > L.planDepth ||
      n.executorCharacterId !== executor
    )
      return false;
    visited.add(id);
    if (n.kind === "action")
      return (
        distinct(n.arguments.map((a) => a.name)) &&
        n.arguments.every(
          (a) => (a.value as AdaptiveValue).kind !== "parameter",
        )
      );
    return (
      distinct(n.children) &&
      n.children.length > 0 &&
      (n.consent === "granted"
        ? !!n.consentReceiptId
        : n.consentReceiptId === undefined) &&
      n.children.every((child) =>
        visit(child, n.delegateCharacterId, depth + 1),
      )
    );
  };
  return (
    p.roots.every((root) => visit(root, p.characterId, 0)) &&
    visited.size === p.nodes.length
  );
}
/** Validate a complete bounded ordered/delegated tree, without executing it. */
export const parseAdaptiveResolvedPlan = contract<AdaptiveResolvedPlan>(
  "adaptiveResolvedPlan",
  {
    planId: id(),
    requestId: id(),
    characterId: id(),
    dependencies: dependencies(),
    roots: ids(L.planNodes).min(1),
    nodes: field
      .array(
        field
          .object({
            kind: field.string().enum(["action", "delegate"]),
            occurrenceId: id(),
            executorCharacterId: id(),
            intent: intentRef().optional(),
            action: field.object({ actionId: id(), revision: id() }).optional(),
            arguments: field.array(argument()).max(L.arguments).optional(),
            delegateCharacterId: id().optional(),
            children: ids(L.planNodes).optional(),
            consent: field.string().enum(["pending", "granted"]).optional(),
            consentReceiptId: id().optional(),
          })
          .validator((v) => {
            const n = v as unknown as Record<string, unknown>;
            return n.kind === "action"
              ? !!n.intent &&
                  !!n.action &&
                  Array.isArray(n.arguments) &&
                  n.delegateCharacterId === undefined &&
                  n.children === undefined &&
                  n.consent === undefined &&
                  n.consentReceiptId === undefined
              : !!n.delegateCharacterId &&
                  Array.isArray(n.children) &&
                  !!n.consent &&
                  n.intent === undefined &&
                  n.action === undefined &&
                  n.arguments === undefined;
          }),
      )
      .min(1)
      .max(L.planNodes),
  },
  planInvariant,
);
/** The 250ms boundary starts at host receipt, not at lease issuance. */
export const parseAdaptiveDecisionLease = contract<AdaptiveDecisionLease>(
  "adaptiveDecisionLease",
  {
    decisionId: id(),
    requestId: id(),
    requestDigest: id(),
    planId: id(),
    planDigest: id(),
    identity: identity(),
    dependencies: dependencies(),
    authorityReceiptId: id(),
    clockId: id(),
    hostReceivedAtMs: finite(),
    issuedAtMs: finite(),
    expiresAtMs: finite(),
  },
  (l) =>
    l.hostReceivedAtMs >= 0 &&
    l.issuedAtMs >= l.hostReceivedAtMs &&
    l.expiresAtMs > l.issuedAtMs &&
    l.expiresAtMs - l.hostReceivedAtMs <= L.maximumDecisionMs &&
    (l.dependencies.profileRevision !== undefined) ===
      (l.identity.playerProfileId !== undefined),
);
/** Retain observed failures. Use assessment, not parsing, for decision gates. */
export const parseAdaptiveWorkMetrics = contract<AdaptiveWorkMetrics>(
  "adaptiveWorkMetrics",
  {
    route: field.string().enum(["registered", "template", "learned", "model"]),
    modelStatus: field
      .string()
      .enum(["not-invoked", "before-forward", "completed", "timed-out"]),
    telemetry: field.string().enum(["complete", "incomplete"]),
    modelCalls: uint(),
    backbonePasses: uint().optional(),
    generatedTokens: uint().optional(),
    inputTokens: uint().optional(),
    processedTokens: uint().optional(),
    paddingTokens: uint().optional(),
    elapsedMs: finite().min(0),
  },
);
/** Every meaningful source unit must be covered or explicitly unresolved. */
export const parseAdaptiveInputCoverage = contract<AdaptiveInputCoverage>(
  "adaptiveInputCoverage",
  {
    requestId: id(),
    requestDigest: id(),
    coordinateSpace: field.string().enum(["raw-request", "normalized-request"]),
    sourceText: text(L.requestCharacters),
    status: field.string().enum(["complete", "partial"]),
    regions: field
      .array(
        field.object({
          start: uint(),
          end: uint(),
          text: text(L.requestCharacters),
          kind: field
            .string()
            .enum(["literal", "slot", "operator", "constraint", "punctuation"]),
          proofRef: id(),
        }),
      )
      .max(256),
    uncovered: field
      .array(
        field.object({
          start: uint(),
          end: uint(),
          text: text(L.requestCharacters),
          reason: id(),
        }),
      )
      .max(128),
  },
  (c) => {
    const covered = new Uint8Array(c.sourceText.length),
      uncovered = new Uint8Array(c.sourceText.length);
    for (const [spans, mask] of [
      [c.regions, covered],
      [c.uncovered, uncovered],
    ] as const)
      for (const s of spans) {
        if (
          s.end <= s.start ||
          s.end > c.sourceText.length ||
          c.sourceText.slice(s.start, s.end) !== s.text
        )
          return false;
        for (let i = s.start; i < s.end; i++) mask[i] = 1;
      }
    for (let i = 0; i < c.sourceText.length; i++)
      if (
        !/\s/u.test(c.sourceText[i]) &&
        ((!covered[i] && !uncovered[i]) || (covered[i] && uncovered[i]))
      )
        return false;
    return c.status === "complete"
      ? c.uncovered.length === 0
      : c.uncovered.length > 0;
  },
);
