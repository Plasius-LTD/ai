import { describe, expect, it } from "vitest";
import {
  ADAPTIVE_INTENT_VERSION,
  normalizeAdaptiveIntentName,
  parseAdaptiveCanonicalIntent,
  parseAdaptiveRegistration,
  parseAdaptiveTemplate,
} from "../src/adaptive-intent.js";

const identity = {
  speakerId: "host-speaker",
  controllerId: "npc-controller",
  characterId: "mira",
  characterExperienceId: "mira-experience",
  experienceContext: {
    kind: "disembodied",
    contextId: "memory-room",
    revision: "scene-2",
  },
};
const definition = () => ({
  type: "adaptiveCanonicalIntent",
  version: ADAPTIVE_INTENT_VERSION,
  intentId: "intent-solar",
  revision: "meaning-1",
  originatingCharacterId: "mira",
  meaning: {
    effects: [
      {
        conceptId: "world-defined-unseen-concept",
        arguments: [
          {
            name: "recipient",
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

describe("public adaptive intent boundaries", () => {
  it("keeps experience and embodiment tags host-defined, including flashbacks", () => {
    const result = parseAdaptiveRegistration({
      type: "adaptiveIntentRegistration",
      version: ADAPTIVE_INTENT_VERSION,
      eventId: "name-in-flashback",
      transactionId: "transaction-flashback",
      definition: definition(),
      displayName: "Solar Orb",
      normalizedName: "solar orb",
      normalizationVersion: "nfkc-lower-whitespace.v1",
      identity: {
        ...identity,
        experienceContext: {
          kind: "mcc:flashback",
          contextId: "past-event",
          revision: "past-2",
        },
        embodiment: {
          kind: "host:memory-echo",
          contextId: "past-event",
          revision: "echo-1",
        },
      },
      creationEvidenceId: "independent-host-evidence",
    });
    expect(result.identity.experienceContext.kind).toBe("mcc:flashback");
    expect(result.identity.embodiment?.kind).toBe("host:memory-echo");
  });
  it("supports arbitrary game-defined meanings and disembodied NPC registration without a player profile", () => {
    const registered = parseAdaptiveRegistration({
      type: "adaptiveIntentRegistration",
      version: ADAPTIVE_INTENT_VERSION,
      eventId: "deliberate-name-1",
      transactionId: "transaction-1",
      definition: definition(),
      displayName: "Solar Orb",
      normalizedName: "solar orb",
      normalizationVersion: "nfkc-lower-whitespace.v1",
      identity,
      creationEvidenceId: "host-evidence-1",
    });
    expect(registered.definition.originatingCharacterId).toBe("mira");
    expect(registered.identity.playerId).toBeUndefined();
    expect(registered.identity.embodiment).toBeUndefined();
    expect(Object.isFrozen(registered.definition.meaning.effects[0])).toBe(
      true,
    );
  });

  it("rejects added meaning fields and malformed discriminants at nested boundaries", () => {
    const input = definition();
    expect(() =>
      parseAdaptiveCanonicalIntent({
        ...input,
        meaning: {
          ...input.meaning,
          secretNewCondition: "only during a storm",
        },
      }),
    ).toThrow();
    expect(() =>
      parseAdaptiveCanonicalIntent({
        ...input,
        meaning: {
          ...input.meaning,
          effects: [
            {
              conceptId: "transfer",
              arguments: [
                {
                  name: "recipient",
                  value: {
                    kind: "number",
                    number: 2,
                    entityId: "smuggled-target",
                  },
                },
              ],
            },
          ],
        },
      }),
    ).toThrow();
    expect(() =>
      parseAdaptiveCanonicalIntent({ ...input, version: "99.0.0" }),
    ).toThrow();
    expect(() =>
      parseAdaptiveCanonicalIntent({ ...input, type: undefined }),
    ).toThrow();
  });

  it("requires declared parameters without deleting arbitrary concepts or supplied role names", () => {
    const input = definition();
    expect(
      parseAdaptiveCanonicalIntent(input).meaning.effects[0].conceptId,
    ).toBe("world-defined-unseen-concept");
    expect(() =>
      parseAdaptiveCanonicalIntent({ ...input, parameters: [] }),
    ).toThrow();
    expect(() =>
      parseAdaptiveCanonicalIntent({
        ...input,
        parameters: [
          {
            name: "recipient",
            kind: "number",
            required: false,
            minimum: 1,
            maximum: 5,
            defaultValue: { kind: "number", number: 6 },
          },
        ],
      }),
    ).toThrow();
  });

  it("keeps one deterministic normalization policy and never treats arbitrary template shape as publication", () => {
    expect(normalizeAdaptiveIntentName("  ＳＯＬＡＲ\nOrb  ")).toBe(
      "solar orb",
    );
    expect(() => normalizeAdaptiveIntentName("x".repeat(257))).toThrow();
    expect(() =>
      parseAdaptiveTemplate({
        type: "adaptiveRecognitionTemplate",
        version: ADAPTIVE_INTENT_VERSION,
        publication: "shared",
        qualification: { status: "qualified" },
      }),
    ).toThrow();
  });
});
