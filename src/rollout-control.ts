/** Pure policy vocabulary shared by contracts without loading provider types. */
export const AI_ROLLOUT_EVALUATORS = [
  "remote-flag-service",
  "host-application",
  "break-glass-env",
] as const;

export type AIRolloutEvaluator = (typeof AI_ROLLOUT_EVALUATORS)[number];

export const AI_ROLLOUT_FALLBACK_MODES = ["fail-closed", "fail-open"] as const;

export type AIRolloutFallbackMode =
  (typeof AI_ROLLOUT_FALLBACK_MODES)[number];

/** A descriptor only; the owning host supplies current authorization. */
export interface AIRolloutControl {
  featureFlag: string;
  evaluator: AIRolloutEvaluator;
  defaultEnabled: boolean;
  fallbackMode: AIRolloutFallbackMode;
}
