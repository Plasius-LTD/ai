import { describe, expect, it } from "vitest";
import {
  assessAdaptiveEvidence,
  assessAdaptiveEvidenceAuthority,
} from "../src/adaptive-intent.helpers.js";
import type {
  AdaptiveEvidenceReceipt,
  AdaptiveFieldClaim,
  AdaptiveIntentEvidence,
} from "../src/adaptive-intent.contract.js";

// Artificial verified-host fixtures, never production receipt authentication.
const identity = {
  speakerId: "speaker",
  controllerId: "player-controller",
  characterId: "character",
  characterExperienceId: "continuity",
  experienceContext: { kind: "physical", contextId: "world", revision: "1" },
};
function event(
  eventId: string,
  overrides: Partial<AdaptiveIntentEvidence> = {},
): AdaptiveIntentEvidence {
  return {
    type: "adaptiveIntentEvidence",
    version: "1.0.0",
    eventId,
    transactionId: "transaction-" + eventId,
    requestId: "request-" + eventId,
    requestDigest: "digest-" + eventId,
    identity: structuredClone(identity),
    sourceKind: "direct-selection",
    issuerId: "trusted-host",
    receiptId: "receipt-" + eventId,
    derivation: {
      kind: "non-model",
      parentEventIds: [],
      rootEventIds: [eventId],
    },
    claims: [],
    revokes: [],
    occurredAtMs: 1,
    recordedAtMs: 2,
    ...overrides,
  };
}
function receipt(
  e: AdaptiveIntentEvidence,
  overrides: Partial<AdaptiveEvidenceReceipt> = {},
): AdaptiveEvidenceReceipt {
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
    ...overrides,
  };
}
const grant = (eventIds: string[]) => ({
  characterId: identity.characterId,
  characterExperienceId: identity.characterExperienceId,
  eventIds,
});
function correction(id = "correction", target = "original") {
  return event(id, {
    sourceKind: "correction",
    revokes: [target],
    identity: { ...structuredClone(identity), controllerId: "npc-controller" },
  });
}
function permutations<T>(items: readonly T[]): T[][] {
  return items.length
    ? items.flatMap((item, index) =>
        permutations(items.filter((_, i) => i !== index)).map((rest) => [
          item,
          ...rest,
        ]),
      )
    : [[]];
}
const claim: AdaptiveFieldClaim = {
  scope: { intentId: "intent", revision: "1", occurrenceId: "occurrence" },
  path: "arguments.target",
  value: { kind: "entity", entityId: "target", revision: "1" },
  source: { coordinateSpace: "host-typed", eventRef: "selection" },
};

describe("independent origin and withdrawal authority", () => {
  it("resolves a graph at the supported bound without recursive provisional states", () => {
    const records = Array.from({ length: 256 }, (_, i) =>
      event(
        "event-" + i,
        i
          ? {
              derivation: {
                kind: "non-model",
                parentEventIds: ["event-" + (i - 1)],
                rootEventIds: ["event-0"],
              },
            }
          : {},
      ),
    );
    const result = assessAdaptiveEvidenceAuthority(
      "event-255",
      records,
      records.map((e) => receipt(e)),
    );
    expect(result.origin).toBe("independent");
    expect(result.effectiveEventIds).toHaveLength(256);
  });
  it("can withdraw an exactly bound model diagnostic without trusting its contents", () => {
    const original = event("original", { sourceKind: "model-proposal" });
    const change = correction();
    const receipts = [
      receipt(original, { independent: false }),
      receipt(change, { revocationGrant: grant(["original"]) }),
    ];
    const result = assessAdaptiveEvidenceAuthority(
      "correction",
      [original, change],
      receipts,
    );
    expect(result.origin).toBe("independent");
    expect(result.authorizedTargetIds).toEqual(["original"]);
    expect(result.withdrawnEventIds).toEqual(["original"]);
    expect(
      assessAdaptiveEvidenceAuthority("original", [original, change], receipts)
        .origin,
    ).toBe("denied");
  });
  it("admits a claim-free correction with an exact scoped grant across controller handover", () => {
    const original = event("original"),
      change = correction();
    const result = assessAdaptiveEvidenceAuthority(
      change.eventId,
      [original, change],
      [
        receipt(original),
        receipt(change, { revocationGrant: grant([original.eventId]) }),
      ],
    );
    expect(result.origin).toBe("independent");
    expect(result.reasons).toEqual([]);
    expect(result.authorizedTargetIds).toEqual(["original"]);
    expect(result.pendingTargetIds).toEqual([]);
    expect(result.deniedTargetIds).toEqual([]);
    expect(result.withdrawnEventIds).toEqual(["original"]);
    expect(result.effectiveEventIds).toEqual(["correction"]);
    expect(
      assessAdaptiveEvidence(
        [],
        [original, change],
        [receipt(original), receipt(change)],
      ).status,
    ).toBe("pending");
  });

  it("keeps unknown events, receipts, dependencies, grants and targets pending", () => {
    const original = event("original"),
      change = correction();
    expect(assessAdaptiveEvidenceAuthority("missing", [], []).origin).toBe(
      "pending",
    );
    expect(
      assessAdaptiveEvidenceAuthority(original.eventId, [original], []).origin,
    ).toBe("pending");
    const child = event("child", {
      derivation: {
        kind: "non-model",
        parentEventIds: ["missing"],
        rootEventIds: ["missing"],
      },
    });
    expect(
      assessAdaptiveEvidenceAuthority("child", [child], [receipt(child)])
        .origin,
    ).toBe("pending");
    for (const receipts of [
      [receipt(change)],
      [receipt(change, { revocationGrant: grant(["original"]) })],
    ]) {
      const result = assessAdaptiveEvidenceAuthority(
        "correction",
        [change],
        receipts,
      );
      expect(result.origin).toBe("independent");
      expect(result.pendingTargetIds).toEqual(["original"]);
      expect(result.withdrawnEventIds).toEqual([]);
    }
    const missingTargetReceipt = assessAdaptiveEvidenceAuthority(
      "correction",
      [original, change],
      [receipt(change, { revocationGrant: grant(["original"]) })],
    );
    expect(missingTargetReceipt.pendingTargetIds).toEqual(["original"]);
  });

  it.each(["model", "mixed"] as const)(
    "denies known %s derivation even without its receipt",
    (kind) => {
      const e = event("tainted", {
        derivation: { kind, parentEventIds: [], rootEventIds: ["tainted"] },
      });
      expect(assessAdaptiveEvidenceAuthority(e.eventId, [e], []).origin).toBe(
        "denied",
      );
    },
  );
  it.each(["model-proposal", "execution-result"] as const)(
    "denies %s and descendants despite exact signatures",
    (sourceKind) => {
      const root = event("root", { sourceKind }),
        child = event("child", {
          derivation: {
            kind: "non-model",
            parentEventIds: ["root"],
            rootEventIds: ["root"],
          },
        });
      const records = [root, child];
      expect(
        assessAdaptiveEvidenceAuthority(
          "child",
          records,
          records.map((e) => receipt(e)),
        ).origin,
      ).toBe("denied");
    },
  );

  it("denies mismatched receipt payload and context instead of accepting a claimed independent label", () => {
    const e = event("original");
    for (const forged of [
      receipt(e, { independent: false }),
      receipt(e, { requestDigest: "another" }),
      receipt(e, { identity: { ...identity, characterId: "other" } }),
      receipt(e, { payload: event("original", { claims: [claim] }) }),
      receipt(e, { transactionId: "another" }),
      receipt(e, { issuerId: "another" }),
    ])
      expect(
        assessAdaptiveEvidenceAuthority(e.eventId, [e], [forged]).origin,
      ).toBe("denied");
  });

  it("requires exact target receipts and grants for the stable character and experience", () => {
    const original = event("original"),
      change = correction();
    for (const revocationGrant of [
      { ...grant(["original"]), characterId: "other" },
      { ...grant(["original"]), characterExperienceId: "other" },
      grant(["another"]),
    ]) {
      const result = assessAdaptiveEvidenceAuthority(
        "correction",
        [original, change],
        [receipt(original), receipt(change, { revocationGrant })],
      );
      expect(result.deniedTargetIds).toEqual(["original"]);
      expect(result.withdrawnEventIds).toEqual([]);
    }
    for (const key of ["characterId", "characterExperienceId"] as const) {
      const foreign = event("original", {
        identity: { ...identity, [key]: "other" },
      });
      expect(
        assessAdaptiveEvidenceAuthority(
          "correction",
          [foreign, change],
          [
            receipt(foreign),
            receipt(change, { revocationGrant: grant(["original"]) }),
          ],
        ).deniedTargetIds,
      ).toEqual(["original"]);
    }
    const substituted = receipt(original, {
      payload: event("original", { claims: [claim] }),
    });
    expect(
      assessAdaptiveEvidenceAuthority(
        "correction",
        [original, change],
        [
          substituted,
          receipt(change, { revocationGrant: grant(["original"]) }),
        ],
      ).deniedTargetIds,
    ).toEqual(["original"]);
  });

  it("cannot withdraw through a non-correction event, pending source or model-derived correction", () => {
    const original = event("original");
    for (const change of [
      event("change", { revokes: ["original"] }),
      correction("change"),
      event("change", {
        sourceKind: "correction",
        revokes: ["original"],
        derivation: {
          kind: "mixed",
          parentEventIds: [],
          rootEventIds: ["change"],
        },
      }),
    ]) {
      const receipts = [
        receipt(original),
        receipt(change, { revocationGrant: grant(["original"]) }),
      ];
      if (
        change.sourceKind === "correction" &&
        change.derivation.kind === "non-model"
      )
        receipts.pop();
      const result = assessAdaptiveEvidenceAuthority(
        "change",
        [original, change],
        receipts,
      );
      expect(result.authorizedTargetIds).toEqual([]);
      expect(result.withdrawnEventIds).toEqual([]);
    }
  });

  it("does not restore old evidence when its correction is withdrawn; new learning has a new identity", () => {
    const original = event("original", { claims: [claim] }),
      change = correction(),
      undo = correction("undo", "correction"),
      fresh = event("fresh", { claims: [claim] });
    const records = [original, change, undo, fresh],
      receipts = records.map((e) =>
        receipt(
          e,
          e.sourceKind === "correction"
            ? { revocationGrant: grant([...e.revokes]) }
            : {},
        ),
      );
    const result = assessAdaptiveEvidenceAuthority(
      "correction",
      records,
      receipts,
    );
    expect(result.origin).toBe("independent");
    expect(result.authorizedTargetIds).toEqual(["original"]);
    expect(result.withdrawnEventIds).toEqual(["correction", "original"]);
    expect(result.effectiveEventIds).toEqual(["fresh", "undo"]);
    expect(assessAdaptiveEvidence([claim], records, receipts).status).toBe(
      "supported",
    );
    expect(
      assessAdaptiveEvidence([claim], records.slice(0, 3), receipts.slice(0, 3))
        .status,
    ).toBe("pending");
    for (const order of permutations(records))
      expect(
        assessAdaptiveEvidenceAuthority(
          "correction",
          order,
          [...receipts].reverse(),
        ),
      ).toEqual(result);
  });

  it("makes descendants ineffective when their independently established root is withdrawn", () => {
    const original = event("original"),
      child = event("child", {
        claims: [claim],
        derivation: {
          kind: "non-model",
          parentEventIds: ["original"],
          rootEventIds: ["original"],
        },
      }),
      change = correction();
    const records = [original, child, change],
      receipts = records.map((e) =>
        receipt(
          e,
          e === change ? { revocationGrant: grant(["original"]) } : {},
        ),
      );
    const result = assessAdaptiveEvidenceAuthority("child", records, receipts);
    expect(result.origin).toBe("independent");
    expect(result.withdrawnEventIds).toEqual(["child", "original"]);
    expect(result.effectiveEventIds).toEqual(["correction"]);
    expect(assessAdaptiveEvidence([claim], records, receipts).status).toBe(
      "pending",
    );
  });

  it("propagates known model taint through cycles in every order while unresolved pure cycles stay pending", () => {
    const a = event("a", {
        derivation: {
          kind: "non-model",
          parentEventIds: ["b"],
          rootEventIds: ["b"],
        },
      }),
      b = event("b", {
        derivation: {
          kind: "non-model",
          parentEventIds: ["a", "model"],
          rootEventIds: ["model"],
        },
      }),
      model = event("model", { sourceKind: "model-proposal" });
    for (const records of permutations([a, b, model])) {
      for (const id of ["a", "b"])
        expect(
          assessAdaptiveEvidenceAuthority(
            id,
            records,
            records.map((e) => receipt(e)),
          ).origin,
        ).toBe("denied");
    }
    const pureB = event("b", {
      derivation: {
        kind: "non-model",
        parentEventIds: ["a"],
        rootEventIds: ["a"],
      },
    });
    for (const records of permutations([a, pureB]))
      expect(
        assessAdaptiveEvidenceAuthority(
          "a",
          records,
          records.map((e) => receipt(e)),
        ).origin,
      ).toBe("pending");
  });

  it("preserves immutable inputs and returns deeply frozen sets, with bounded duplicate-safe inputs", () => {
    const records = [event("original")],
      receipts = records.map((e) => receipt(e)),
      before = structuredClone({ records, receipts });
    const result = assessAdaptiveEvidenceAuthority(
      "original",
      records,
      receipts,
    );
    expect({ records, receipts }).toEqual(before);
    expect(Object.isFrozen(result)).toBe(true);
    for (const value of Object.values(result))
      if (Array.isArray(value)) expect(Object.isFrozen(value)).toBe(true);
    expect(() =>
      assessAdaptiveEvidenceAuthority(
        "original",
        [records[0], records[0]],
        receipts,
      ),
    ).toThrow();
    expect(() =>
      assessAdaptiveEvidenceAuthority("original", records, [
        receipts[0],
        receipts[0],
      ]),
    ).toThrow();
    expect(() =>
      assessAdaptiveEvidenceAuthority(
        "original",
        Array(257).fill(records[0]),
        [],
      ),
    ).toThrow();
    expect(() =>
      assessAdaptiveEvidenceAuthority(
        "original",
        [],
        Array(257).fill(receipts[0]),
      ),
    ).toThrow();
    for (const id of ["", " ", " original", "x".repeat(257)])
      expect(() =>
        assessAdaptiveEvidenceAuthority(id, records, receipts),
      ).toThrow();
  });
});
