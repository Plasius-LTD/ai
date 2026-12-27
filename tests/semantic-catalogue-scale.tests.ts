import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { createHash } from "node:crypto";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { createSemanticCatalogue, type SemanticCatalogue } from "../experiments/semantic-intent/runtime/semantic-catalogue.js";
import { createSemanticResolver } from "../experiments/semantic-intent/runtime/semantic-resolver.js";
import { SEMANTIC_INTENT_ROLLOUT, SEMANTIC_INTENT_SCHEMA, type SemanticActionDefinition, type SemanticIntent, type SemanticRequest, type SemanticTargetSelector } from "../experiments/semantic-intent/runtime/semantic-intent.contract.js";

// Public artificial mechanics: each operator transports a measured resource
// between two different roles, with an explicitly selected delivery form.
// These primitives describe 30K effect recipes, not 30K invented resources.
const OPERATORS = ["transfer", "pulse", "channel", "relay", "draw"] as const;
const RESOURCES = ["heat", "charge", "light", "water", "air", "stone", "sand", "sound", "mist", "sap"] as const;
const ROLES = ["actor", "recipient", "region", "ground", "air"] as const;
const FORMS = ["beam", "arc", "field"] as const;
interface Recipe { operation: string; resource: string; source: string; destination: string; form: string; magnitude: number }
const recipes: Recipe[] = [];
for (const operation of OPERATORS) for (const resource of RESOURCES) for (const source of ROLES) for (const destination of ROLES) {
  if (source === destination) continue;
  for (const form of FORMS) for (let magnitude = 1; magnitude <= 10; magnitude++) recipes.push({ operation, resource, source, destination, form, magnitude });
}
const recipeKey = (r: Recipe) => JSON.stringify([r.operation, r.resource, r.source, r.destination, r.form, r.magnitude]);
const idForOrdinal = (ordinal: number) => `public-recipe-${(ordinal * 7919 + 101) % 30000}`;
const expectedByRecipe = new Map(recipes.map((r, index) => [recipeKey(r), idForOrdinal(index)]));
function classification(index: number): Pick<SemanticActionDefinition, "kind" | "origin"> {
  return index < 10000 ? { kind: "spell", origin: "known" } : index < 15000 ? { kind: "action", origin: "known" }
    : index < 25000 ? { kind: "spell", origin: "dynamic" } : { kind: "action", origin: "dynamic" };
}
function definition(r: Recipe, index: number): SemanticActionDefinition {
  const id = idForOrdinal(index);
  return { id, revision: "public-scale-v1", name: `Recipe ${id}`, description: `${r.operation} ${r.magnitude} measures of ${r.resource} from ${r.source} to ${r.destination} as a ${r.form}.`,
    phrases: [`registered ${id}`], ...classification(index), effects: [{ operation: r.operation, resource: r.resource, source: r.source, destination: r.destination, form: r.form, magnitude: r.magnitude }], effectsComplete: true, preconditions: [] };
}
// Query facts come from the declared recipe, never from a catalogue result or
// the serialized action.effects. Field order intentionally differs.
function query(r: Recipe): SemanticIntent {
  return { schema: SEMANTIC_INTENT_SCHEMA, mode: "act", desired: [{ magnitude: r.magnitude, destination: r.destination, form: r.form, source: r.source, resource: r.resource, operation: r.operation }], forbidden: [], conditions: [], target: { kind: "id", value: "right" }, unresolved: [] };
}
const definitions = recipes.map(definition);
const measurement = { scope: "Deterministic supplied-IR catalogue qualification; not natural-language or semantic-model qualification", catalogueSize: 30000,
  recipeVocabulary: { operations: OPERATORS.length, resources: RESOURCES.length, roles: ROLES.length, directedRolePairs: 20, forms: FORMS.length, magnitudes: 10 },
  population: { knownSpells: 10000, knownActions: 5000, dynamicSpells: 10000, dynamicActions: 5000 },
  suppliedIRQueries: 0, correctIdentity: 0, reversedDirectionQueries: 0, correctReversedIdentity: 0, contrastChecks: 0, syntheticResolverChecks: 0,
  actualNeuralCalls: 0, syntheticModelPortCalls: 0, semanticModelLatencyMs: null, lookupBudgetMs: 250, registrationMs: 0, forwardLookup: {} as object, reverseLookup: {} as object,
  populationAndRecipeIdentityVerified: false, complete: false, sourceStart: {} as Record<string, string>, sourceEnd: {} as Record<string, string> };
const latencies: number[] = [], reverseLatencies: number[] = [];
const hash = (value: string | Buffer) => createHash("sha256").update(value).digest("hex");
const sources = ["experiments/semantic-intent/runtime/semantic-catalogue.ts", "experiments/semantic-intent/runtime/semantic-intent.contract.ts", "experiments/semantic-intent/runtime/semantic-intent.validation.ts", "experiments/semantic-intent/runtime/semantic-resolver.ts", "tests/semantic-catalogue-scale.tests.ts"];
async function sourceHashes() { return Object.fromEntries(await Promise.all(sources.map(async path => [path, hash(await readFile(path))]))); }
function stats(values: number[]) {
  const ordered = [...values].sort((a, b) => a - b);
  return { count: ordered.length, firstQueryMs: values[0] ?? null, p50Ms: ordered[Math.floor((ordered.length - 1) * .5)] ?? null, p95Ms: ordered[Math.floor((ordered.length - 1) * .95)] ?? null, maxMs: ordered.at(-1) ?? null };
}
let catalogue: SemanticCatalogue;
function timedMatch(intent: SemanticIntent, times?: number[]) {
  const start = performance.now();
  const result = catalogue.match(intent, () => { if (performance.now() - start >= 250) throw Error("Catalogue lookup exhausted unchanged 250 ms request allowance"); });
  times?.push(performance.now() - start); return result;
}
describe("public 30,000 compositional effect catalogue", () => {
  beforeAll(async () => { measurement.sourceStart = await sourceHashes(); const start = performance.now(); catalogue = createSemanticCatalogue(definitions, { revision: "public-compositional-scale-v1" }); measurement.registrationMs = performance.now() - start; });
  afterAll(async () => {
    measurement.forwardLookup = stats(latencies); measurement.reverseLookup = stats(reverseLatencies); measurement.sourceEnd = await sourceHashes();
    measurement.complete = measurement.populationAndRecipeIdentityVerified && measurement.correctIdentity === 30000 && measurement.correctReversedIdentity === 30000 && measurement.contrastChecks === 24 && measurement.syntheticResolverChecks === 10 && JSON.stringify(measurement.sourceStart) === JSON.stringify(measurement.sourceEnd);
    const folder = "output/semantic-catalogue-scale"; await mkdir(folder, { recursive: true });
    const path = `${folder}/measurement-${new Date().toISOString().replace(/[:.]/g, "-")}.json`;
    await writeFile(path, JSON.stringify({ ...measurement, node: process.version, recipeDigest: hash(JSON.stringify(recipes)), sourceUnchanged: JSON.stringify(measurement.sourceStart) === JSON.stringify(measurement.sourceEnd), timingScope: "registration and actual validated lookup only; assertions/fixture generation and synthetic resolver checks excluded; no warmup or model timing" }, null, 2) + "\n", { flag: "wx" });
    console.info(`Public catalogue measurement: ${path}`);
  });
  it("has exactly the four requested populations and 30K distinct semantic recipes", () => {
    expect(recipes).toHaveLength(30000); expect(expectedByRecipe.size).toBe(30000); expect(catalogue.size).toBe(30000);
    const counts = { knownSpells: 0, knownActions: 0, dynamicSpells: 0, dynamicActions: 0 };
    for (const d of definitions) { const key = `${d.origin}${d.kind === "spell" ? "Spells" : "Actions"}` as keyof typeof counts; counts[key]++; }
    expect(counts).toEqual(measurement.population); expect(new Set(definitions.map(d => d.id)).size).toBe(30000);
    expect(new Set(definitions.map(d => d.effects[0].resource)).size).toBe(10);
    measurement.populationAndRecipeIdentityVerified = true;
  });
  it("queries every entry by all semantic fields without an identity/name shortcut", () => {
    for (const [index, r] of recipes.entries()) {
      const result = timedMatch(query(r), latencies); measurement.suppliedIRQueries++;
      expect(result.catalogueSize).toBe(30000); expect(result.unresolved).toEqual([]); expect(result.matches.map(d => d.id)).toEqual([idForOrdinal(index)]);
      expect(result.matches[0].effects[0].source).toBe(r.source); expect(result.matches[0].effects[0].destination).toBe(r.destination); measurement.correctIdentity++;
    }
  }, 120000);
  it("queries every reversed role pair and gets its independently specified rival", () => {
    for (const r of recipes) {
      const reversed = { ...r, source: r.destination, destination: r.source }, expected = expectedByRecipe.get(recipeKey(reversed));
      expect(expected).toBeDefined(); const result = timedMatch(query(reversed), reverseLatencies); measurement.reversedDirectionQueries++;
      expect(result.matches.map(d => d.id)).toEqual([expected]); expect(result.matches[0].effects[0].source).toBe(r.destination); expect(result.matches[0].effects[0].destination).toBe(r.source); measurement.correctReversedIdentity++;
    }
  }, 120000);
  it("keeps complete-catalogue ambiguity, known prohibitions and unknown resources visible", () => {
    for (const index of [0, 9999, 10000, 14999, 15000, 24999, 25000, 29999]) {
      const r = recipes[index], base = query(r); const { magnitude: _magnitude, ...partial } = base.desired[0];
      const expected = Array.from({ length: 10 }, (_, i) => expectedByRecipe.get(recipeKey({ ...r, magnitude: i + 1 }))).sort();
      expect(timedMatch({ ...base, desired: [partial] }).matches.map(d => d.id).sort()).toEqual(expected); measurement.contrastChecks++;
      expect(timedMatch({ ...base, forbidden: [{ resource: r.resource }] }).matches).toHaveLength(0); measurement.contrastChecks++;
      expect(timedMatch({ ...base, desired: [{ ...base.desired[0], resource: "not-in-the-public-world" }] }).matches).toHaveLength(0); measurement.contrastChecks++;
    }
  });
  it("resolves current target geometry from supplied IR without claiming language interpretation", async () => {
    const r = recipes[17491]; let supplied = query(r), testDoubleCalls = 0;
    const resolver = createSemanticResolver({ pipelineRevision: "public-scale-host-v1", catalogue: () => catalogue, flags: () => ({ "harmony.actor.services.enabled": true }), learningMode: "off",
      model: { revision: "explicit-ir-test-double", interpret: async () => { testDoubleCalls++; return { intent: supplied, modelRevision: "explicit-ir-test-double", backbonePasses: 1 }; } }, authority: () => true, verifyFeedback: () => false });
    const request = (): SemanticRequest => ({ requestId: "public-scale-target", createdAt: "2026-12-24T00:00:00Z", taskKind: "ai.intent.resolve", actor: { actorId: "public-actor", actorType: "service" }, input: { text: "Synthetic supplied IR, no language inference" }, rollout: SEMANTIC_INTENT_ROLLOUT, policy: { riskTier: "low", dataClassification: "public", budget: { minimumConfidence: .9, maxLatencyMs: 250 } }, context: {
      knowledgeRevision: "public-knowledge-v1", worldRulesRevision: "public-rules-v1", origin: [0, 0, 0], references: { selected: "left" }, facts: {}, concepts: [], targets: [
        { id: "left", name: "Left", position: [-4, 0, 2], facts: { faction: "enemy" } }, { id: "right", name: "Right", position: [2, 0, 3], facts: { faction: "enemy" } },
        { id: "above", name: "Above", position: [0, 5, 1], facts: { faction: "enemy" } }, { id: "below", name: "Below", position: [0, -5, 1], facts: { faction: "enemy" } }, { id: "friend", name: "Friend", position: [0, 0, .1], facts: { faction: "ally" } }] } });
    const cases: [SemanticTargetSelector, string][] = [[{ kind: "nearest", where: { faction: "enemy" } }, "right"], [{ kind: "axis", axis: 0, direction: "min", where: { faction: "enemy" } }, "left"], [{ kind: "axis", axis: 0, direction: "max", where: { faction: "enemy" } }, "right"], [{ kind: "axis", axis: 1, direction: "max", where: { faction: "enemy" } }, "above"], [{ kind: "axis", axis: 1, direction: "min", where: { faction: "enemy" } }, "below"], [{ kind: "reference", value: "selected" }, "left"], [{ kind: "name", value: "Above" }, "above"]];
    for (const [target, id] of cases) { supplied = { ...query(r), target }; const result = await resolver.resolve(request()); expect(result.rawBinding).toEqual({ kind: "act", actionId: idForOrdinal(17491), targetId: id }); expect(result.reason).toBe("uncalibrated"); expect(result.binding).toBeNull(); measurement.syntheticResolverChecks++; }
    supplied = { ...query(r), target: { kind: "name", value: "Missing" } }; expect((await resolver.resolve(request())).reason).toBe("unknown"); measurement.syntheticResolverChecks++;
    supplied = { ...query(r), target: { kind: "nearest", where: { faction: "enemy" } } }; const tied = request(); tied.context = { ...tied.context!, targets: [{ id: "a", name: "A", position: [-1, 0, 0], facts: { faction: "enemy" } }, { id: "b", name: "B", position: [1, 0, 0], facts: { faction: "enemy" } }] }; expect((await resolver.resolve(tied)).reason).toBe("ambiguous"); measurement.syntheticResolverChecks++;
    supplied = { ...query(r), conditions: [{ key: "unknown-gate", equals: true }] }; expect((await resolver.resolve(request())).reason).toBe("unknown"); measurement.syntheticResolverChecks++;
    expect(testDoubleCalls).toBe(10);
    measurement.syntheticModelPortCalls = testDoubleCalls;
  });
});
