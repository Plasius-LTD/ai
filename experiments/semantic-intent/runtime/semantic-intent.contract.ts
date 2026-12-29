import type { AIExecutionMetrics, AIRequestEnvelope, AIRolloutControl } from "../../../src/agentic-foundation.js";

export const SEMANTIC_INTENT_SCHEMA = "semantic-intent.v1" as const;
export const SEMANTIC_INTENT_ROLLOUT: AIRolloutControl = Object.freeze({
  featureFlag: "harmony.actor.services.enabled", evaluator: "remote-flag-service",
  defaultEnabled: false, fallbackMode: "fail-closed",
});
export type SemanticScalar = string | number | boolean;
export type SemanticFact = Readonly<Record<string, SemanticScalar>>;
export interface SemanticCondition { readonly key: string; readonly equals: SemanticScalar }
export interface SemanticActionDefinition {
  readonly id: string; readonly revision: string; readonly name: string;
  readonly description: string; readonly phrases: readonly string[];
  readonly kind: "spell" | "action"; readonly origin: "known" | "dynamic";
  readonly effects: readonly SemanticFact[]; readonly effectsComplete: boolean;
  readonly preconditions: readonly SemanticCondition[];
}
export type SemanticTargetSelector =
  | { readonly kind: "name"; readonly value: string }
  | { readonly kind: "id"; readonly value: string }
  | { readonly kind: "reference"; readonly value: string }
  | { readonly kind: "nearest"; readonly where: SemanticFact }
  | { readonly kind: "axis"; readonly axis: 0 | 1 | 2; readonly direction: "min" | "max"; readonly where: SemanticFact };
export interface SemanticIntent {
  readonly schema: typeof SEMANTIC_INTENT_SCHEMA;
  readonly mode: "act" | "wait" | "clarify";
  readonly desired: readonly SemanticFact[]; readonly forbidden: readonly SemanticFact[];
  readonly conditions: readonly SemanticCondition[];
  readonly target: SemanticTargetSelector | null;
  readonly reference?: { readonly kind: "name" | "phrase"; readonly value: string };
  readonly unresolved: readonly string[];
}
export interface SemanticTarget {
  readonly id: string; readonly name: string; readonly position: readonly [number, number, number];
  readonly facts: SemanticFact;
}
export interface SemanticActorContext {
  readonly knowledgeRevision: string; readonly worldRulesRevision: string;
  readonly origin: readonly [number, number, number]; readonly targets: readonly SemanticTarget[];
  readonly references: Readonly<Record<string, string>>;
  readonly facts: Readonly<Record<string, SemanticScalar | undefined>>;
  readonly concepts: readonly { readonly id: string; readonly definition: string }[];
}
export type SemanticRequest = AIRequestEnvelope<{ readonly text: string }, SemanticActorContext>;
export interface SemanticInterpretation {
  readonly intent: unknown; readonly modelRevision: string; readonly backbonePasses: 1;
  readonly metrics?: AIExecutionMetrics;
}
export interface SemanticModelPort {
  readonly revision: string;
  interpret(request: SemanticRequest, signal: AbortSignal, remainingMs: number): Promise<SemanticInterpretation>;
}
export type SemanticBinding = { readonly kind: "act"; readonly actionId: string; readonly targetId: string }
  | { readonly kind: "wait" | "clarify"; readonly actionId: null; readonly targetId: null };
export interface SemanticResolution {
  readonly requestId: string; readonly actorId: string; readonly catalogueRevision: string;
  readonly route: "model" | "learned" | "disabled"; readonly modelCalls: number;
  readonly rawInterpretation: SemanticInterpretation | null; readonly intent: SemanticIntent | null;
  readonly rawBinding: SemanticBinding | null; readonly binding: SemanticBinding | null;
  readonly confidence: number; readonly elapsedMs: number;
  readonly authority: boolean | null;
  readonly reason: "accepted" | "uncalibrated" | "ambiguous" | "no-match" | "unknown" | "denied" | "timeout" | "invalid" | "disabled" | "stale";
  readonly learningCandidateId: string | null;
}
/** The host verifies intent, not merely that an action ran successfully. */
export interface SemanticIntentFeedback {
  readonly candidateId: string; readonly actorId: string; readonly requestId: string;
  readonly confirmedIntent: SemanticIntent; readonly evidenceId: string;
  readonly kind: "intent-confirmed" | "intent-corrected" | "execution-succeeded" | "intent-rejected";
}
