import { describe, expect, it } from "vitest";
import type { AdaptiveIdentityContext } from "../src/adaptive-intent.js";
import {
  ADAPTIVE_INTENT_VERSION,
  ADAPTIVE_INTENT_ROLLOUT,
  ADAPTIVE_INTENT_LIMITS,
  normalizeAdaptiveIntentName,
  parseAdaptiveCanonicalIntent,
  parseAdaptiveRegistration,
  parseAdaptiveEvidence,
  parseAdaptiveTemplate,
  parseAdaptiveResolvedPlan,
  parseAdaptiveDecisionLease,
  parseAdaptiveWorkMetrics,
  assessAdaptiveEvidence,
  assessAdaptiveFreshness,
  assessAdaptiveTemplate,
  compareAdaptiveMeaning,
  orderedAdaptiveOccurrences,
  parseAdaptiveInputCoverage,
  assessAdaptiveWorkMetrics,
  parseAdaptiveNameClaimReceipt,
  parseAdaptiveNameClaimResult,
} from "../src/adaptive-intent.js";

// Facts and requirements precede implementation. These are public artificial
// records, not model outputs or independently calibrated observations.
const identity = {
  playerId: "player-1",
  speakerId: "speaker-1",
  controllerId: "control-1",
  characterId: "character-1",
  experienceContext: {
    kind: "physical",
    contextId: "room-1",
    revision: "context-1",
  },
  embodiment: { kind: "physical", entityId: "body-entity", revision: "body-1" },
  playerProfileId: "profile-1",
  characterExperienceId: "experience-1",
} satisfies AdaptiveIdentityContext;
const dependencies = {
  registryRevision: "registry-1",
  catalogueRevision: "catalogue-1",
  templateRevision: "bundle-1",
  knowledgeRevision: "knowledge-1",
  worldRulesRevision: "rules-1",
  observationRevision: "scene-1",
  controlRevision: "control-1",
  revocationRevision: "revocations-1",
  evidenceRevision: "evidence-1",
  profileRevision: "profile-1",
  experienceRevision: "experience-1",
  interpreterRevision: "interpreter-1",
};
const frame = {
  coordinateSpace: "world",
  worldId: "world-1",
  observationRevision: "scene-1",
};
const entity = {
  kind: "entity",
  entityId: "entity-1",
  revision: "entity-revision-1",
};
const canonical = () => ({
  type: "adaptiveCanonicalIntent",
  version: ADAPTIVE_INTENT_VERSION,
  intentId: "intent-1",
  revision: "definition-1",
  originatingCharacterId: "character-1",
  meaning: {
    effects: [
      {
        conceptId: "transfer",
        arguments: [
          { name: "source", value: { kind: "text", text: "actor" } },
          {
            name: "destination",
            value: { kind: "parameter", parameter: "recipient" },
          },
        ],
      },
    ],
    conditions: [],
    prohibitions: [],
  },
  parameters: [{ name: "recipient", kind: "entity", required: true }],
});
const registration = () => ({
  type: "adaptiveIntentRegistration",
  version: ADAPTIVE_INTENT_VERSION,
  eventId: "registration-event-1",
  transactionId: "transaction-1",
  definition: canonical(),
  displayName: "Silver Thread",
  normalizedName: "silver thread",
  normalizationVersion: "nfkc-lower-whitespace.v1",
  identity,
  creationEvidenceId: "evidence-1",
});
const source = {
  coordinateSpace: "raw-request",
  requestId: "request-1",
  requestDigest: "request-digest-1",
  start: 0,
  end: 5,
  text: "weave",
};
const claim = {
  scope: {
    intentId: "intent-1",
    revision: "definition-1",
    occurrenceId: "occurrence-1",
  },
  path: "arguments.recipient",
  value: entity,
  source,
};
const evidence = () => ({
  type: "adaptiveIntentEvidence",
  version: ADAPTIVE_INTENT_VERSION,
  eventId: "evidence-1",
  transactionId: "transaction-1",
  requestId: "request-1",
  requestDigest: "request-digest-1",
  identity,
  sourceKind: "direct-selection",
  issuerId: "game-host",
  receiptId: "receipt-1",
  derivation: {
    kind: "non-model",
    parentEventIds: [],
    rootEventIds: ["evidence-1"],
  },
  claims: [claim],
  revokes: [],
  occurredAtMs: 1,
  recordedAtMs: 2,
});
const receipt = (payload: unknown = evidence()) => ({
  receiptId: "receipt-1",
  eventId: "evidence-1",
  transactionId: "transaction-1",
  requestId: "request-1",
  requestDigest: "request-digest-1",
  identity,
  issuerId: "game-host",
  independent: true,
  payload: structuredClone(payload),
});
const template = () => ({
  type: "adaptiveRecognitionTemplate",
  version: ADAPTIVE_INTENT_VERSION,
  templateId: "template-1",
  revision: "template-version-1",
  intent: { intentId: "intent-1", revision: "definition-1" },
  segments: [
    { kind: "literal", text: "weave on " },
    { kind: "slot", slot: "recipient" },
  ],
  slots: [{ name: "recipient", kind: "entity", required: true }],
  guards: [],
  supportedScope: {
    outputKinds: ["entity"],
    maximumOccurrences: 1,
    maximumDelegationDepth: 0,
  },
  evidenceIds: ["evidence-1"],
  dependencies,
  qualification: { status: "pending" },
  publication: "shadow",
});
const action = (occurrenceId: string, operand: unknown = entity) => ({
  kind: "action",
  occurrenceId,
  executorCharacterId: "character-1",
  intent: { intentId: "intent-1", revision: "definition-1" },
  action: { actionId: "executable-1", revision: "action-version-1" },
  arguments: [{ name: "recipient", value: structuredClone(operand) }],
});
const plan = () => ({
  type: "adaptiveResolvedPlan",
  version: ADAPTIVE_INTENT_VERSION,
  planId: "plan-1",
  requestId: "request-1",
  characterId: "character-1",
  dependencies,
  roots: ["first", "second"],
  nodes: [action("first"), action("second")],
});
const lease = () => ({
  type: "adaptiveDecisionLease",
  version: ADAPTIVE_INTENT_VERSION,
  decisionId: "decision-1",
  requestId: "request-1",
  requestDigest: "request-digest-1",
  planId: "plan-1",
  planDigest: "plan-digest",
  identity,
  dependencies,
  authorityReceiptId: "authority-1",
  clockId: "host-clock",
  hostReceivedAtMs: 0,
  issuedAtMs: 10,
  expiresAtMs: 200,
});
const metrics = () => ({
  type: "adaptiveWorkMetrics",
  version: ADAPTIVE_INTENT_VERSION,
  route: "template",
  modelStatus: "not-invoked",
  telemetry: "complete",
  modelCalls: 0,
  backbonePasses: 0,
  generatedTokens: 0,
  inputTokens: 0,
  processedTokens: 0,
  paddingTokens: 0,
  elapsedMs: 20,
});

describe("versioned canonical intent and template contracts", () => {
  it("keeps rollout default off and name normalization explicit/versioned", () => {
    expect(ADAPTIVE_INTENT_ROLLOUT.defaultEnabled).toBe(false);
    expect(ADAPTIVE_INTENT_ROLLOUT.featureFlag).toBe(
      "harmony.actor.services.enabled",
    );
    expect(normalizeAdaptiveIntentName("  Ｓilver\t THREAD ")).toBe(
      "silver thread",
    );
    expect(() => normalizeAdaptiveIntentName(" ")).toThrow();
    expect(Object.isFrozen(ADAPTIVE_INTENT_LIMITS)).toBe(true);
  });
  it("parses detached immutable definitions and registrations without any model candidate", () => {
    const input = registration(),
      copy = structuredClone(input),
      result = parseAdaptiveRegistration(input);
    expect(result).toEqual(copy);
    expect(input).toEqual(copy);
    expect(Object.isFrozen(result.definition.meaning.effects)).toBe(true);
    input.definition.parameters[0].name = "changed";
    expect(result.definition.parameters[0].name).toBe("recipient");
    expect(
      parseAdaptiveCanonicalIntent(canonical()).originatingCharacterId,
    ).toBe("character-1");
  });
  it("rejects unknown fields, schema identity drift, incomplete names and undeclared parameters", () => {
    for (const input of [
      { ...registration(), normalizedName: "another name" },
      { ...registration(), version: "2.0.0" },
      { ...registration(), forgedAuthority: true },
      { ...registration(), definition: { ...canonical(), unknown: true } },
      { ...registration(), definition: { ...canonical(), parameters: [] } },
      {
        ...registration(),
        definition: {
          ...canonical(),
          originatingCharacterId: "unrelated-character",
        },
      },
    ])
      expect(() => parseAdaptiveRegistration(input)).toThrow();
    expect(() =>
      parseAdaptiveCanonicalIntent({
        ...canonical(),
        parameters: [...canonical().parameters, ...canonical().parameters],
      }),
    ).toThrow();
  });
  it("does not silently redefine an existing intent meaning", () => {
    const first = parseAdaptiveCanonicalIntent(canonical());
    expect(
      compareAdaptiveMeaning(
        first,
        parseAdaptiveCanonicalIntent({
          ...canonical(),
          revision: "metadata-2",
        }),
      ),
    ).toBe("same-meaning");
    expect(
      compareAdaptiveMeaning(
        first,
        parseAdaptiveCanonicalIntent({
          ...canonical(),
          meaning: {
            ...canonical().meaning,
            prohibitions: [{ conceptId: "damage", arguments: [] }],
          },
        }),
      ),
    ).toBe("meaning-conflict");
    expect(
      compareAdaptiveMeaning(
        first,
        parseAdaptiveCanonicalIntent({
          ...canonical(),
          intentId: "new-intent",
        }),
      ),
    ).toBe("different-intent");
  });
  it("retains atomic claim receipts without pretending parsing reserved a name", () => {
    const receipt = {
      type: "adaptiveNameClaimReceipt",
      version: ADAPTIVE_INTENT_VERSION,
      receiptId: "server-receipt",
      eventId: "registration-event-1",
      normalizedName: "silver thread",
      normalizationVersion: "nfkc-lower-whitespace.v1",
      winningIntentId: "intent-1",
      originatingCharacterId: "character-1",
      serverSequence: 1,
    };
    for (const status of ["claimed", "duplicate-delivery", "collision"])
      expect(
        parseAdaptiveNameClaimResult({
          type: "adaptiveNameClaimResult",
          version: ADAPTIVE_INTENT_VERSION,
          status,
          requestedEventId:
            status === "collision" ? "other-event" : receipt.eventId,
          receipt,
        }).receipt,
      ).toEqual(receipt);
    expect(() =>
      parseAdaptiveNameClaimReceipt({
        ...receipt,
        normalizedName: " Silver Thread ",
      }),
    ).toThrow();
  });
  it("does not invent player/profile/body identities for NPC or disembodied actors", () => {
    const npc = {
      speakerId: "npc",
      controllerId: "npc-controller",
      characterId: identity.characterId,
      characterExperienceId: identity.characterExperienceId,
      experienceContext: {
        kind: "disembodied",
        contextId: "astral-1",
        revision: "context-2",
      },
    };
    expect(
      parseAdaptiveRegistration({ ...registration(), identity: npc }).identity,
    ).toEqual(npc);
    expect(
      parseAdaptiveRegistration({
        ...registration(),
        identity: {
          ...npc,
          embodiment: {
            kind: "dream",
            revision: "dream-1",
            contextId: "dream-context",
          },
        },
      }).definition.originatingCharacterId,
    ).toBe("character-1");
    expect(() =>
      parseAdaptiveRegistration({
        ...registration(),
        identity: { ...npc, playerProfileId: "orphan-profile" },
      }),
    ).toThrow();
  });
  it("restricts templates to declared typed variability and truthful qualification claims", () => {
    const t = parseAdaptiveTemplate(template()),
      c = parseAdaptiveCanonicalIntent(canonical());
    expect(assessAdaptiveTemplate(t, c)).toEqual([]);
    expect(
      assessAdaptiveTemplate(
        parseAdaptiveTemplate({
          ...template(),
          slots: [{ name: "recipient", kind: "point", required: true }],
          supportedScope: {
            ...template().supportedScope,
            outputKinds: ["point"],
          },
        }),
        c,
      ),
    ).toContain("slot-kind-mismatch");
    expect(() =>
      parseAdaptiveTemplate({ ...template(), publication: "shared" }),
    ).toThrow();
    expect(() =>
      parseAdaptiveTemplate({
        ...template(),
        segments: [{ kind: "slot", slot: "invented" }],
      }),
    ).toThrow();
    expect(() =>
      parseAdaptiveTemplate({
        ...template(),
        qualification: { status: "qualified" },
      }),
    ).toThrow();
    expect(
      parseAdaptiveTemplate({
        ...template(),
        qualification: {
          status: "qualified",
          rawReceiptId: "raw",
          calibrationReceiptId: "cal",
          admittedReplayReceiptId: "replay",
        },
        publication: "shared-disabled",
      }).publication,
    ).toBe("shared-disabled");
  });
});

describe("authoritative field evidence without model laundering", () => {
  it("is pending by default and rejects a forged/mismatched receipt", () => {
    const e = parseAdaptiveEvidence(evidence());
    expect(assessAdaptiveEvidence([claim], [e], []).status).toBe("pending");
    for (const r of [
      { ...receipt(), eventId: "other" },
      { ...receipt(), transactionId: "other" },
      { ...receipt(), identity: { ...identity, characterId: "other" } },
      { ...receipt(), requestDigest: "other" },
    ])
      expect(assessAdaptiveEvidence([claim], [e], [r]).status).toBe("pending");
  });
  it("supports exactly proven fields and retains unsupported clauses as pending", () => {
    const e = parseAdaptiveEvidence(evidence());
    expect(assessAdaptiveEvidence([claim], [e], [receipt()])).toMatchObject({
      status: "supported",
      supportedPaths: ["arguments.recipient"],
      missingPaths: [],
    });
    const extra = {
      ...structuredClone(claim),
      path: "conditions.weather",
      value: { kind: "boolean" as const, boolean: true },
    };
    const partial = assessAdaptiveEvidence([claim, extra], [e], [receipt()]);
    expect(partial.status).toBe("pending");
    expect(partial.missingPaths).toEqual(["conditions.weather"]);
  });
  it("binds exact receipt payload and separate intent/occurrence field scope", () => {
    const changed = parseAdaptiveEvidence({
      ...evidence(),
      claims: [{ ...claim, value: { ...entity, entityId: "altered" } }],
    });
    expect(
      assessAdaptiveEvidence(changed.claims, [changed], [receipt()]).status,
    ).toBe("pending");
    for (const scope of [
      { ...claim.scope, revision: "revision-2" },
      { ...claim.scope, occurrenceId: "occurrence-2" },
      { ...claim.scope, intentId: "intent-2" },
    ])
      expect(
        assessAdaptiveEvidence(
          [{ ...claim, scope }],
          [parseAdaptiveEvidence(evidence())],
          [receipt()],
        ).status,
      ).toBe("pending");
  });
  it("does not turn host-issued model echoes or successful execution into independent intent evidence", () => {
    for (const e of [
      {
        ...evidence(),
        derivation: {
          kind: "model",
          parentEventIds: ["model-1"],
          rootEventIds: ["model-1"],
        },
      },
      { ...evidence(), sourceKind: "model-proposal" },
      { ...evidence(), sourceKind: "execution-result" },
    ])
      expect(
        assessAdaptiveEvidence(
          [claim],
          [parseAdaptiveEvidence(e)],
          [receipt(e)],
        ).status,
      ).toBe("pending");
    const parent = parseAdaptiveEvidence({
      ...evidence(),
      eventId: "model-parent",
      sourceKind: "model-proposal",
      receiptId: "parent-receipt",
    });
    const echo = parseAdaptiveEvidence({
      ...evidence(),
      derivation: {
        kind: "non-model",
        parentEventIds: ["model-parent"],
        rootEventIds: ["model-parent"],
      },
    });
    expect(
      assessAdaptiveEvidence(
        [claim],
        [parent, echo],
        [
          receipt(echo),
          {
            ...receipt(parent),
            receiptId: "parent-receipt",
            eventId: "model-parent",
          },
        ],
      ).status,
    ).toBe("pending");
  });
  it("preserves corrections/revocations, contradictory coverage and source intervals", () => {
    const e = parseAdaptiveEvidence(evidence()),
      revoke = parseAdaptiveEvidence({
        ...evidence(),
        eventId: "revocation",
        sourceKind: "correction",
        revokes: ["evidence-1"],
        claims: [],
        receiptId: "revocation-receipt",
        derivation: {
          kind: "non-model",
          parentEventIds: [],
          rootEventIds: ["revocation"],
        },
      });
    expect(
      assessAdaptiveEvidence(
        [claim],
        [e, revoke],
        [
          receipt(),
          {
            ...receipt(revoke),
            receiptId: "revocation-receipt",
            eventId: "revocation",
            revocationGrant: {
              characterId: identity.characterId,
              characterExperienceId: identity.characterExperienceId,
              eventIds: ["evidence-1"],
            },
          },
        ],
      ).status,
    ).toBe("pending");
    const contradictory = parseAdaptiveEvidence({
      ...evidence(),
      eventId: "other-event",
      receiptId: "other-receipt",
      claims: [{ ...claim, value: { ...entity, entityId: "other" } }],
      derivation: {
        kind: "non-model",
        parentEventIds: [],
        rootEventIds: ["other-event"],
      },
    });
    expect(
      assessAdaptiveEvidence(
        [claim],
        [e, contradictory],
        [
          receipt(),
          {
            ...receipt(contradictory),
            eventId: "other-event",
            receiptId: "other-receipt",
          },
        ],
      ).status,
    ).toBe("conflict");
    expect(() =>
      parseAdaptiveEvidence({
        ...evidence(),
        claims: [{ ...claim, source: { ...source, end: 99 } }],
      }),
    ).toThrow();
  });
});

describe("complete spatial, ordered and delegated output contracts", () => {
  it("requires a concrete selected executable action independently of canonical intent", () => {
    const { action: _selectedAction, ...intentOnly } = action("first");
    const unresolved = { ...plan(), roots: ["first"], nodes: [intentOnly] };
    expect(() => parseAdaptiveResolvedPlan(unresolved)).toThrow();
    const resolved = parseAdaptiveResolvedPlan(plan());
    expect(resolved.nodes[0]).toMatchObject({
      intent: { intentId: "intent-1" },
      action: { actionId: "executable-1", revision: "action-version-1" },
    });
  });
  it("retains identical intentional occurrences and explicit plan order", () => {
    const p = parseAdaptiveResolvedPlan(plan());
    expect(orderedAdaptiveOccurrences(p)).toEqual(["first", "second"]);
    expect(() =>
      parseAdaptiveResolvedPlan({
        ...plan(),
        nodes: [action("first"), action("first")],
      }),
    ).toThrow();
    expect(() =>
      parseAdaptiveResolvedPlan({ ...plan(), roots: ["first", "first"] }),
    ).toThrow();
  });
  it("supports entity, point, region and direction without invented entity substitutes", () => {
    for (const operand of [
      entity,
      { kind: "point", frame, coordinates: [1, 2, 3], units: "metres" },
      { kind: "region", frame, regionId: "region-1", revision: "region-r1" },
      { kind: "direction", frame, vector: [0, 0, -1], units: "unit-vector" },
      {
        kind: "orientation",
        frame,
        quaternion: [0, 0, 0, 1],
        units: "unit-quaternion",
      },
    ]) {
      const p = parseAdaptiveResolvedPlan({
        ...plan(),
        roots: ["first"],
        nodes: [action("first", operand)],
      });
      expect(p.nodes[0]).toMatchObject({
        arguments: [{ name: "recipient", value: operand }],
      });
    }
    for (const operand of [
      { kind: "direction", frame, vector: [0, 0, 0], units: "unit-vector" },
      {
        kind: "orientation",
        frame,
        quaternion: [0, 0, 0, 2],
        units: "unit-quaternion",
      },
      {
        kind: "point",
        frame,
        coordinates: [1, Number.NaN, 3],
        units: "metres",
      },
      {
        kind: "point",
        frame: { ...frame, coordinateSpace: "actor-relative" },
        coordinates: [1, 2, 3],
        units: "metres",
      },
    ])
      expect(() =>
        parseAdaptiveResolvedPlan({
          ...plan(),
          roots: ["first"],
          nodes: [action("first", operand)],
        }),
      ).toThrow();
  });
  it("retains normalized Float32 wire precision without changing direction or orientation values", () => {
    const component = Math.fround(Math.SQRT1_2);
    for (const operand of [
      {
        kind: "direction",
        frame,
        vector: [component, component, 0],
        units: "unit-vector",
      },
      {
        kind: "orientation",
        frame,
        quaternion: [component, 0, 0, component],
        units: "unit-quaternion",
      },
    ]) {
      const p = parseAdaptiveResolvedPlan({
        ...plan(),
        roots: ["first"],
        nodes: [action("first", operand)],
      });
      expect(p.nodes[0]).toMatchObject({ arguments: [{ value: operand }] });
    }
    expect(() =>
      parseAdaptiveResolvedPlan({
        ...plan(),
        roots: ["first"],
        nodes: [
          action("first", {
            kind: "direction",
            frame,
            vector: [0, 0, 0.99],
            units: "unit-vector",
          }),
        ],
      }),
    ).toThrow();
  });
  it("retains delegation consent and rejects cyclic, dangling or multiply owned occurrences", () => {
    const delegated = {
      kind: "delegate",
      occurrenceId: "delegate",
      executorCharacterId: "character-1",
      delegateCharacterId: "npc-1",
      children: ["first"],
      consent: "pending",
    };
    const p = parseAdaptiveResolvedPlan({
      ...plan(),
      roots: ["delegate"],
      nodes: [delegated, { ...action("first"), executorCharacterId: "npc-1" }],
    });
    expect(orderedAdaptiveOccurrences(p)).toEqual(["delegate", "first"]);
    expect(p.nodes[0]).toMatchObject({ consent: "pending" });
    for (const nodes of [
      [{ ...delegated, children: ["delegate"] }],
      [{ ...delegated, children: ["missing"] }],
      [
        { ...delegated, consent: "granted" },
        { ...action("first"), executorCharacterId: "npc-1" },
      ],
    ])
      expect(() =>
        parseAdaptiveResolvedPlan({ ...plan(), roots: ["delegate"], nodes }),
      ).toThrow();
  });
});

describe("freshness and truthful work-accounting contracts", () => {
  it("requires every dependency and principal to remain current through final admission", () => {
    const l = parseAdaptiveDecisionLease(lease());
    const current = {
      nowMs: 100,
      clockId: "host-clock",
      requestDigest: "request-digest-1",
      planDigest: "plan-digest",
      identity,
      dependencies,
    };
    expect(assessAdaptiveFreshness(l, current)).toEqual([]);
    expect(assessAdaptiveFreshness(l, { ...current, nowMs: 200 })).toContain(
      "expired",
    );
    for (const key of Object.keys(dependencies))
      expect(
        assessAdaptiveFreshness(l, {
          ...current,
          dependencies: { ...dependencies, [key]: "changed" },
        }),
      ).toContain("dependency-changed");
    expect(
      assessAdaptiveFreshness(l, {
        ...current,
        identity: { ...identity, characterId: "npc-handover" },
      }),
    ).toContain("principal-changed");
    expect(
      assessAdaptiveFreshness(l, {
        ...current,
        identity: {
          ...identity,
          experienceContext: {
            ...identity.experienceContext,
            revision: "dream-now",
          },
        },
      }),
    ).toContain("principal-changed");
    expect(
      assessAdaptiveFreshness(l, { ...current, planDigest: "forged-plan" }),
    ).toContain("binding-changed");
    expect(() =>
      parseAdaptiveDecisionLease({
        ...lease(),
        expiresAtMs: lease().issuedAtMs,
      }),
    ).toThrow();
    expect(() =>
      parseAdaptiveDecisionLease({
        ...lease(),
        issuedAtMs: 240,
        expiresAtMs: 300,
      }),
    ).toThrow();
    const { profileRevision: _profileRevision, ...noProfileRevision } =
      dependencies;
    expect(() =>
      parseAdaptiveDecisionLease({
        ...lease(),
        dependencies: noProfileRevision,
      }),
    ).toThrow();
    const {
      playerId: _playerId,
      playerProfileId: _profileId,
      ...npcIdentity
    } = identity;
    expect(() =>
      parseAdaptiveDecisionLease({ ...lease(), identity: npcIdentity }),
    ).toThrow();
    expect(
      parseAdaptiveDecisionLease({
        ...lease(),
        identity: npcIdentity,
        dependencies: noProfileRevision,
      }).identity.playerId,
    ).toBeUndefined();
  });
  it("distinguishes zero model routes from one actual model/backbone pass and counts padding", () => {
    expect(parseAdaptiveWorkMetrics(metrics()).modelCalls).toBe(0);
    expect(
      parseAdaptiveWorkMetrics({
        ...metrics(),
        route: "model",
        modelStatus: "completed",
        modelCalls: 1,
        backbonePasses: 1,
        inputTokens: 10,
        paddingTokens: 6,
        processedTokens: 16,
      }).paddingTokens,
    ).toBe(6);
    for (const m of [
      { ...metrics(), backbonePasses: 1 },
      { ...metrics(), inputTokens: 5, processedTokens: 5 },
      {
        ...metrics(),
        route: "model",
        modelStatus: "completed",
        modelCalls: 1,
        backbonePasses: 0,
      },
      {
        ...metrics(),
        route: "model",
        modelStatus: "completed",
        modelCalls: 1,
        backbonePasses: 1,
        inputTokens: 10,
        processedTokens: 9,
      },
    ])
      expect(
        assessAdaptiveWorkMetrics(parseAdaptiveWorkMetrics(m)).length,
      ).toBeGreaterThan(0);
    expect(
      parseAdaptiveWorkMetrics({ ...metrics(), elapsedMs: 300 }).elapsedMs,
    ).toBe(300); // retain real failures; never fabricate on-time work
    expect(
      assessAdaptiveWorkMetrics(
        parseAdaptiveWorkMetrics({ ...metrics(), elapsedMs: 300 }),
      ),
    ).toContain("deadline-exceeded");
    const incomplete = {
      ...metrics(),
      route: "model",
      telemetry: "incomplete",
      modelStatus: "timed-out",
      modelCalls: 1,
      backbonePasses: undefined,
      processedTokens: undefined,
    };
    expect(parseAdaptiveWorkMetrics(incomplete).backbonePasses).toBeUndefined();
    expect(
      assessAdaptiveWorkMetrics(parseAdaptiveWorkMetrics(incomplete)),
    ).toContain("incomplete-telemetry");
    expect(
      assessAdaptiveWorkMetrics(
        parseAdaptiveWorkMetrics({
          ...metrics(),
          route: "model",
          modelStatus: "timed-out",
          modelCalls: 2,
          backbonePasses: 2,
        }),
      ),
    ).toContain("repeated-model-work");
  });
  it("accounts for the complete input and retains unknown suffix constraints", () => {
    const input = {
      type: "adaptiveInputCoverage",
      version: ADAPTIVE_INTENT_VERSION,
      requestId: "r",
      requestDigest: "digest",
      coordinateSpace: "raw-request",
      sourceText: "Use X; only if unknown.",
      status: "partial",
      regions: [
        {
          start: 0,
          end: 6,
          text: "Use X;",
          kind: "operator",
          proofRef: "host:1",
        },
      ],
      uncovered: [
        {
          start: 7,
          end: 23,
          text: "only if unknown.",
          reason: "unknown-condition",
        },
      ],
    };
    expect(parseAdaptiveInputCoverage(input).status).toBe("partial");
    expect(() =>
      parseAdaptiveInputCoverage({
        ...input,
        status: "complete",
        uncovered: [],
      }),
    ).toThrow();
    expect(() =>
      parseAdaptiveInputCoverage({
        ...input,
        regions: [{ ...input.regions[0], text: "wrong" }],
      }),
    ).toThrow();
    const complete = {
      ...input,
      sourceText: "Use X;",
      status: "complete",
      uncovered: [],
    };
    expect(parseAdaptiveInputCoverage(complete).status).toBe("complete");
  });
});
