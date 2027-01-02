import { describe, expect, it } from "vitest";
import {
  compareAdaptiveMeaning,
  assessAdaptiveTemplate,
  assessAdaptiveEvidence,
  assessAdaptivePlan,
  orderedAdaptiveOccurrences,
  assessAdaptiveFreshness,
  assessAdaptiveWorkMetrics,
} from "../src/adaptive-intent.helpers.js";
import {
  parseAdaptiveCanonicalIntent,
  parseAdaptiveTemplate,
  parseAdaptiveResolvedPlan,
  parseAdaptiveDecisionLease,
} from "../src/adaptive-intent.validation.js";
import { ADAPTIVE_INTENT_VERSION as version } from "../src/adaptive-intent.contract.js";

// These artificial host facts/labels are requirements fixtures, not model evidence.
const wire = <T>(value: T): T => JSON.parse(JSON.stringify(value)) as T;
const identity = {
  speakerId: "speaker",
  controllerId: "controller",
  characterId: "character",
  characterExperienceId: "experience",
  experienceContext: {
    kind: "physical" as const,
    contextId: "world",
    revision: "context-1",
  },
};
const dependencies = {
  registryRevision: "registry",
  catalogueRevision: "catalogue",
  templateRevision: "templates",
  knowledgeRevision: "knowledge",
  worldRulesRevision: "rules",
  observationRevision: "observations",
  controlRevision: "control",
  revocationRevision: "revocations",
  evidenceRevision: "evidence",
  experienceRevision: "experience",
  interpreterRevision: "interpreter",
};
const entity = { kind: "entity", entityId: "recipient", revision: "entity-1" };
const scope = {
  intentId: "intent",
  revision: "definition-1",
  occurrenceId: "occurrence-1",
};
const source = { coordinateSpace: "host-typed", eventRef: "selection" };
const claim = (
  path = "arguments.recipient",
  value: unknown = entity,
  claimScope = scope,
) => wire({ path, value, scope: claimScope, source });
const definition = () => ({
  type: "adaptiveCanonicalIntent",
  version,
  intentId: "intent",
  revision: "definition-1",
  originatingCharacterId: "character",
  parameters: [{ name: "recipient", kind: "entity", required: true }],
  meaning: {
    effects: [
      {
        conceptId: "transfer",
        arguments: [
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
});
const template = () => ({
  type: "adaptiveRecognitionTemplate",
  version,
  templateId: "template",
  revision: "template-1",
  intent: { intentId: "intent", revision: "definition-1" },
  segments: [
    { kind: "literal", text: "apply to " },
    { kind: "slot", slot: "recipient" },
  ],
  slots: [{ name: "recipient", kind: "entity", required: true }],
  guards: [],
  supportedScope: {
    outputKinds: ["entity"],
    maximumOccurrences: 1,
    maximumDelegationDepth: 0,
  },
  evidenceIds: ["event-1"],
  dependencies,
  qualification: { status: "pending" },
  publication: "shadow",
});
function event(
  eventId = "event-1",
  claims: unknown[] = [claim()],
  overrides: Record<string, unknown> = {},
) {
  return wire({
    type: "adaptiveIntentEvidence",
    version,
    eventId,
    transactionId: "transaction",
    requestId: "request",
    requestDigest: "request-digest",
    identity,
    sourceKind: "direct-selection",
    issuerId: "host",
    receiptId: "receipt-" + eventId,
    derivation: {
      kind: "non-model",
      parentEventIds: [],
      rootEventIds: [eventId],
    },
    claims,
    revokes: [],
    occurredAtMs: 1,
    recordedAtMs: 2,
    ...overrides,
  });
}
function receipt(
  e: ReturnType<typeof event>,
  overrides: Record<string, unknown> = {},
) {
  return {
    receiptId: e.receiptId,
    eventId: e.eventId,
    transactionId: e.transactionId,
    requestId: e.requestId,
    requestDigest: e.requestDigest,
    identity: e.identity,
    issuerId: e.issuerId,
    independent: true,
    payload: structuredClone(e),
    ...overrides,
  };
}
const node = (
  occurrenceId = "occurrence-1",
  argumentsInput: unknown[] = [{ name: "recipient", value: entity }],
) =>
  wire({
    kind: "action",
    occurrenceId,
    executorCharacterId: "character",
    intent: { intentId: "intent", revision: "definition-1" },
    action: { actionId: "available-action", revision: "action-1" },
    arguments: argumentsInput,
  });
const plan = () => ({
  type: "adaptiveResolvedPlan",
  version,
  planId: "plan",
  requestId: "request",
  characterId: "character",
  dependencies,
  roots: ["occurrence-1"],
  nodes: [node()],
});
const lease = () => ({
  type: "adaptiveDecisionLease",
  version,
  decisionId: "decision",
  requestId: "request",
  requestDigest: "request-digest",
  planId: "plan",
  planDigest: "plan-digest",
  identity,
  dependencies,
  authorityReceiptId: "authority",
  clockId: "clock",
  hostReceivedAtMs: 10,
  issuedAtMs: 20,
  expiresAtMs: 260,
});
const current = () => ({
  nowMs: 100,
  clockId: "clock",
  requestDigest: "request-digest",
  planDigest: "plan-digest",
  identity,
  dependencies,
});
const metrics = () => ({
  type: "adaptiveWorkMetrics" as const,
  version,
  route: "template" as const,
  modelStatus: "not-invoked" as const,
  telemetry: "complete" as const,
  modelCalls: 0,
  backbonePasses: 0,
  generatedTokens: 0,
  inputTokens: 0,
  processedTokens: 0,
  paddingTokens: 0,
  elapsedMs: 10,
});
const modelMetrics = () => ({
  ...metrics(),
  route: "model" as const,
  modelStatus: "completed" as const,
  modelCalls: 1,
  backbonePasses: 1,
  inputTokens: 12,
  processedTokens: 16,
  paddingTokens: 4,
});

describe("canonical and template compatibility", () => {
  it("keeps canonical attribution, parameters and semantics stable while allowing metadata revisions", () => {
    const a = parseAdaptiveCanonicalIntent(definition());
    expect(
      compareAdaptiveMeaning(
        a,
        parseAdaptiveCanonicalIntent({
          ...definition(),
          revision: "metadata-only",
        }),
      ),
    ).toBe("same-meaning");
    expect(
      compareAdaptiveMeaning(
        a,
        parseAdaptiveCanonicalIntent({ ...definition(), intentId: "other" }),
      ),
    ).toBe("different-intent");
    expect(
      compareAdaptiveMeaning(
        a,
        parseAdaptiveCanonicalIntent({
          ...definition(),
          originatingCharacterId: "other",
        }),
      ),
    ).toBe("meaning-conflict");
    expect(
      compareAdaptiveMeaning(
        a,
        parseAdaptiveCanonicalIntent({
          ...definition(),
          parameters: [{ name: "recipient", kind: "entity", required: false }],
        }),
      ),
    ).toBe("meaning-conflict");
  });
  it("accepts compatible declarations but rejects undeclared slots and changed references/kinds", () => {
    const c = parseAdaptiveCanonicalIntent(definition());
    expect(
      assessAdaptiveTemplate(parseAdaptiveTemplate(template()), c),
    ).toEqual([]);
    expect(
      assessAdaptiveTemplate(
        parseAdaptiveTemplate({
          ...template(),
          intent: { intentId: "other", revision: "old" },
        }),
        c,
      ),
    ).toContain("intent-reference-mismatch");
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
    const extra = {
      ...template(),
      slots: [{ name: "invented", kind: "entity", required: true }],
      segments: [{ kind: "slot", slot: "invented" }],
    };
    expect(assessAdaptiveTemplate(parseAdaptiveTemplate(extra), c)).toEqual(
      expect.arrayContaining(["undeclared-slot", "required-slot-missing"]),
    );
  });
  it("does not weaken required slots or introduce, remove or replace canonical defaults", () => {
    const c = parseAdaptiveCanonicalIntent({
      ...definition(),
      parameters: [
        {
          name: "recipient",
          kind: "entity",
          required: true,
          defaultValue: entity,
        },
      ],
    });
    const t = {
      ...template(),
      slots: [
        {
          name: "recipient",
          kind: "entity",
          required: false,
          defaultValue: entity,
        },
      ],
    };
    expect(assessAdaptiveTemplate(parseAdaptiveTemplate(t), c)).toContain(
      "required-slot-weakened",
    );
    expect(
      assessAdaptiveTemplate(parseAdaptiveTemplate(template()), c),
    ).toContain("default-changed");
    expect(
      assessAdaptiveTemplate(
        parseAdaptiveTemplate({
          ...template(),
          slots: [{ ...template().slots[0], defaultValue: entity }],
        }),
        parseAdaptiveCanonicalIntent(definition()),
      ),
    ).toContain("default-changed");
  });
  it("allows narrower numeric ranges but never widens declared bounds", () => {
    const c = parseAdaptiveCanonicalIntent({
      ...definition(),
      parameters: [
        {
          name: "recipient",
          kind: "number",
          required: true,
          minimum: 1,
          maximum: 10,
        },
      ],
    });
    const t = (bounds: { minimum?: number; maximum?: number }) =>
      parseAdaptiveTemplate({
        ...template(),
        slots: [
          { name: "recipient", kind: "number", required: true, ...bounds },
        ],
        supportedScope: {
          ...template().supportedScope,
          outputKinds: ["number"],
        },
      });
    expect(assessAdaptiveTemplate(t({ minimum: 2, maximum: 8 }), c)).toEqual(
      [],
    );
    for (const bounds of [
      { minimum: 0, maximum: 10 },
      { minimum: 1, maximum: 11 },
      {},
    ])
      expect(assessAdaptiveTemplate(t(bounds), c)).toContain(
        "slot-bounds-widened",
      );
    expect(
      assessAdaptiveTemplate(
        parseAdaptiveTemplate({
          ...template(),
          supportedScope: {
            ...template().supportedScope,
            outputKinds: ["point"],
          },
        }),
        parseAdaptiveCanonicalIntent(definition()),
      ),
    ).toContain("unsupported-output-kind");
  });
  it("requires guard parameters to be canonical and captured or deliberately defaulted", () => {
    const guard = (parameter: string) => ({
      factId: "context.fact",
      equals: { kind: "parameter", parameter },
    });
    const c = parseAdaptiveCanonicalIntent({
      ...definition(),
      parameters: [
        ...definition().parameters,
        { name: "power", kind: "number", required: false },
      ],
    });
    expect(
      assessAdaptiveTemplate(
        parseAdaptiveTemplate({ ...template(), guards: [guard("invented")] }),
        c,
      ),
    ).toContain("undeclared-guard-parameter");
    expect(
      assessAdaptiveTemplate(
        parseAdaptiveTemplate({ ...template(), guards: [guard("power")] }),
        c,
      ),
    ).toContain("unbound-guard-parameter");
    expect(
      assessAdaptiveTemplate(
        parseAdaptiveTemplate({ ...template(), guards: [guard("recipient")] }),
        c,
      ),
    ).toEqual([]);
    const withDefault = parseAdaptiveCanonicalIntent({
      ...definition(),
      parameters: [
        ...definition().parameters,
        {
          name: "power",
          kind: "number",
          required: false,
          defaultValue: { kind: "number", number: 2 },
        },
      ],
    });
    expect(
      assessAdaptiveTemplate(
        parseAdaptiveTemplate({ ...template(), guards: [guard("power")] }),
        withDefault,
      ),
    ).toEqual([]);
    expect(
      assessAdaptiveTemplate(
        parseAdaptiveTemplate({
          ...template(),
          guards: [
            {
              factId: "context.ready",
              equals: { kind: "boolean", boolean: true },
            },
          ],
        }),
        c,
      ),
    ).toEqual([]);
  });
});

describe("exact authoritative evidence and lineage", () => {
  it("supports only exact independently verified payloads and returns immutable detached assessment", () => {
    const e = event(),
      before = structuredClone(e),
      result = assessAdaptiveEvidence([claim()], [e], [receipt(e)]);
    expect(result).toMatchObject({
      status: "supported",
      supportedPaths: ["arguments.recipient"],
      evidenceIds: ["event-1"],
    });
    expect(e).toEqual(before);
    expect(Object.isFrozen(result.supportedPaths)).toBe(true);
    expect(assessAdaptiveEvidence([claim()], [e], []).status).toBe("pending");
    expect(
      assessAdaptiveEvidence(
        [claim()],
        [e],
        [receipt(e, { independent: false })],
      ).status,
    ).toBe("pending");
    expect(
      assessAdaptiveEvidence(
        [
          {
            ...claim(),
            source: { coordinateSpace: "host-typed", eventRef: "unrelated" },
          },
        ],
        [e],
        [receipt(e)],
      ).status,
    ).toBe("pending");
  });
  it("cannot reuse a trusted receipt after changing claims or derivation under the same identifiers", () => {
    const e = event(),
      changed = event("event-1", [
        claim("arguments.recipient", { ...entity, entityId: "forged" }),
      ]);
    expect(
      assessAdaptiveEvidence(changed.claims, [changed], [receipt(e)]).status,
    ).toBe("pending");
    const changedLineage = event("event-1", [claim()], {
      derivation: {
        kind: "non-model",
        parentEventIds: ["unknown"],
        rootEventIds: ["unknown"],
      },
    });
    expect(
      assessAdaptiveEvidence([claim()], [changedLineage], [receipt(e)]).status,
    ).toBe("pending");
  });
  it("distinguishes identical field names across canonical revisions and intentional occurrences", () => {
    const second = claim(
      "arguments.recipient",
      { ...entity, entityId: "second" },
      { ...scope, occurrenceId: "occurrence-2" },
    );
    const e = event("event-1", [claim(), second]);
    expect(
      assessAdaptiveEvidence([claim(), second], [e], [receipt(e)]).status,
    ).toBe("supported");
    for (const changedScope of [
      { ...scope, revision: "other" },
      { ...scope, intentId: "other" },
      { ...scope, occurrenceId: "other" },
    ])
      expect(
        assessAdaptiveEvidence(
          [claim("arguments.recipient", entity, changedScope)],
          [e],
          [receipt(e)],
        ).status,
      ).toBe("pending");
  });
  it("never aggregates fields across unrelated transaction, request or principal groups", () => {
    const other = claim("conditions.ready", { kind: "boolean", boolean: true });
    const a = event("a", [claim()]);
    for (const change of [
      { transactionId: "unrelated" },
      { requestId: "another" },
      { requestDigest: "another" },
      { identity: { ...identity, controllerId: "another" } },
    ]) {
      const b = event("b", [other], change);
      expect(
        assessAdaptiveEvidence(
          [claim(), other],
          [a, b],
          [receipt(a), receipt(b)],
        ).status,
      ).toBe("pending");
    }
    const b = event("b", [other]);
    expect(
      assessAdaptiveEvidence([claim(), other], [a, b], [receipt(a), receipt(b)])
        .status,
    ).toBe("supported");
  });
  it("retains partial and contradictory fields rather than treating a successful subset as complete", () => {
    const a = event("a"),
      b = event("b", [
        claim("arguments.recipient", { ...entity, entityId: "other" }),
      ]);
    expect(
      assessAdaptiveEvidence([claim()], [a, b], [receipt(a), receipt(b)]),
    ).toMatchObject({
      status: "conflict",
      conflictingPaths: ["arguments.recipient"],
      missingPaths: ["arguments.recipient"],
    });
    expect(
      assessAdaptiveEvidence(
        [
          claim(),
          claim("conditions.ready", { kind: "boolean", boolean: true }),
        ],
        [a],
        [receipt(a)],
      ),
    ).toMatchObject({
      status: "pending",
      supportedPaths: ["arguments.recipient"],
      missingPaths: ["conditions.ready"],
    });
    expect(assessAdaptiveEvidence([], [], []).status).toBe("pending");
  });
  it("rejects independent contradictory values for the same occurrence and field even with different verified sources", () => {
    const wanted = claim();
    const conflicting = {
      ...claim("arguments.recipient", { ...entity, entityId: "other" }),
      source: { coordinateSpace: "host-typed", eventRef: "second-selection" },
    };
    const a = event("a", [wanted]), b = event("b", [conflicting]);
    for (const [first, second] of [[a,b],[b,a]] as const)
      expect(assessAdaptiveEvidence([wanted], [first,second], [receipt(first),receipt(second)]))
        .toMatchObject({status:"conflict",supportedPaths:[],missingPaths:["arguments.recipient"],conflictingPaths:["arguments.recipient"]});
    const rawSource = {coordinateSpace:"raw-request",requestId:"request",requestDigest:"request-digest",start:0,end:4,text:"arch"};
    const normalizedSource = {coordinateSpace:"normalized-request",requestId:"request",requestDigest:"request-digest",start:6,end:10,text:"gate"};
    const raw = event("raw", [{...wanted,source:rawSource}]);
    const normalized = event("normalized", [{...conflicting,source:normalizedSource}]);
    expect(assessAdaptiveEvidence(raw.claims,[raw,normalized],[receipt(raw),receipt(normalized)]).status).toBe("conflict");
  });
  it("keeps positive support exact-source-bound and ignores separate deliberate repeats and occurrences",()=>{
    const wanted=claim(),a=event("a",[wanted]);
    const same={...wanted,source:{coordinateSpace:"host-typed",eventRef:"other-source"}};
    const sameEvent=event("same",[same]);
    expect(assessAdaptiveEvidence([wanted],[sameEvent],[receipt(sameEvent)]).status).toBe("pending");
    expect(assessAdaptiveEvidence([wanted],[a,sameEvent],[receipt(a),receipt(sameEvent)])).toMatchObject({status:"supported",evidenceIds:["a"]});
    const different={...same,value:{...entity,entityId:"other"}};
    const unrelated=event("unrelated",[different]);
    expect(assessAdaptiveEvidence([wanted],[unrelated],[receipt(unrelated)])).toMatchObject({status:"pending",conflictingPaths:[]});
    const otherField=claim("conditions.ready",{kind:"boolean",boolean:true});
    const relevant=event("relevant",[otherField,different]);
    expect(assessAdaptiveEvidence([wanted,otherField],[relevant],[receipt(relevant)])).toMatchObject({status:"conflict",supportedPaths:["conditions.ready"],conflictingPaths:["arguments.recipient"]});
    for(const overrides of [{transactionId:"deliberate-repeat"},{requestId:"other-request"},{requestDigest:"other-digest"},{identity:{...identity,controllerId:"other"}}]){
      const b=event("b",[different],overrides);
      expect(assessAdaptiveEvidence([wanted],[a,b],[receipt(a),receipt(b)]).status).toBe("supported");
    }
    for(const changedScope of [{...scope,occurrenceId:"second"},{...scope,revision:"old"},{...scope,intentId:"different-intent"}]){
      const b=event("b",[{...different,scope:changedScope}]);
      expect(assessAdaptiveEvidence([wanted],[a,b],[receipt(a),receipt(b)]).status).toBe("supported");
    }
  });
  it("does not let unauthenticated, model-derived or explicitly withdrawn conflicting sources veto independent evidence",()=>{
    const wanted=claim(), a=event("a",[wanted]);
    const different={...wanted,value:{...entity,entityId:"other"},source:{coordinateSpace:"host-typed",eventRef:"different-event"}};
    const b=event("b",[different]);
    for(const receipts of [[receipt(a)],[receipt(a),receipt(b,{independent:false})],[receipt(a),receipt(b,{issuerId:"mismatch"})]]){
      expect(assessAdaptiveEvidence([wanted],[a,b],receipts).status).toBe("supported");
    }
    const model=event("model",[different],{sourceKind:"model-proposal"});
    expect(assessAdaptiveEvidence([wanted],[a,model],[receipt(a),receipt(model)]).status).toBe("supported");
    const correction=event("correction",[],{sourceKind:"correction",transactionId:"later",revokes:["b"]});
    const grant={characterId:identity.characterId,characterExperienceId:identity.characterExperienceId,eventIds:["b"]};
    expect(assessAdaptiveEvidence([wanted],[a,b,correction],[receipt(a),receipt(b),receipt(correction)]).status).toBe("conflict");
    expect(assessAdaptiveEvidence([wanted],[a,b,correction],[receipt(a),receipt(b),receipt(correction,{revocationGrant:grant})])).toMatchObject({status:"supported",evidenceIds:["a"]});
  });
  it("requires known independently verified roots/parents, without accepting model echoes or cycles", () => {
    const child = (derivation: unknown, sourceKind = "typed-host") =>
      event("child", [claim()], { sourceKind, derivation });
    for (const kind of ["model", "mixed"]) {
      const e = child({ kind, parentEventIds: [], rootEventIds: ["child"] });
      expect(assessAdaptiveEvidence([claim()], [e], [receipt(e)]).status).toBe(
        "pending",
      );
    }
    for (const kind of ["model-proposal", "execution-result"]) {
      const e = child(
        { kind: "non-model", parentEventIds: [], rootEventIds: ["child"] },
        kind,
      );
      expect(assessAdaptiveEvidence([claim()], [e], [receipt(e)]).status).toBe(
        "pending",
      );
    }
    const missing = child({
      kind: "non-model",
      parentEventIds: ["missing"],
      rootEventIds: ["missing"],
    });
    expect(
      assessAdaptiveEvidence([claim()], [missing], [receipt(missing)]).status,
    ).toBe("pending");
    const a = event("a", [], {
        derivation: {
          kind: "non-model",
          parentEventIds: ["child"],
          rootEventIds: ["child"],
        },
      }),
      b = child({
        kind: "non-model",
        parentEventIds: ["a"],
        rootEventIds: ["a"],
      });
    expect(
      assessAdaptiveEvidence([claim()], [a, b], [receipt(a), receipt(b)])
        .status,
    ).toBe("pending");
    const root = event("root", []),
      valid = child({
        kind: "non-model",
        parentEventIds: ["root"],
        rootEventIds: ["root"],
      });
    expect(
      assessAdaptiveEvidence(
        [claim()],
        [root, valid],
        [receipt(root), receipt(valid)],
      ).status,
    ).toBe("supported");
    const missingRoot = child({
      kind: "non-model",
      parentEventIds: [],
      rootEventIds: ["unknown"],
    });
    expect(
      assessAdaptiveEvidence([claim()], [missingRoot], [receipt(missingRoot)])
        .status,
    ).toBe("pending");
  });
  it("requires explicit authorized correction grants and preserves stable character ownership across controllers", () => {
    const original = event(),
      correction = event("correction", [], {
        sourceKind: "correction",
        transactionId: "later",
        identity: { ...identity, controllerId: "npc-controller" },
        revokes: ["event-1"],
      });
    const grant = {
      characterId: identity.characterId,
      characterExperienceId: identity.characterExperienceId,
      eventIds: ["event-1"],
    };
    expect(
      assessAdaptiveEvidence(
        [claim()],
        [original, correction],
        [receipt(original), receipt(correction)],
      ).status,
    ).toBe("supported");
    expect(
      assessAdaptiveEvidence(
        [claim()],
        [original, correction],
        [receipt(original), receipt(correction, { revocationGrant: grant })],
      ).status,
    ).toBe("pending");
    for (const revocationGrant of [
      { ...grant, eventIds: ["other"] },
      { ...grant, characterId: "other" },
      { ...grant, characterExperienceId: "other" },
    ])
      expect(
        assessAdaptiveEvidence(
          [claim()],
          [original, correction],
          [receipt(original), receipt(correction, { revocationGrant })],
        ).status,
      ).toBe("supported");
    for (const targetIdentity of [
      { ...identity, characterId: "other-character" },
      { ...identity, characterExperienceId: "other-experience" },
    ]) {
      const foreign = event("event-1", [claim()], { identity: targetIdentity });
      expect(
        assessAdaptiveEvidence(
          [claim()],
          [foreign, correction],
          [receipt(foreign), receipt(correction, { revocationGrant: grant })],
        ).status,
      ).toBe("supported");
    }
  });
  it("does not authorize model-derived, execution-derived, non-correction or unproved revocations", () => {
    const original = event(),
      grant = {
        characterId: identity.characterId,
        characterExperienceId: identity.characterExperienceId,
        eventIds: ["event-1"],
      };
    for (const overrides of [
      { sourceKind: "model-proposal" },
      { sourceKind: "execution-result" },
      { sourceKind: "direct-selection" },
      {
        derivation: {
          kind: "model",
          parentEventIds: [],
          rootEventIds: ["correction"],
        },
      },
      {
        derivation: {
          kind: "non-model",
          parentEventIds: ["unknown"],
          rootEventIds: ["unknown"],
        },
      },
    ]) {
      const correction = event("correction", [], {
        sourceKind: "correction",
        revokes: ["event-1"],
        ...overrides,
      });
      expect(
        assessAdaptiveEvidence(
          [claim()],
          [original, correction],
          [receipt(original), receipt(correction, { revocationGrant: grant })],
        ).status,
      ).toBe("supported");
    }
  });
  it("rejects duplicate scoped requirements, duplicate events and unbounded assessment work", () => {
    const e = event();
    expect(() =>
      assessAdaptiveEvidence([claim(), claim()], [e], [receipt(e)]),
    ).toThrow();
    expect(() =>
      assessAdaptiveEvidence([claim()], [e, e], [receipt(e)]),
    ).toThrow();
    expect(() =>
      assessAdaptiveEvidence([claim()], [e], [receipt(e), receipt(e)]),
    ).toThrow();
    expect(() => assessAdaptiveEvidence([], Array(257).fill(e), [])).toThrow(
      RangeError,
    );
    expect(() =>
      assessAdaptiveEvidence([], [], Array(257).fill(receipt(e))),
    ).toThrow(RangeError);
  });
});

describe("canonical resolved plan compatibility and current leases", () => {
  it("preserves ordered concrete action choices for repeated intents without substituting actions", () => {
    const available = [
      { actionId: "available-first", revision: "first-revision" },
      { actionId: "available-second", revision: "second-revision" },
    ];
    const first = { ...node("first"), action: available[0] },
      second = { ...node("second"), action: available[1] };
    const p = parseAdaptiveResolvedPlan({
        ...plan(),
        roots: ["first", "second"],
        nodes: [second, first],
      }),
      before = structuredClone(p);
    expect(
      assessAdaptivePlan(p, [parseAdaptiveCanonicalIntent(definition())]),
    ).toEqual([]);
    const byId = new Map(p.nodes.map((n) => [n.occurrenceId, n]));
    expect(orderedAdaptiveOccurrences(p).map((id) => byId.get(id))).toEqual([
      first,
      second,
    ]);
    expect(p).toEqual(before);
  });
  it("checks every intentional action occurrence against its exact canonical revision", () => {
    const p = parseAdaptiveResolvedPlan({
      ...plan(),
      roots: ["occurrence-1", "occurrence-2"],
      nodes: [node(), node("occurrence-2")],
    });
    expect(
      assessAdaptivePlan(p, [parseAdaptiveCanonicalIntent(definition())]),
    ).toEqual([]);
    expect(orderedAdaptiveOccurrences(p)).toEqual([
      "occurrence-1",
      "occurrence-2",
    ]);
    expect(assessAdaptivePlan(p, [])).toContain("canonical-intent-missing");
    expect(
      assessAdaptivePlan(p, [
        parseAdaptiveCanonicalIntent({ ...definition(), revision: "old" }),
      ]),
    ).toContain("intent-revision-mismatch");
  });
  it("rejects missing/undeclared/wrong-kind/out-of-range arguments without silently changing a plan", () => {
    const c = parseAdaptiveCanonicalIntent(definition());
    const p = (args: unknown[]) =>
      parseAdaptiveResolvedPlan({
        ...plan(),
        nodes: [node("occurrence-1", args)],
      });
    expect(assessAdaptivePlan(p([]), [c])).toContain(
      "required-argument-missing",
    );
    expect(
      assessAdaptivePlan(p([{ name: "other", value: entity }]), [c]),
    ).toContain("undeclared-argument");
    expect(
      assessAdaptivePlan(
        p([{ name: "recipient", value: { kind: "number", number: 4 } }]),
        [c],
      ),
    ).toContain("argument-kind-mismatch");
    const numeric = parseAdaptiveCanonicalIntent({
      ...definition(),
      parameters: [
        {
          name: "recipient",
          kind: "number",
          required: true,
          minimum: 2,
          maximum: 4,
          defaultValue: { kind: "number", number: 3 },
        },
      ],
    });
    expect(assessAdaptivePlan(p([]), [numeric])).toContain(
      "required-argument-missing",
    ); // defaults must already be materialized in a resolved plan
    expect(
      assessAdaptivePlan(
        p([{ name: "recipient", value: { kind: "number", number: 5 } }]),
        [numeric],
      ),
    ).toContain("argument-out-of-bounds");
    expect(
      assessAdaptivePlan(
        p([{ name: "recipient", value: { kind: "number", number: 3 } }]),
        [numeric],
      ),
    ).toEqual([]);
  });
  it("preserves optional omissions, delegation order and pending consent without granting execution", () => {
    const optional = parseAdaptiveCanonicalIntent({
      ...definition(),
      parameters: [{ name: "recipient", kind: "entity", required: false }],
    });
    const p = parseAdaptiveResolvedPlan({
      ...plan(),
      roots: ["delegation"],
      nodes: [
        {
          kind: "delegate",
          occurrenceId: "delegation",
          executorCharacterId: "character",
          delegateCharacterId: "npc",
          children: ["occurrence-1"],
          consent: "pending",
        },
        { ...node("occurrence-1", []), executorCharacterId: "npc" },
      ],
    });
    expect(assessAdaptivePlan(p, [optional])).toEqual([]);
    expect(orderedAdaptiveOccurrences(p)).toEqual([
      "delegation",
      "occurrence-1",
    ]);
    expect(() => assessAdaptivePlan(p, [optional, optional])).toThrow();
  });
  it("compares current clock, exact request/plan digests, identities and all dependency revisions", () => {
    const l = parseAdaptiveDecisionLease(lease());
    expect(assessAdaptiveFreshness(l, current())).toEqual([]);
    expect(
      assessAdaptiveFreshness(l, { ...current(), clockId: "other" }),
    ).toContain("clock-mismatch");
    expect(assessAdaptiveFreshness(l, { ...current(), nowMs: 19 })).toContain(
      "clock-mismatch",
    );
    expect(assessAdaptiveFreshness(l, { ...current(), nowMs: 260 })).toContain(
      "expired",
    );
    expect(
      assessAdaptiveFreshness(l, { ...current(), nowMs: Number.NaN }),
    ).toContain("clock-mismatch");
    expect(
      assessAdaptiveFreshness(l, {
        ...current(),
        identity: { ...identity, controllerId: "other" },
      }),
    ).toContain("principal-changed");
    expect(
      assessAdaptiveFreshness(l, { ...current(), requestDigest: "other" }),
    ).toContain("request-changed");
    expect(
      assessAdaptiveFreshness(l, { ...current(), planDigest: "other" }),
    ).toContain("binding-changed");
    for (const key of Object.keys(dependencies))
      expect(
        assessAdaptiveFreshness(l, {
          ...current(),
          dependencies: { ...dependencies, [key]: "changed" },
        }),
      ).toContain("dependency-changed");
    expect(() =>
      parseAdaptiveDecisionLease({ ...lease(), expiresAtMs: 261 }),
    ).toThrow();
  });
});

describe("truthful measured work gates", () => {
  it("accepts honest zero/one-pass accounting without mutating measurements", () => {
    expect(assessAdaptiveWorkMetrics(metrics())).toEqual([]);
    expect(assessAdaptiveWorkMetrics(modelMetrics())).toEqual([]);
    const m = { ...modelMetrics(), elapsedMs: 400 };
    expect(assessAdaptiveWorkMetrics(m)).toContain("deadline-exceeded");
    expect(m.elapsedMs).toBe(400);
    expect(
      assessAdaptiveWorkMetrics({ ...metrics(), elapsedMs: 250 }),
    ).toContain("deadline-exceeded");
  });
  it("never substitutes unknown timeout telemetry with zeros or admits repeated/generative work", () => {
    expect(
      assessAdaptiveWorkMetrics({
        ...modelMetrics(),
        modelStatus: "timed-out",
        telemetry: "incomplete",
        backbonePasses: undefined,
        inputTokens: undefined,
        processedTokens: undefined,
        paddingTokens: undefined,
        generatedTokens: undefined,
      }),
    ).toContain("incomplete-telemetry");
    expect(
      assessAdaptiveWorkMetrics({
        ...modelMetrics(),
        modelCalls: 2,
        backbonePasses: 2,
      }),
    ).toContain("repeated-model-work");
    expect(
      assessAdaptiveWorkMetrics({ ...modelMetrics(), generatedTokens: 1 }),
    ).toContain("unexpected-generated-tokens");
  });
  it("reports incomplete and timed-out model work even when all observed counts are consistent", () => {
    const before = {
      ...metrics(),
      route: "model" as const,
      modelStatus: "before-forward" as const,
      modelCalls: 1,
    };
    expect(assessAdaptiveWorkMetrics(before)).toContain(
      "incomplete-model-work",
    );
    const timedOut = {
      ...modelMetrics(),
      modelStatus: "timed-out" as const,
      elapsedMs: 20,
    };
    expect(assessAdaptiveWorkMetrics(timedOut)).toContain("model-timed-out");
    expect(before.backbonePasses).toBe(0);
    expect(timedOut.elapsedMs).toBe(20);
  });
  it("detects status/token arithmetic contradictions while retaining observed values", () => {
    expect(
      assessAdaptiveWorkMetrics({ ...metrics(), modelCalls: 1 }),
    ).toContain("unexpected-model-work");
    expect(
      assessAdaptiveWorkMetrics({ ...modelMetrics(), backbonePasses: 0 }),
    ).toContain("incomplete-model-call");
    expect(
      assessAdaptiveWorkMetrics({ ...modelMetrics(), processedTokens: 15 }),
    ).toContain("token-accounting-mismatch");
    expect(
      assessAdaptiveWorkMetrics({
        ...modelMetrics(),
        modelStatus: "before-forward",
      }),
    ).toContain("backbone-status-mismatch");
    expect(
      assessAdaptiveWorkMetrics({ ...modelMetrics(), modelCalls: 0 }),
    ).toContain("backbone-status-mismatch");
    expect(assessAdaptiveWorkMetrics({ ...metrics(), route: "model" })).toEqual(
      [],
    );
    expect(
      assessAdaptiveWorkMetrics({
        ...modelMetrics(),
        modelStatus: "not-invoked",
      }),
    ).toContain("unexpected-model-work");
  });
});
