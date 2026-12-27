import { describe, expect, it } from "vitest";
import { createAIRequestEnvelope } from "../src/agentic-foundation.js";
import { createSemanticCatalogue, createSemanticResolver, fitSemanticConfidence, semanticConfidence,
  SEMANTIC_INTENT_SCHEMA, type SemanticActionDefinition, type SemanticIntent, type SemanticRequest } from "../experiments/semantic-intent/runtime/semantic-intent.js";
import { validateSemanticIntent } from "../experiments/semantic-intent/runtime/semantic-intent.validation.js";

const binding = { kind: "act" as const, actionId: "new-spell", targetId: "near" };
const fact = { operation: "transfer", resource: "heat", source: "target", destination: "actor" };
const intent: SemanticIntent = { schema: "semantic-intent.v1", mode: "act", desired: [fact], forbidden: [], conditions: [], target: { kind: "nearest", where: { affiliation: "enemy" } }, unresolved: [] };
function action(id = "new-spell", effect = fact): SemanticActionDefinition {
  return { id, revision: "1", name: id, description: "A host-approved effect recipe", phrases: [], kind: "spell", origin: "dynamic", effects: [effect], effectsComplete: true, preconditions: [] };
}
function request(text = "Draw their warmth into me", actorId = "actor-a"): SemanticRequest {
  return createAIRequestEnvelope({ requestId: "request-1", taskKind: "game.semantic-intent", actor: { actorId, actorType: "service" }, input: { text }, context: {
    knowledgeRevision: "knowledge-1", worldRulesRevision: "laws-1", origin: [0, 0, 0], references: {}, facts: {}, concepts: [],
    targets: [{ id: "near", name: "Mira", position: [1, 0, 0], facts: { affiliation: "enemy" } }, { id: "far", name: "Soren", position: [4, 0, 0], facts: { affiliation: "enemy" } }],
  } });
}
function fit() {
  return fitSemanticConfidence((["model", "learned"] as const).flatMap(route => Array.from({ length: 40 }, (_, i) => ({ source: "independent-calibration" as const, partition: "calibration" as const, route, independenceId: `${route}-world-${i}`, expected: intent, predicted: intent, expectedBinding: binding, predictedBinding: binding }))), { modelRevision: "model-1", pipelineRevision: "pipeline-1", schema: SEMANTIC_INTENT_SCHEMA, firstRawPassed: true, firstRawReceipt: "registered-first-receipt" });
}
function setup(options: { intent?: SemanticIntent; confidence?: ReturnType<typeof fit>; flags?: Record<string, boolean>; delay?: number; authority?: boolean } = {}) {
  let calls = 0;
  const catalogue = createSemanticCatalogue([action()], { revision: "catalogue-1" });
  const resolver = createSemanticResolver({ pipelineRevision: "pipeline-1", catalogue: () => catalogue, flags: () => options.flags ?? { "harmony.actor.services.enabled": true }, model: { revision: "model-1", async interpret(_request, signal) {
    calls++; if (options.delay) await new Promise(resolve => setTimeout(resolve, options.delay));
    if (signal.aborted) throw new Error("cancelled");
    return { intent: options.intent ?? intent, modelRevision: "model-1", backbonePasses: 1 };
  } }, confidence: options.confidence ?? fit(), authority: () => options.authority !== false,
  verifyFeedback: feedback => feedback.evidenceId === "verified-player-intent" });
  return { resolver, catalogue, calls: () => calls };
}

describe("semantic intent contracts and full catalogue", () => {
  it("matches arbitrary runtime effect identities without a fixed spell-class list", () => {
    const novel = { operation: "unseen-resonance", resource: "violet-charge", source: "region", destination: "target" };
    const c = createSemanticCatalogue([action("never-trained-name", novel)], { revision: "new-effects" });
    expect(c.match({ ...intent, desired: [novel] }).matches.map(a => a.id)).toEqual(["never-trained-name"]);
  });
  it("uses all 30000 entries and preserves role direction and close-effect rivals", () => {
    const definitions = Array.from({ length: 30000 }, (_, i) => ({ ...action(`action-${i}`, { ...fact, resource: `resource-${i}` }), kind: (i % 3 === 2 ? "action" : "spell") as "action" | "spell", origin: (i < 15000 ? "known" : "dynamic") as "known" | "dynamic" }));
    const c = createSemanticCatalogue(definitions, { revision: "30000" });
    expect(c.size).toBe(30000);
    expect(c.match({ ...intent, desired: [{ ...fact, resource: "resource-29999" }] }).matches.map(a => a.id)).toEqual(["action-29999"]);
    expect(c.match({ ...intent, desired: [{ ...fact, source: "actor", destination: "target", resource: "resource-29999" }] }).matches).toHaveLength(0);
    expect(c.match({ ...intent, desired: [{ operation: "transfer" }] }).matches).toHaveLength(30000);
  });
  it("cannot combine fields from different effects to invent a matching effect", () => {
    const c = createSemanticCatalogue([{ ...action(), effects: [{ operation: "create", resource: "heat" }, { operation: "transfer", resource: "charge" }] }], { revision: "mixed" });
    expect(c.match({ ...intent, desired: [{ operation: "transfer", resource: "heat" }] }).matches).toHaveLength(0);
  });
  it("unknown collateral effects do not establish a requested prohibition", () => {
    const c = createSemanticCatalogue([{ ...action(), effectsComplete: false }], { revision: "incomplete" });
    expect(c.match({ ...intent, forbidden: [{ operation: "freeze" }] }).unresolved).toEqual(["new-spell"]);
  });
  it("rejects duplicate action IDs and mutations cannot change an indexed definition", () => {
    expect(() => createSemanticCatalogue([action(), action()], { revision: "duplicate" })).toThrow();
    const original = action();const c = createSemanticCatalogue([original], { revision: "immutable" });
    expect(Object.isFrozen(c.match(intent).matches[0])).toBe(true);
  });
});
describe("semantic admission and verified automatic resolver learning", () => {
  it("uses the semantic model for language without any pre-resolver grammar", async () => {
    const s = setup();const r = await s.resolver.resolve(request());
    expect(r.reason).toBe("accepted");expect(r.binding).toEqual({ kind: "act", actionId: "new-spell", targetId: "near" });expect(r.modelCalls).toBe(1);expect(r.confidence).toBeGreaterThanOrEqual(.9);
  });
  it("never promotes mechanical execution success or unverified intent", async () => {
    const s = setup();const r = await s.resolver.resolve(request());
    expect(await s.resolver.feedback({ candidateId: r.learningCandidateId!, actorId: "actor-a", requestId: "request-1", confirmedIntent: intent, evidenceId: "verified-player-intent", kind: "execution-succeeded" })).toBe(false);
    await s.resolver.resolve(request());expect(s.calls()).toBe(2);
  });
  it("automatically learns confirmed semantic intent and re-resolves moving targets", async () => {
    const s = setup();const r = await s.resolver.resolve(request());
    expect(await s.resolver.feedback({ candidateId: r.learningCandidateId!, actorId: "actor-a", requestId: "request-1", confirmedIntent: intent, evidenceId: "verified-player-intent", kind: "intent-confirmed" })).toBe(true);
    const base = request();const moved: SemanticRequest = { ...base, context: { ...base.context!, targets: [{ id: "other-near", name: "Tamsin", position: [0, 0, 1], facts: { affiliation: "enemy" } }] } };
    const next = await s.resolver.resolve(moved);expect(next.route).toBe("learned");expect(next.modelCalls).toBe(0);expect(next.binding?.targetId).toBe("other-near");
    expect(s.calls()).toBe(1);
  });
  it("revokes a promoted interpretation and permits a verified correction", async () => {
    const s = setup();const r = await s.resolver.resolve(request());
    const feedback = { candidateId: r.learningCandidateId!, actorId: "actor-a", requestId: "request-1", confirmedIntent: intent, evidenceId: "verified-player-intent", kind: "intent-confirmed" as const };
    expect(await s.resolver.feedback(feedback)).toBe(true);
    expect(await s.resolver.feedback({ ...feedback, kind: "intent-rejected" })).toBe(false);
    const retry = await s.resolver.resolve(request());expect(retry.route).toBe("model");expect(s.calls()).toBe(2);
    expect(await s.resolver.feedback({ ...feedback, candidateId: retry.learningCandidateId!, kind: "intent-corrected" })).toBe(true);
    expect((await s.resolver.resolve(request())).route).toBe("learned");
  });
  it("does not admit a learned proposal revoked while authority is pending", async () => {
    const c = createSemanticCatalogue([action()], { revision: "stable" });let pause = false;let release!: () => void;let entered!: () => void;
    const inside = new Promise<void>(resolve => { entered = resolve; });const held = new Promise<void>(resolve => { release = resolve; });
    const resolver = createSemanticResolver({ pipelineRevision: "pipeline-1", catalogue: () => c, flags: () => ({ "harmony.actor.services.enabled": true }), model: { revision: "model-1", interpret: async () => ({ intent, modelRevision: "model-1", backbonePasses: 1 }) }, confidence: fit(), authority: async () => { if (pause) { entered();await held; }return true; }, verifyFeedback: () => true });
    const first = await resolver.resolve(request());const f = { candidateId: first.learningCandidateId!, actorId: "actor-a", requestId: "request-1", confirmedIntent: intent, evidenceId: "verified", kind: "intent-confirmed" as const };
    expect(await resolver.feedback(f)).toBe(true);pause = true;const pending = resolver.resolve(request());await inside;
    await resolver.feedback({ ...f, kind: "intent-rejected" });release();expect((await pending).reason).toBe("stale");
  });
  it("learned intent never crosses actor scope", async () => {
    const s = setup();const r = await s.resolver.resolve(request());
    expect(await s.resolver.feedback({ candidateId: r.learningCandidateId!, actorId: "actor-b", requestId: "request-1", confirmedIntent: intent, evidenceId: "verified-player-intent", kind: "intent-confirmed" })).toBe(false);
    await s.resolver.resolve(request("Draw their warmth into me", "actor-b"));expect(s.calls()).toBe(2);
  });
  it("missing remote flag prevents model calls and learned reuse", async () => {
    const s = setup({ flags: { "ai.agentic.foundation.enabled": true } });
    expect((await s.resolver.resolve(request())).reason).toBe("disabled");expect(s.calls()).toBe(0);
  });
  it("requires literal true from authority and feedback verifiers", async () => {
    const c = createSemanticCatalogue([action()], { revision: "strict-authority" });
    const options = { pipelineRevision: "pipeline-1", catalogue: () => c, flags: () => ({ "harmony.actor.services.enabled": true }), model: { revision: "model-1", interpret: async () => ({ intent, modelRevision: "model-1", backbonePasses: 1 as const }) }, confidence: fit(), authority: () => "yes" as unknown as boolean, verifyFeedback: () => ({ ok: true }) as unknown as boolean };
    const resolver = createSemanticResolver(options);const r = await resolver.resolve(request());
    expect(r.binding).toBeNull();expect(r.reason).toBe("invalid");
    expect(await resolver.feedback({ candidateId: r.learningCandidateId!, actorId: "actor-a", requestId: "request-1", confirmedIntent: intent, evidenceId: "truthy-is-not-confirmed", kind: "intent-confirmed" })).toBe(false);
  });
  it("retains a raw proposal when authority denies execution", async () => {
    const s = setup({ authority: false });const r = await s.resolver.resolve(request());
    expect(r.reason).toBe("denied");expect(r.rawBinding?.actionId).toBe("new-spell");expect(r.binding).toBeNull();
  });
  it("never treats unknown requested conditions as false or drops them", async () => {
    const s = setup({ intent: { ...intent, conditions: [{ key: "weather.raining", equals: true }] } });const r = await s.resolver.resolve(request());
    expect(r.reason).toBe("unknown");expect(r.binding).toBeNull();expect(r.intent?.conditions).toHaveLength(1);
  });
  it("does not treat a nearer target's missing filter fact as a known non-match", async () => {
    const s = setup();const q = request();const result = await s.resolver.resolve({ ...q, context: { ...q.context!, targets: [{ id: "uncertain", name: "Unknown", position: [.1, 0, 0], facts: {} }, ...q.context!.targets] } });
    expect(result.reason).toBe("unknown");expect(result.rawBinding).toBeNull();
    const distant = await s.resolver.resolve({ ...q, context: { ...q.context!, targets: [...q.context!.targets, { id: "distant-unknown", name: "Unknown", position: [100, 0, 0], facts: {} }] } });
    expect(distant.rawBinding?.targetId).toBe("near");
  });
  it("verifies and applies the same immutable feedback snapshot", async () => {
    const c = createSemanticCatalogue([action()], { revision: "feedback-snapshot" });let release!: () => void;let entered!: () => void;
    const inside = new Promise<void>(resolve => { entered = resolve; });const held = new Promise<void>(resolve => { release = resolve; });
    const resolver = createSemanticResolver({ pipelineRevision: "pipeline-1", catalogue: () => c, flags: () => ({ "harmony.actor.services.enabled": true }), model: { revision: "model-1", interpret: async () => ({ intent, modelRevision: "model-1", backbonePasses: 1 }) }, confidence: fit(), authority: () => true, verifyFeedback: async f => { expect(f.kind).toBe("intent-rejected");entered();await held;return true; } });
    const r = await resolver.resolve(request());const event = { candidateId: r.learningCandidateId!, actorId: "actor-a", requestId: "request-1", confirmedIntent: intent, evidenceId: "verified-rejection", kind: "intent-rejected" as "intent-rejected" | "intent-corrected" };
    const pending = resolver.feedback(event);await inside;event.kind = "intent-corrected";release();expect(await pending).toBe(false);
    expect((await resolver.resolve(request())).route).toBe("model");
  });
  it("does not choose an arbitrary target in a spatial tie", async () => {
    const s = setup();const base = request();const q: SemanticRequest = { ...base, context: { ...base.context!, targets: [{ id: "a", name: "A", position: [1, 0, 0], facts: { affiliation: "enemy" } }, { id: "b", name: "B", position: [-1, 0, 0], facts: { affiliation: "enemy" } }] } };
    expect((await s.resolver.resolve(q)).reason).toBe("ambiguous");
  });
  it("bounds an uncooperative model call without retry or late admission", async () => {
    const s = setup({ delay: 80 });const q = request();q.policy.budget = { maxLatencyMs: 20 };
    const r = await s.resolver.resolve(q);expect(r.reason).toBe("timeout");expect(r.binding).toBeNull();expect(s.calls()).toBe(1);
  });
  it("refuses to lower the per-proposal confidence threshold or extend the deadline", async () => {
    const s = setup();const q = request();q.policy.budget = { maxLatencyMs: 251 };
    await expect(s.resolver.resolve(q)).rejects.toThrow();q.policy.budget = { minimumConfidence: .89 };await expect(s.resolver.resolve(q)).rejects.toThrow();
  });
});
describe("independent confidence", () => {
  it("can admit a calibrated clarification that explicitly records missing meaning", async () => {
    const unclear: SemanticIntent = { schema: SEMANTIC_INTENT_SCHEMA, mode: "clarify", desired: [], forbidden: [], conditions: [], target: null, unresolved: ["missing-effect"] };
    const clarifyBinding = { kind: "clarify" as const, actionId: null, targetId: null };
    const samples = Array.from({ length: 40 }, (_, i) => ({ source: "independent-calibration" as const, partition: "calibration" as const, independenceId: `clarify-${i}`, expected: unclear, predicted: unclear, expectedBinding: clarifyBinding, predictedBinding: clarifyBinding }));
    const calibration = fitSemanticConfidence(samples, { modelRevision: "model-1", pipelineRevision: "pipeline-1", schema: SEMANTIC_INTENT_SCHEMA, firstRawPassed: true, firstRawReceipt: "receipt" });
    const r = await setup({ intent: unclear, confidence: calibration }).resolver.resolve(request("Do something somehow"));
    expect(r.binding).toEqual(clarifyBinding);expect(r.intent?.unresolved).toEqual(["missing-effect"]);
  });
  it("does not count a correct interpretation with the wrong action or target as correct", () => {
    const samples = Array.from({ length: 40 }, (_, i) => ({ source: "independent-calibration" as const, partition: "calibration" as const, independenceId: `wrong-target-${i}`, expected: intent, predicted: intent, expectedBinding: binding, predictedBinding: { ...binding, targetId: "far" } }));
    const calibration = fitSemanticConfidence(samples, { modelRevision: "model-1", pipelineRevision: "pipeline-1", schema: SEMANTIC_INTENT_SCHEMA, firstRawPassed: true, firstRawReceipt: "receipt" });
    expect(semanticConfidence(calibration, intent, binding, "model-1")).toBe(0);
  });

  it("requires35 flawless independent observations for90% Wilson confidence", () => {
    expect(semanticConfidence(fit(), intent, binding, "model-1")).toBeGreaterThanOrEqual(.9);
    const samples = Array.from({ length: 34 }, (_, i) => ({ source: "independent-calibration" as const, partition: "calibration" as const, independenceId: `g-${i}`, expected: intent, predicted: intent, expectedBinding: binding, predictedBinding: binding }));
    const small = fitSemanticConfidence(samples, { modelRevision: "model-1", pipelineRevision: "pipeline-1", schema: SEMANTIC_INTENT_SCHEMA, firstRawPassed: true, firstRawReceipt: "receipt" });
    expect(semanticConfidence(small, intent, binding, "model-1")).toBeLessThan(.9);
    expect(() => fitSemanticConfidence([...samples, samples[0]], { modelRevision: "model-1", pipelineRevision: "pipeline-1", schema: SEMANTIC_INTENT_SCHEMA, firstRawPassed: true, firstRawReceipt: "receipt" })).toThrow();
  });
  it("calibrates explicit waits separately and rejects incomplete binding receipts", async () => {
    const wait: SemanticIntent = { schema: SEMANTIC_INTENT_SCHEMA, mode: "wait", desired: [], forbidden: [], conditions: [], target: null, unresolved: [] };
    const waitBinding = { kind: "wait" as const, actionId: null, targetId: null };
    const samples = Array.from({ length: 40 }, (_, i) => ({ source: "independent-calibration" as const, partition: "calibration" as const, independenceId: `wait-${i}`, expected: wait, predicted: wait, expectedBinding: waitBinding, predictedBinding: waitBinding }));
    const identity = { modelRevision: "model-1", pipelineRevision: "pipeline-1", schema: SEMANTIC_INTENT_SCHEMA, firstRawPassed: true as const, firstRawReceipt: "receipt" };
    const calibration = fitSemanticConfidence(samples, identity);
    expect((await setup({ intent: wait, confidence: calibration }).resolver.resolve(request("Wait here"))).binding).toEqual(waitBinding);
    expect(() => fitSemanticConfidence([{ ...samples[0], predictedBinding: { ...waitBinding, actionId: "invalid" } } as never], identity)).toThrow();
    expect(() => fitSemanticConfidence([{ ...samples[0], predictedBinding: undefined } as never], identity)).toThrow();
  });
  it("never borrows model confidence for learned resolver entries", () => {
    const samples = Array.from({ length: 40 }, (_, i) => ({ source: "independent-calibration" as const, partition: "calibration" as const, independenceId: `only-model-${i}`, expected: intent, predicted: intent, expectedBinding: binding, predictedBinding: binding }));
    const modelOnly = fitSemanticConfidence(samples, { modelRevision: "model-1", pipelineRevision: "pipeline-1", schema: SEMANTIC_INTENT_SCHEMA, firstRawPassed: true, firstRawReceipt: "receipt" });
    expect(semanticConfidence(modelOnly, intent, binding, "model-1", "learned")).toBe(0);
    expect(() => semanticConfidence(modelOnly, intent, binding, "changed-model")).toThrow();
    expect(() => semanticConfidence(modelOnly, intent, binding, "model-1", "model", "changed-pipeline")).toThrow();
  });
  it("refuses failed first receipts, mirrors and tampered confidence counts", () => {
    const identity = { modelRevision: "model-1", pipelineRevision: "pipeline-1", schema: SEMANTIC_INTENT_SCHEMA, firstRawPassed: true as const, firstRawReceipt: "receipt" };
    expect(() => fitSemanticConfidence([], { ...identity, firstRawPassed: false as unknown as true })).toThrow();
    expect(() => fitSemanticConfidence([{ source: "independent-calibration", partition: "calibration", independenceId: "mirror", expected: intent, predicted: intent, expectedBinding: binding, predictedBinding: binding, permutationOf: "other" } as never], identity)).toThrow();
    const broken = structuredClone(fit());Object.defineProperty(Object.values(broken.buckets)[0], "confidence", { value: 1 });
    expect(() => semanticConfidence(broken, intent, binding, "model-1")).toThrow();
    const empty = fitSemanticConfidence([{ source: "independent-calibration", partition: "calibration", independenceId: "no-raw", expected: intent, predicted: null, expectedBinding: binding, predictedBinding: null }], identity);
    expect(semanticConfidence(empty, intent, binding, "model-1")).toBe(0);
  });
});

describe("semantic boundary regressions", () => {
  it("rechecks feedback expiry after host callbacks before promotion", async () => {
    const c = createSemanticCatalogue([action()], { revision: "feedback-commit" });let slowFlag = false;
    const resolver = createSemanticResolver({ pipelineRevision: "pipeline-1", catalogue: () => c, flags: () => { if (slowFlag) { slowFlag = false;const end = performance.now() + 260;while (performance.now() < end) { /* host callback after verification */ } }return { "harmony.actor.services.enabled": true }; }, model: { revision: "model-1", interpret: async () => ({ intent, modelRevision: "model-1", backbonePasses: 1 }) }, confidence: fit(), authority: () => true, verifyFeedback: () => { slowFlag = true;return true; } });
    const r = await resolver.resolve(request());expect(await resolver.feedback({ candidateId: r.learningCandidateId!, actorId: "actor-a", requestId: "request-1", confirmedIntent: intent, evidenceId: "late-host-check", kind: "intent-confirmed" })).toBe(false);
  });

  it("rechecks rollout after cancellation cleanup before admission", async () => {
    const c = createSemanticCatalogue([action()], { revision: "cleanup-revocation" });let enabled = true;
    const resolver = createSemanticResolver({ pipelineRevision: "pipeline-1", catalogue: () => c, flags: () => ({ "harmony.actor.services.enabled": enabled }), model: { revision: "model-1", interpret: async (_q, signal) => { signal.addEventListener("abort", () => { enabled = false; });return { intent, modelRevision: "model-1", backbonePasses: 1 }; } }, confidence: fit(), authority: () => true, verifyFeedback: () => false });
    const r = await resolver.resolve(request());expect(r.reason).toBe("disabled");expect(r.binding).toBeNull();
  });

  it("includes synchronous model cancellation cleanup before committing admission", async () => {
    const c = createSemanticCatalogue([action()], { revision: "cleanup" });
    const resolver = createSemanticResolver({ pipelineRevision: "pipeline-1", catalogue: () => c, flags: () => ({ "harmony.actor.services.enabled": true }), model: { revision: "model-1", interpret: async (_q, signal) => { signal.addEventListener("abort", () => { const end = performance.now() + 260;while (performance.now() < end) { /* synchronous port cleanup */ } });return { intent, modelRevision: "model-1", backbonePasses: 1 }; } }, confidence: fit(), authority: () => true, verifyFeedback: () => false });
    const r = await resolver.resolve(request());expect(r.reason).toBe("timeout");expect(r.binding).toBeNull();expect(r.elapsedMs).toBeGreaterThanOrEqual(250);
  });
  it("does not promote after synchronous verification exhausts its allowance", async () => {
    const c = createSemanticCatalogue([action()], { revision: "feedback-deadline" });
    const resolver = createSemanticResolver({ pipelineRevision: "pipeline-1", catalogue: () => c, flags: () => ({ "harmony.actor.services.enabled": true }), model: { revision: "model-1", interpret: async () => ({ intent, modelRevision: "model-1", backbonePasses: 1 }) }, confidence: fit(), authority: () => true, verifyFeedback: () => { const end = performance.now() + 260;while (performance.now() < end) { /* synchronous verifier */ }return true; } });
    const r = await resolver.resolve(request());expect(await resolver.feedback({ candidateId: r.learningCandidateId!, actorId: "actor-a", requestId: "request-1", confirmedIntent: intent, evidenceId: "late", kind: "intent-confirmed" })).toBe(false);
    expect((await resolver.resolve(request())).route).toBe("model");
  });

  it("uses the frozen raw interpretation even if the provider's original reply is mutated", async () => {
    const wait: SemanticIntent = { schema: SEMANTIC_INTENT_SCHEMA, mode: "wait", desired: [], forbidden: [], conditions: [], target: null, unresolved: [] };
    const response = { intent: wait, modelRevision: "model-1", backbonePasses: 1 as const };
    const c = createSemanticCatalogue([action()], { revision: "evidence" });
    const resolver = createSemanticResolver({ pipelineRevision: "pipeline-1", catalogue: () => c, flags: () => ({ "harmony.actor.services.enabled": true }), model: { revision: "model-1", interpret: async () => response }, confidence: fit(), authority: () => true, verifyFeedback: () => false, onRaw: event => { if (event.stage === "interpretation") response.intent = intent; } });
    const r = await resolver.resolve(request());expect(r.intent).toEqual(wait);expect(r.rawInterpretation?.intent).toEqual(wait);expect(r.rawBinding?.kind).toBe("wait");
  });
  it("retains snapshot actor/request identity when the caller changes the original input", async () => {
    const c = createSemanticCatalogue([action()], { revision: "identity" });const q = request();
    const resolver = createSemanticResolver({ pipelineRevision: "pipeline-1", catalogue: () => c, flags: () => ({ "harmony.actor.services.enabled": true }), model: { revision: "model-1", interpret: async () => ({ intent, modelRevision: "model-1", backbonePasses: 1 }) }, confidence: fit(), authority: () => { q.requestId = "other-request";q.actor.actorId = "other-actor";return true; }, verifyFeedback: () => false });
    const r = await resolver.resolve(q);expect(r.actorId).toBe("actor-a");expect(r.requestId).toBe("request-1");
  });
  it("never starts the model when catalogue acquisition has exhausted the allowance", async () => {
    let calls = 0;const c = createSemanticCatalogue([action()], { revision: "slow-acquisition" });const q = request();q.policy.budget = { maxLatencyMs: 5 };
    const resolver = createSemanticResolver({ pipelineRevision: "pipeline-1", catalogue: () => { const end = performance.now() + 15;while (performance.now() < end) { /* simulate synchronous host work */ }return c; }, flags: () => ({ "harmony.actor.services.enabled": true }), model: { revision: "model-1", interpret: async () => { calls++;return { intent, modelRevision: "model-1", backbonePasses: 1 }; } }, authority: () => true, verifyFeedback: () => false });
    const r = await resolver.resolve(q);expect(r.reason).toBe("timeout");expect(calls).toBe(0);expect(r.modelCalls).toBe(0);
  });

  it("does not ground a short action name inside a different action name", async () => {
    const s = setup({ intent: { ...intent, desired: [], reference: { kind: "name", value: "Fire" } } });
    expect((await s.resolver.resolve(request("Cast Fireball on Mira"))).reason).toBe("invalid");
  });
  it("invalidates learned interpretations when meaning-bearing actor facts change", async () => {
    const s = setup();const r = await s.resolver.resolve(request());
    expect(await s.resolver.feedback({ candidateId: r.learningCandidateId!, actorId: "actor-a", requestId: "request-1", confirmedIntent: intent, evidenceId: "verified-player-intent", kind: "intent-confirmed" })).toBe(true);
    const q = request();const next = await s.resolver.resolve({ ...q, context: { ...q.context!, facts: { "last-spell.resource": "charge" } } });
    expect(next.route).toBe("model");expect(s.calls()).toBe(2);
  });

  it("missing calibration retains raw model/authority evidence without admitting", async () => {
    let authorityCalls = 0;
    const c = createSemanticCatalogue([action()], { revision: "raw" });
    const resolver = createSemanticResolver({ pipelineRevision: "pipeline-1", catalogue: () => c, flags: () => ({ "harmony.actor.services.enabled": true }), model: { revision: "model-1", interpret: async () => ({ intent, modelRevision: "model-1", backbonePasses: 1 }) }, authority: () => { authorityCalls++;return true; }, verifyFeedback: () => false });
    const r = await resolver.resolve(request());expect(r.reason).toBe("uncalibrated");expect(r.confidence).toBe(0);expect(r.binding).toBeNull();expect(r.rawBinding?.actionId).toBe("new-spell");expect(r.authority).toBe(true);expect(authorityCalls).toBe(1);
  });
  it("catalogue replacement during authority cannot admit a stale proposal", async () => {
    let current = createSemanticCatalogue([action()], { revision: "a" });
    const resolver = createSemanticResolver({ pipelineRevision: "pipeline-1", catalogue: () => current, flags: () => ({ "harmony.actor.services.enabled": true }), model: { revision: "model-1", interpret: async () => ({ intent, modelRevision: "model-1", backbonePasses: 1 }) }, confidence: fit(), authority: () => { current = createSemanticCatalogue([action("changed")], { revision: "b" });return true; }, verifyFeedback: () => false });
    const r = await resolver.resolve(request());expect(r.reason).toBe("stale");expect(r.binding).toBeNull();expect(r.rawBinding?.actionId).toBe("new-spell");
  });
  it("named, reference and axis selectors use current character-visible targets", async () => {
    for (const target of [{ kind: "name", value: "Mira" }, { kind: "reference", value: "selected" }, { kind: "axis", axis: 0, direction: "max", where: { affiliation: "enemy" } }] as const) {
      const s = setup({ intent: { ...intent, target } });const q = request();const r = await s.resolver.resolve({ ...q, context: { ...q.context!, references: { selected: "near" } } });
      expect(r.rawBinding?.targetId).toBe(target.kind === "axis" ? "far" : "near");
    }
  });
  it("duplicate semantic effects remain ambiguous across the complete catalogue", async () => {
    const c = createSemanticCatalogue([action("one"), action("two")], { revision: "ambiguous" });
    const resolver = createSemanticResolver({ pipelineRevision: "pipeline-1", catalogue: () => c, flags: () => ({ "harmony.actor.services.enabled": true }), model: { revision: "model-1", interpret: async () => ({ intent, modelRevision: "model-1", backbonePasses: 1 }) }, confidence: fit(), authority: () => true, verifyFeedback: () => false });
    expect((await resolver.resolve(request())).reason).toBe("ambiguous");
  });
  it("known forbidden effects reject a candidate without treating unknowns as safe", () => {
    const c = createSemanticCatalogue([{ ...action(), effects: [fact, { operation: "freeze" }] }], { revision: "collateral" });
    expect(c.match({ ...intent, forbidden: [{ operation: "freeze" }] }).matches).toHaveLength(0);
  });
  it("name and phrase collisions are retained instead of choosing the first registration", () => {
    const c = createSemanticCatalogue([{ ...action("one"), name: "Shared", phrases: ["my phrase"] }, { ...action("two"), name: "Shared", phrases: ["my phrase"] }], { revision: "aliases" });
    for (const reference of [{ kind: "name", value: "Shared" }, { kind: "phrase", value: "my phrase" }] as const) expect(c.match({ ...intent, desired: [], reference }).matches).toHaveLength(2);
    expect(c.match({ ...intent, desired: [], reference: { kind: "name", value: "not-known" } }).matches).toHaveLength(0);
    expect(c.match({ ...intent, unresolved: ["missing condition"] }).matches).toHaveLength(0);
    expect(() => c.match(intent, () => { throw Error("budget exhausted"); })).toThrow("budget exhausted");
  });
  it("positive false conditions and unresolved semantic fields cannot execute", async () => {
    const s = setup({ intent: { ...intent, conditions: [{ key: "weather.raining", equals: true }] } });const q = request();
    expect((await s.resolver.resolve({ ...q, context: { ...q.context!, facts: { "weather.raining": false } } })).reason).toBe("denied");
    const incomplete = setup({ intent: { ...intent, unresolved: ["unconfirmed earlier action"] } });expect((await incomplete.resolver.resolve(request())).reason).toBe("unknown");
  });
  it("frozen first-pass mode cannot promote feedback", async () => {
    const c = createSemanticCatalogue([action()], { revision: "no-learning" });
    const resolver = createSemanticResolver({ pipelineRevision: "pipeline-1", catalogue: () => c, flags: () => ({ "harmony.actor.services.enabled": true }), model: { revision: "model-1", interpret: async () => ({ intent, modelRevision: "model-1", backbonePasses: 1 }) }, confidence: fit(), authority: () => true, verifyFeedback: () => true, learningMode: "off" });
    const r = await resolver.resolve(request());expect(await resolver.feedback({ candidateId: r.learningCandidateId!, actorId: "actor-a", requestId: "request-1", confirmedIntent: intent, evidenceId: "receipt", kind: "intent-confirmed" })).toBe(false);
  });
  it("unverified, malformed, wrong-request and rejected feedback cannot silently promote", async () => {
    const s = setup();const r = await s.resolver.resolve(request());
    const f = { candidateId: r.learningCandidateId!, actorId: "actor-a", requestId: "request-1", confirmedIntent: intent, evidenceId: "unverified", kind: "intent-confirmed" as const };
    expect(await s.resolver.feedback(f)).toBe(false);expect(await s.resolver.feedback({ ...f, requestId: "other" })).toBe(false);
    expect(await s.resolver.feedback({ ...f, evidenceId: "verified-player-intent", confirmedIntent: {} as SemanticIntent })).toBe(false);
    expect(await s.resolver.feedback({ ...f, evidenceId: "verified-player-intent", kind: "intent-rejected" })).toBe(false);
    expect((await s.resolver.resolve(request())).route).toBe("model");
  });
  it("invalid model schemas retain raw evidence and never become actions", async () => {
    const s = setup({ intent: { ...intent, inventedMeaning: true } as SemanticIntent });const r = await s.resolver.resolve(request());
    expect(r.reason).toBe("invalid");expect(r.rawInterpretation).not.toBeNull();expect(r.rawBinding).toBeNull();
  });
  it.each([
    { ...intent, target: { kind: Object("name"), value: "Mira" } },
    { ...intent, mode: Object("act") },
    { ...intent, reference: { kind: Object("name"), value: "x" } },
    { ...intent, target: { kind: "axis", axis: 0, direction: Object("max"), where: {} } },
    { ...intent, target: { kind: "axis", axis: "0", direction: "min", where: {} } },
    { ...intent, desired: [{ operation: Number.NaN }] },
    { ...intent, conditions: [{ key: "x", equals: null }] },
    { ...intent, target: { kind: "unknown" } },
    { ...intent, mode: "wait" },
    { ...intent, desired: [], target: null },
    { ...intent, reference: { kind: "invented", value: "x" } },
    { ...intent, desired: [JSON.parse('{"__proto__":"unsafe"}')] },
  ])("rejects malformed or semantically contradictory intent %#", bad => { expect(() => validateSemanticIntent(bad)).toThrow(); });
});
