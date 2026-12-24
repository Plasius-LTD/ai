import {
  SEMANTIC_INTENT_SCHEMA,
  type SemanticBinding,
  type SemanticIntent,
} from "./semantic-intent.contract.js";
import {
  freezeSemantic,
  semanticCanonical,
  semanticText,
  validateSemanticIntent,
} from "./semantic-intent.validation.js";

type ConfidenceRoute = "model" | "learned";
export interface SemanticConfidenceSample {
  readonly source: "independent-calibration";
  readonly partition: "calibration";
  readonly independenceId: string;
  readonly route?: ConfidenceRoute;
  readonly expected: SemanticIntent;
  readonly predicted: SemanticIntent | null;
  readonly expectedBinding: SemanticBinding | null;
  readonly predictedBinding: SemanticBinding | null;
}
export interface SemanticConfidenceIdentity {
  readonly modelRevision: string;
  readonly pipelineRevision: string;
  readonly schema: typeof SEMANTIC_INTENT_SCHEMA;
  readonly firstRawPassed: true;
  readonly firstRawReceipt: string;
}
interface ConfidenceBucket {
  readonly count: number;
  readonly correct: number;
  readonly confidence: number;
}
export interface SemanticConfidenceFit {
  readonly identity: SemanticConfidenceIdentity;
  readonly minimumSamples: 30;
  readonly wilsonLevel: .95;
  readonly buckets: Readonly<Record<string, ConfidenceBucket>>;
}
function key(intent: SemanticIntent, binding: SemanticBinding, route: ConfidenceRoute): string {
  return [route, binding.kind, intent.mode, intent.desired.length,
    intent.forbidden.length, intent.conditions.length, intent.target?.kind ?? "none",
    Boolean(intent.reference), Boolean(intent.unresolved.length)].join(":");
}
function lower(correct: number, count: number): number {
  if (count < 30) return 0;
  const z = 1.959963984540054, p = correct / count, zz = z * z;
  return (p + zz / (2 * count) - z * Math.sqrt(p * (1 - p) / count + zz / (4 * count * count))) / (1 + zz / count);
}
function validateBinding(binding: SemanticBinding | null): SemanticBinding | null {
  if (binding === null) return null;
  if (!binding || !["act", "wait", "clarify"].includes(binding.kind)) {
    throw new TypeError("Complete binding outcome required");
  }
  if (binding.kind === "act") {
    semanticText(binding.actionId);
    semanticText(binding.targetId);
  } else if (binding.actionId !== null || binding.targetId !== null) {
    throw new TypeError("Non-action binding cannot select an action or target");
  }
  return binding;
}
/** Pure statistics. The host independently verifies original receipt and dataset
 * custody before calling this utility; calling it does not register a fit. */
export function fitSemanticConfidence(
  samples: readonly SemanticConfidenceSample[],
  identity: SemanticConfidenceIdentity,
): SemanticConfidenceFit {
  semanticText(identity.modelRevision);
  semanticText(identity.pipelineRevision);
  semanticText(identity.firstRawReceipt, 1024);
  if (identity.schema !== SEMANTIC_INTENT_SCHEMA || identity.firstRawPassed !== true) {
    throw new TypeError("Successful first calibration receipt required");
  }
  const seen = new Set<string>();
  const buckets: Record<string, { count: number; correct: number; confidence: number }> = Object.create(null);
  for (const sample of samples) {
    if (sample.source !== "independent-calibration" || sample.partition !== "calibration" ||
        !sample.independenceId || seen.has(sample.independenceId) ||
        "permutationOf" in sample || "noActOnly" in sample) {
      throw new TypeError("Independent original calibration samples required");
    }
    semanticText(sample.independenceId);
    seen.add(sample.independenceId);
    const expected = validateSemanticIntent(sample.expected);
    const expectedBinding = validateBinding(sample.expectedBinding);
    const predictedBinding = validateBinding(sample.predictedBinding);
    if (!sample.predicted || !predictedBinding) continue;
    const route = sample.route ?? "model";
    if (route !== "model" && route !== "learned") {
      throw new TypeError("Actual selected route required");
    }
    const predicted = validateSemanticIntent(sample.predicted);
    const bucket = buckets[key(predicted, predictedBinding, route)] ??= { count: 0, correct: 0, confidence: 0 };
    bucket.count++;
    bucket.correct += Number(semanticCanonical(predicted) === semanticCanonical(expected) &&
      semanticCanonical(predictedBinding) === semanticCanonical(expectedBinding));
  }
  for (const bucket of Object.values(buckets)) {
    bucket.confidence = lower(bucket.correct, bucket.count);
  }
  return freezeSemantic({ identity: structuredClone(identity), minimumSamples: 30, wilsonLevel: .95, buckets });
}
export function semanticConfidence(
  fit: SemanticConfidenceFit,
  input: SemanticIntent,
  binding: SemanticBinding,
  modelRevision: string,
  route: ConfidenceRoute = "model",
  pipelineRevision = fit.identity.pipelineRevision,
): number {
  if (fit.identity.modelRevision !== modelRevision || !pipelineRevision ||
      fit.identity.pipelineRevision !== pipelineRevision ||
      fit.identity.schema !== SEMANTIC_INTENT_SCHEMA || fit.identity.firstRawPassed !== true ||
      !fit.identity.firstRawReceipt || fit.minimumSamples !== 30 || fit.wilsonLevel !== .95) {
    throw new TypeError("Semantic calibration identity differs");
  }
  const bucket = fit.buckets[key(validateSemanticIntent(input), validateBinding(binding)!, route)];
  if (!bucket) return 0;
  if (!Number.isSafeInteger(bucket.count) || !Number.isSafeInteger(bucket.correct) ||
      bucket.correct < 0 || bucket.correct > bucket.count ||
      bucket.confidence !== lower(bucket.correct, bucket.count)) {
    throw new TypeError("Invalid semantic calibration counts");
  }
  return bucket.confidence;
}
