import type { SemanticActionDefinition, SemanticFact, SemanticIntent } from "./semantic-intent.contract.js";
import { freezeSemantic, semanticCanonical, semanticFactMatches, semanticNormalize, semanticText, validateSemanticAction, validateSemanticIntent } from "./semantic-intent.validation.js";

export interface SemanticCatalogue {
  readonly revision: string; readonly size: number;
  match(intent: SemanticIntent, checkBudget?: () => void): { readonly matches: readonly SemanticActionDefinition[]; readonly unresolved: readonly string[]; readonly catalogueSize: number };
}
/** Indexing is registration work. Query intersection is complete over all entries;
 * an index is never a top-k retrieval list, and co-occurrence is verified per effect. */
export function createSemanticCatalogue(definitions: readonly SemanticActionDefinition[], options: { revision: string }): SemanticCatalogue {
  semanticText(options.revision);if (!Array.isArray(definitions) || definitions.length > 100000) throw new TypeError("Invalid bounded catalogue");
  const actions = new Map<string, SemanticActionDefinition>(), postings = new Map<string, Set<string>>(), names = new Map<string, Set<string>>(), phrases = new Map<string, Set<string>>();
  function post(map: Map<string, Set<string>>, key: string, id: string) { let set = map.get(key);if (!set) { set = new Set();map.set(key, set); }set.add(id); }
  for (const value of definitions) {
    const action = validateSemanticAction(value);if (actions.has(action.id)) throw new TypeError("Duplicate catalogue identity");actions.set(action.id, action);
    post(names, semanticNormalize(action.name), action.id);
    action.phrases.forEach(phrase => post(phrases, semanticNormalize(phrase), action.id));
    for (const effect of action.effects) for (const [key, field] of Object.entries(effect)) post(postings, semanticCanonical([key, field]), action.id);
  }
  const match = (input: SemanticIntent, checkBudget: () => void = () => {}) => {
    const intent = validateSemanticIntent(input);checkBudget();
    if (intent.mode !== "act" || intent.unresolved.length) return freezeSemantic({ matches: [], unresolved: [], catalogueSize: actions.size });
    const sets: ReadonlySet<string>[] = [];
    if (intent.reference) sets.push((intent.reference.kind === "name" ? names : phrases).get(semanticNormalize(intent.reference.value)) ?? new Set());
    for (const effect of intent.desired) for (const [key, value] of Object.entries(effect)) sets.push(postings.get(semanticCanonical([key, value])) ?? new Set());
    const ordered = sets.sort((a, b) => a.size - b.size), first = ordered[0];
    if (!first) return freezeSemantic({ matches: [], unresolved: [], catalogueSize: actions.size });
    const matches: SemanticActionDefinition[] = [], unresolved: string[] = [];
    for (const id of first) {
      checkBudget();if (!ordered.every(set => set.has(id))) continue;
      const action = actions.get(id)!;
      if (!intent.desired.every(fact => action.effects.some(effect => semanticFactMatches(fact, effect)))) continue;
      if (intent.forbidden.some((fact: SemanticFact) => action.effects.some(effect => semanticFactMatches(fact, effect)))) continue;
      if (intent.forbidden.length && !action.effectsComplete) { unresolved.push(id);continue; }
      matches.push(action);
    }
    return freezeSemantic({ matches, unresolved, catalogueSize: actions.size });
  };
  return Object.freeze({ revision: options.revision, size: actions.size, match });
}
