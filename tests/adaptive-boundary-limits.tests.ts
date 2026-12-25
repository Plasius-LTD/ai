import { describe, expect, it } from "vitest";
import {
  parseAdaptiveEvidence,
  parseAdaptiveEvidenceReceipt,
} from "../src/adaptive-intent.js";

const identity = {
  speakerId: "speaker",
  controllerId: "controller",
  characterId: "character",
  characterExperienceId: "experience",
  experienceContext: { kind: "physical", contextId: "world", revision: "1" },
};
function evidence(overrides: Record<string, unknown> = {}) {
  const value = {
    type: "adaptiveIntentEvidence",
    version: "1.0.0",
    eventId: "event",
    transactionId: "transaction",
    requestId: "request",
    requestDigest: "digest",
    identity,
    sourceKind: "direct-selection",
    issuerId: "issuer",
    receiptId: "receipt",
    claims: [],
    revokes: [],
    occurredAtMs: 1,
    recordedAtMs: 2,
    ...overrides,
  };
  return {
    ...value,
    derivation: {
      kind: "non-model",
      parentEventIds: [],
      rootEventIds: [value.eventId],
    },
  };
}
function receipt() {
  const e = evidence();
  return {
    receiptId: e.receiptId,
    eventId: e.eventId,
    transactionId: e.transactionId,
    requestId: e.requestId,
    requestDigest: e.requestDigest,
    identity: structuredClone(e.identity),
    issuerId: e.issuerId,
    independent: true,
    payload: structuredClone(e),
  };
}
describe("declared adaptive boundary limits survive custom validators", () => {
  it.each([
    "eventId",
    "transactionId",
    "requestId",
    "requestDigest",
    "issuerId",
    "receiptId",
  ])("retains nonempty and 256-character limits for %s", (key) => {
    expect(() =>
      parseAdaptiveEvidence(evidence({ [key]: "x".repeat(256) })),
    ).not.toThrow();
    for (const value of ["", " ", "x".repeat(257)])
      expect(() => parseAdaptiveEvidence(evidence({ [key]: value }))).toThrow();
  });
  it("keeps identity and receipt identifiers bounded instead of checking only whitespace", () => {
    for (const value of ["", "x".repeat(257)]) {
      expect(() =>
        parseAdaptiveEvidence(
          evidence({ identity: { ...identity, characterId: value } }),
        ),
      ).toThrow();
      expect(() =>
        parseAdaptiveEvidenceReceipt({ ...receipt(), receiptId: value }),
      ).toThrow();
    }
  });
  it("keeps the grant target minimum and maximum alongside uniqueness", () => {
    const r = receipt(),
      scoped = (eventIds: string[]) => ({
        ...r,
        revocationGrant: {
          characterId: identity.characterId,
          characterExperienceId: identity.characterExperienceId,
          eventIds,
        },
      });
    expect(() =>
      parseAdaptiveEvidenceReceipt(
        scoped(Array.from({ length: 128 }, (_, i) => "event-" + i)),
      ),
    ).not.toThrow();
    for (const ids of [
      [],
      ["same", "same"],
      Array.from({ length: 129 }, (_, i) => "event-" + i),
    ])
      expect(() => parseAdaptiveEvidenceReceipt(scoped(ids))).toThrow();
  });
});
