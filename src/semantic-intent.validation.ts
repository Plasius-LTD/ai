import { SEMANTIC_INTENT_SCHEMA, type SemanticActionDefinition, type SemanticCondition, type SemanticFact, type SemanticIntent, type SemanticScalar } from "./semantic-intent.contract.js";

export function freezeSemantic<T>(value: T): T {
  if (value && typeof value === "object") { for (const child of Object.values(value)) freezeSemantic(child); Object.freeze(value); }
  return value;
}
export function semanticText(value: unknown, limit = 256): string {
  if (typeof value !== "string" || !value.trim() || value.length > limit) throw new TypeError("Invalid semantic text");
  return value;
}
export function semanticRecord(value: unknown): asserts value is Record<string, unknown> {
  if (!value || typeof value !== "object" || Array.isArray(value) || ![Object.prototype, null].includes(Object.getPrototypeOf(value))) throw new TypeError("Plain semantic record required");
}
function scalar(value: unknown): value is SemanticScalar { return typeof value === "string" && value.length <= 512 || typeof value === "boolean" || typeof value === "number" && Number.isFinite(value); }
export function semanticFact(value: unknown, allowEmpty = false): asserts value is SemanticFact {
  semanticRecord(value);const keys = Object.keys(value);
  if ((!allowEmpty && !keys.length) || keys.length > 32 || keys.some(key => !key || key.length > 96 || ["__proto__", "prototype", "constructor"].includes(key) || !scalar(value[key]))) throw new TypeError("Invalid semantic fact");
}
function facts(value: unknown): asserts value is readonly SemanticFact[] {
  if (!Array.isArray(value) || value.length > 32) throw new TypeError("Bounded effect list required");
  value.forEach(item => semanticFact(item));
}
function conditions(value: unknown): asserts value is readonly SemanticCondition[] {
  if (!Array.isArray(value) || value.length > 64) throw new TypeError("Bounded conditions required");
  for (const condition of value) { semanticRecord(condition);semanticText(condition.key);if (Object.keys(condition).sort().join() !== "equals,key" || !scalar(condition.equals)) throw new TypeError("Invalid condition"); }
}
export function semanticNormalize(value: string): string { return value.normalize("NFKC").toLocaleLowerCase("en-GB").trim().replace(/\s+/gu, " "); }
export function semanticCanonical(value: unknown): string {
  if (Array.isArray(value)) return `[${value.map(semanticCanonical).join(",")}]`;
  if (value && typeof value === "object") return `{${Object.keys(value).sort().map(key => `${JSON.stringify(key)}:${semanticCanonical((value as Record<string, unknown>)[key])}`).join(",")}}`;
  return JSON.stringify(value);
}
export function semanticFactMatches(required: SemanticFact, actual: SemanticFact): boolean { return Object.entries(required).every(([key, value]) => Object.prototype.hasOwnProperty.call(actual, key) && actual[key] === value); }
export function validateSemanticAction(value: SemanticActionDefinition): SemanticActionDefinition {
  semanticRecord(value);semanticText(value.id);semanticText(value.revision);semanticText(value.name);semanticText(value.description, 4096);
  if (!["spell", "action"].includes(value.kind) || !["known", "dynamic"].includes(value.origin) || typeof value.effectsComplete !== "boolean" || !Array.isArray(value.phrases) || value.phrases.length > 64) throw new TypeError("Invalid action definition");
  value.phrases.forEach(phrase => semanticText(phrase, 1024));facts(value.effects);conditions(value.preconditions);
  return freezeSemantic(structuredClone(value));
}
export function validateSemanticIntent(value: unknown): SemanticIntent {
  semanticRecord(value);
  const allowed = ["schema", "mode", "desired", "forbidden", "conditions", "target", "reference", "unresolved"];
  if (Object.keys(value).some(key => !allowed.includes(key)) || value.schema !== SEMANTIC_INTENT_SCHEMA || (typeof value.mode !== "string" || !["act", "wait", "clarify"].includes(value.mode))) throw new TypeError("Invalid semantic intent schema or fields");
  facts(value.desired);facts(value.forbidden);conditions(value.conditions);
  if (!Array.isArray(value.unresolved) || value.unresolved.length > 64) throw new TypeError("Unresolved intent fields must be explicit");
  value.unresolved.forEach(item => semanticText(item));
  if (value.reference !== undefined) { semanticRecord(value.reference);if ((typeof value.reference.kind !== "string" || !["name", "phrase"].includes(value.reference.kind)) || Object.keys(value.reference).sort().join() !== "kind,value") throw new TypeError("Invalid action reference");semanticText(value.reference.value, 1024); }
  if (value.target !== null) {
    semanticRecord(value.target);const t = value.target;
    if (typeof t.kind === "string" && ["id", "name", "reference"].includes(t.kind)) { if (Object.keys(t).sort().join() !== "kind,value") throw new TypeError("Invalid target reference");semanticText(t.value); }
    else if (t.kind === "nearest" || t.kind === "axis") { semanticFact(t.where, true);const expected = t.kind === "nearest" ? "kind,where" : "axis,direction,kind,where";if (Object.keys(t).sort().join() !== expected || t.kind === "axis" && (typeof t.axis !== "number" || ![0, 1, 2].includes(t.axis) || (typeof t.direction !== "string" || !["min", "max"].includes(t.direction)))) throw new TypeError("Invalid spatial selector"); }
    else throw new TypeError("Unknown target selector");
  }
  if (value.mode === "act" && (!value.target || !value.desired.length && !value.reference) || value.mode !== "act" && (value.target !== null || value.desired.length || value.forbidden.length || value.conditions.length || value.reference !== undefined)) throw new TypeError("Incomplete or contradictory semantic intent");
  return freezeSemantic(structuredClone(value)) as unknown as SemanticIntent;
}
