import { resolveAIRolloutDecision, type AIFeatureFlagSnapshot } from "../../../src/agentic-foundation.js";
import type { SemanticCatalogue } from "./semantic-catalogue.js";
import { semanticConfidence, type SemanticConfidenceFit } from "./semantic-confidence.js";
import { SEMANTIC_INTENT_ROLLOUT, type SemanticBinding, type SemanticIntent, type SemanticIntentFeedback, type SemanticInterpretation, type SemanticModelPort, type SemanticRequest, type SemanticResolution, type SemanticScalar, type SemanticTarget } from "./semantic-intent.contract.js";
import { freezeSemantic, semanticCanonical, semanticFact, semanticFactMatches, semanticNormalize, semanticRecord, semanticText, validateSemanticIntent } from "./semantic-intent.validation.js";

export interface SemanticResolverOptions {
  readonly pipelineRevision: string;
  readonly catalogue: (actorId: string) => SemanticCatalogue;
  readonly flags: () => AIFeatureFlagSnapshot;
  readonly model: SemanticModelPort; readonly confidence?: SemanticConfidenceFit;
  readonly authority: (binding: SemanticBinding, request: SemanticRequest, catalogueRevision: string) => boolean | Promise<boolean>;
  readonly verifyFeedback: (feedback: SemanticIntentFeedback, request: SemanticRequest, originalIntent: SemanticIntent) => boolean | Promise<boolean>;
  readonly learningMode?: "off" | "verified"; readonly maxLearningEntries?: number;
  readonly onRaw?: (event: { readonly stage: "interpretation"; readonly raw: SemanticInterpretation } | { readonly stage: "binding"; readonly raw: SemanticBinding }) => void;
}
interface Candidate { id: string; key: string; request: SemanticRequest; intent: SemanticIntent; modelRevision: string; status: "pending" | "promoted" | "conflict" }
function validateRequest(request: SemanticRequest) {
  semanticText(request.requestId);semanticText(request.actor.actorId);semanticText(request.input.text, 8192);
  const c = request.context;if (!c) throw new TypeError("Character-visible context required");
  semanticText(c.knowledgeRevision);semanticText(c.worldRulesRevision);
  const vector = (v: readonly number[]) => { if (!Array.isArray(v) || v.length !== 3 || v.some(n => !Number.isFinite(n))) throw new TypeError("Finite 3D position required"); };
  vector(c.origin);
  if (!Array.isArray(c.targets) || c.targets.length > 10000 || new Set(c.targets.map(t => t.id)).size !== c.targets.length || !Array.isArray(c.concepts) || c.concepts.length > 2048) throw new TypeError("Invalid bounded actor knowledge");
  for (const t of c.targets) { semanticText(t.id);semanticText(t.name);vector(t.position);semanticFact(t.facts, true); }
  semanticRecord(c.references);Object.values(c.references).forEach(id => semanticText(id));
  semanticRecord(c.facts);for (const v of Object.values(c.facts)) if (v !== undefined && !["string", "number", "boolean"].includes(typeof v) || typeof v === "number" && !Number.isFinite(v)) throw new TypeError("Invalid actor fact");
  for (const concept of c.concepts) { semanticText(concept.id);semanticText(concept.definition, 2048); }
  if (JSON.stringify(c).length > 65536) throw new TypeError("Actor context budget exceeded; do not silently truncate");
}
function targetMatches(intent: SemanticIntent, request: SemanticRequest, check: () => void): readonly SemanticTarget[] {
  const c = request.context!, s = intent.target;if (!s) return [];
  if (s.kind === "id" || s.kind === "name" || s.kind === "reference") {
    const value = s.kind === "reference" ? c.references[s.value] : s.value;
    return c.targets.filter(t => { check();return s.kind === "name" ? semanticNormalize(t.name) === semanticNormalize(value) : t.id === value; });
  }
  const candidates = c.targets.filter(t => {
    check();return !Object.entries(s.where).some(([key, value]) => Object.prototype.hasOwnProperty.call(t.facts, key) && t.facts[key] !== value);
  });
  if (!candidates.length) return [];
  const score = (t: SemanticTarget) => s.kind === "nearest" ? t.position.reduce((n, v, i) => n + (v - c.origin[i]) ** 2, 0) : t.position[s.axis] * (s.direction === "max" ? -1 : 1);
  let best = Infinity;const selected: SemanticTarget[] = [];
  for (const t of candidates) { check();const n = score(t);if (n < best) { best = n;selected.length = 0;selected.push(t); } else if (n === best) selected.push(t); }
  return selected.some(t => !semanticFactMatches(s.where, t.facts)) ? [] : selected;
}
function containsReference(text: string, reference: string): boolean {
  const haystack = semanticNormalize(text), needle = semanticNormalize(reference), word = (c: string) => /[\p{L}\p{N}_]/u.test(c);
  for (let index = haystack.indexOf(needle); index >= 0; index = haystack.indexOf(needle, index + 1)) {
    const before = index ? haystack[index - 1] : "", after = haystack[index + needle.length] ?? "";
    if (!(word(before) && word(needle[0])) && !(word(after) && word(needle[needle.length - 1]))) return true;
  }
  return false;
}
function conditionState(conditions: readonly { key: string; equals: SemanticScalar }[], request: SemanticRequest, target?: SemanticTarget): "true" | "false" | "unknown" {
  for (const condition of conditions) {
    const value = condition.key.startsWith("target.") ? target?.facts[condition.key.slice(7)] : request.context!.facts[condition.key];
    if (value === undefined) return "unknown";
    if (value !== condition.equals) return "false";
  }
  return "true";
}
/** Semantics is interpreted before full-catalogue lookup. No request grammar or
 * action shortlist is required for model access; the host never executes. */
export function createSemanticResolver(options: SemanticResolverOptions) {
  semanticText(options.model.revision);semanticText(options.pipelineRevision);const limit = options.maxLearningEntries ?? 10000;
  if (!Number.isSafeInteger(limit) || limit < 1 || limit > 100000) throw new TypeError("Invalid learning bound");
  const modelRevision = options.model.revision, interpret = options.model.interpret, pipelineRevision = options.pipelineRevision;
  const fit = options.confidence ? freezeSemantic(structuredClone(options.confidence)) : undefined;
  const modelCurrent = () => options.model.revision === modelRevision && options.model.interpret === interpret;
  const candidates = new Map<string, Candidate>(), learned = new Map<string, SemanticIntent>(), conflicts = new Map<string, true>();
  const enabled = () => resolveAIRolloutDecision(SEMANTIC_INTENT_ROLLOUT, options.flags()).enabled;
  const scopeKey = (request: SemanticRequest) => semanticCanonical([request.actor.actorId, semanticNormalize(request.input.text), request.context!.knowledgeRevision, request.context!.worldRulesRevision, request.context!.facts, request.context!.concepts, modelRevision]);
  function bound(map: Map<string, unknown>) { if (map.size >= limit) map.delete(map.keys().next().value!); }
  async function resolve(input: SemanticRequest): Promise<SemanticResolution> {
    const start = performance.now(), budget = input.policy.budget?.maxLatencyMs ?? 250, minimum = input.policy.budget?.minimumConfidence ?? .9;
    if (!Number.isFinite(budget) || budget <= 0 || budget > 250 || !Number.isFinite(minimum) || minimum < .9 || minimum > 1) throw new TypeError("Semantic confidence/deadline policy cannot be weakened");
    const controller = new AbortController(), timeout = Symbol("deadline");let timer: ReturnType<typeof setTimeout> | undefined;
    const originalRequestId = input.requestId, originalActorId = input.actor.actorId;
    let request: SemanticRequest | null = null, catalogue: SemanticCatalogue | null = null, route: SemanticResolution["route"] = "disabled", modelCalls = 0, rawInterpretation: SemanticInterpretation | null = null, intent: SemanticIntent | null = null, rawBinding: SemanticBinding | null = null, learningCandidateId: string | null = null, confidence = 0, authority: boolean | null = null;
    const expired = () => performance.now() - start >= budget;
    const check = () => { if (expired()) throw timeout; };
    const finish = (reason: SemanticResolution["reason"]): SemanticResolution => {
      controller.abort();if (timer) clearTimeout(timer);
      const elapsedMs = performance.now() - start, late = elapsedMs >= budget;
      // All nested evidence/intent/binding values have already been deep-frozen.
      return Object.freeze({ requestId: request?.requestId ?? originalRequestId, actorId: request?.actor.actorId ?? originalActorId, catalogueRevision: catalogue?.revision ?? "", route, modelCalls, rawInterpretation, intent, rawBinding, binding: !late && reason === "accepted" ? rawBinding : null, confidence: late ? 0 : confidence, authority, elapsedMs, reason: late ? "timeout" : reason, learningCandidateId });
    };
    const bounded = async <T>(operation: () => T | Promise<T>): Promise<T> => {
      check();const remaining = budget - (performance.now() - start);
      const deadline = new Promise<never>((_, reject) => { timer = setTimeout(() => { controller.abort();reject(timeout); }, remaining); });
      try { return await Promise.race([Promise.resolve().then(() => { check();return operation(); }), deadline]); } finally { if (timer) clearTimeout(timer); }
    };
    try {
      request = freezeSemantic(structuredClone(input));validateRequest(request);check();
      if (!enabled()) return finish("disabled");
      if (!modelCurrent()) return finish("stale");
      catalogue = options.catalogue(request.actor.actorId);const key = scopeKey(request), cached = options.learningMode !== "off" && !conflicts.has(key) ? learned.get(key) : undefined;
      if (cached) { route = "learned";intent = cached; }
      else {
        route = "model";
        const modelRequest = request;
        const reply = await bounded(() => { modelCalls++;return interpret.call(options.model, modelRequest, controller.signal, budget - (performance.now() - start)); });
        rawInterpretation = freezeSemantic(structuredClone(reply));options.onRaw?.({ stage: "interpretation", raw: rawInterpretation });
        check();if (rawInterpretation.modelRevision !== modelRevision || rawInterpretation.backbonePasses !== 1 || !modelCurrent()) return finish("invalid");
        intent = validateSemanticIntent(rawInterpretation.intent);
        learningCandidateId = globalThis.crypto.randomUUID();bound(candidates);
        candidates.set(learningCandidateId, { id: learningCandidateId, key, request, intent, modelRevision: rawInterpretation.modelRevision, status: "pending" });
      }
      check();
      if (intent.mode === "act" && intent.unresolved.length) return finish("unknown");
      if (intent.mode === "wait" || intent.mode === "clarify") rawBinding = { kind: intent.mode, actionId: null, targetId: null };
      else {
        if (intent.reference && !containsReference(request.input.text, intent.reference.value)) return finish("invalid");
        const found = catalogue.match(intent, check);
        if (found.unresolved.length) return finish("unknown");
        if (found.matches.length !== 1) return finish(found.matches.length ? "ambiguous" : "no-match");
        const targets = targetMatches(intent, request, check);
        if (targets.length !== 1) return finish(targets.length ? "ambiguous" : "unknown");
        const state = conditionState([...intent.conditions, ...found.matches[0].preconditions], request, targets[0]);
        if (state !== "true") return finish(state === "unknown" ? "unknown" : "denied");
        rawBinding = { kind: "act", actionId: found.matches[0].id, targetId: targets[0].id };
      }
      rawBinding = freezeSemantic(rawBinding);options.onRaw?.({ stage: "binding", raw: rawBinding });check();
      const authorityBinding = rawBinding, authorityRequest = request, authorityCatalogue = catalogue;
      authority = await bounded(() => options.authority(authorityBinding, authorityRequest, authorityCatalogue.revision));
      if (typeof authority !== "boolean") { authority = null;return finish("invalid"); }
      if (!authority) return finish("denied");
      confidence = fit ? semanticConfidence(fit, intent, rawBinding, modelRevision, route, pipelineRevision) : 0;
      if (confidence < minimum) return finish("uncalibrated");
      controller.abort();if (timer) clearTimeout(timer);
      check();if (!enabled()) return finish("disabled");
      if (!modelCurrent() || options.catalogue(request.actor.actorId) !== catalogue || route === "learned" && (learned.get(key) !== cached || conflicts.has(key))) return finish("stale");
      return finish("accepted");
    } catch (error) { return finish(error === timeout || expired() ? "timeout" : "invalid"); }
    finally { controller.abort();if (timer) clearTimeout(timer); }
  }
  async function feedback(input: SemanticIntentFeedback): Promise<boolean> {
    const started = performance.now(), expired = () => performance.now() - started >= 250;
    let value: SemanticIntentFeedback;
    try { value = freezeSemantic(structuredClone(input)); } catch { return false; }
    if (!enabled() || !modelCurrent() || options.learningMode === "off") return false;
    if (!["intent-confirmed", "intent-corrected", "intent-rejected"].includes(value.kind)) return false;
    const candidate = candidates.get(value.candidateId);
    if (!candidate || (value.kind === "intent-confirmed" && candidate.status !== "pending") || value.actorId !== candidate.request.actor.actorId || value.requestId !== candidate.request.requestId || candidate.modelRevision !== options.model.revision) return false;
    const initialStatus = candidate.status;
    let confirmed: SemanticIntent;try { semanticText(value.evidenceId);confirmed = validateSemanticIntent(value.confirmedIntent); } catch { return false; }
    const signal = new AbortController();let timer: ReturnType<typeof setTimeout> | undefined;
    try {
      if (expired()) return false;
      const deadline = new Promise<false>(resolve => { timer = setTimeout(() => { signal.abort();resolve(false); }, 250 - (performance.now() - started)); });
      const verified = await Promise.race([Promise.resolve().then(() => expired() ? false : options.verifyFeedback(value, candidate.request, candidate.intent)), deadline]);
      if (verified !== true || expired() || signal.signal.aborted || !enabled() || !modelCurrent() || candidate.status !== initialStatus) return false;
      if (expired()) return false;
      if (value.kind === "intent-rejected") { learned.delete(candidate.key);candidate.status = "conflict";bound(conflicts);conflicts.set(candidate.key, true);return false; }
      const previous = value.kind === "intent-corrected" ? undefined : learned.get(candidate.key);
      const conflict = previous && semanticCanonical(previous) !== semanticCanonical(confirmed);
      if (expired()) return false;
      if (conflict) { learned.delete(candidate.key);candidate.status = "conflict";bound(conflicts);conflicts.set(candidate.key, true);return false; }
      if (value.kind === "intent-corrected") { learned.delete(candidate.key);conflicts.delete(candidate.key); }
      if (conflicts.has(candidate.key)) return false;
      bound(learned);learned.set(candidate.key, confirmed);candidate.status = "promoted";return true;
    } catch { return false; } finally { if (timer) clearTimeout(timer); }
  }
  return Object.freeze({ resolve, feedback });
}
