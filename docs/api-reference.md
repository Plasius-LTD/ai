# API Reference

## Evidence origin and corrections

`assessAdaptiveEvidenceAuthority(eventId, events, receipts)` returns the selected
event's `origin` (`independent`, `pending`, `denied`) and finite `reasons`, plus
sorted `authorizedTargetIds`, `pendingTargetIds`, `deniedTargetIds`,
`withdrawnEventIds` and `effectiveEventIds`. Withdrawn IDs include descendants;
origin is measured before withdrawals, so a withdrawn correction retains the
history of its authorized targets. This is a pure view of supplied snapshots,
not authentication or a current admission lease. Hosts supply verified receipts
and relevant history, and resolve issuer-qualified references before calling.
Duplicate bare IDs fail closed rather than choosing a receipt by order.

## Enums

### `AICapability`

Routing capability enum:

- `Chat`
- `Text`
- `Speech`
- `Image`
- `Video`
- `Balance`
- `Model`

## Core Interfaces

### `AIPlatform`

Contract for runtime adapters:

- `chatWithAI(userId, input, context, model)`
- `synthesizeSpeech(userId, input, voice, context, model)`
- `transcribeSpeech(userId, input, context, model)`
- `generateImage(userId, input, context, model)`
- `produceVideo(userId, input, image, context, model)`
- `generateModel(userId, input, context, model)`
- `checkBalance(userId)`
- `currentBalance`

Optional:

- `canHandle(userId, capabilities)`

### `VideoProviderPlatform`

Video-only platform contract used by `createVideoProviderPlatform`:

- `produceVideo(userId, input, image, context, model)`
- `checkBalance(userId)`
- `currentBalance`

### `AIRequestEnvelope<TInput, TContext, TMetadata>`

Canonical request shape for downstream agentic workflows:

- `requestId`
- `createdAt`
- `taskKind`
- `actor`
- `input`
- `context?`
- `metadata?`
- `rollout`
- `policy`

Create envelopes with `createAIRequestEnvelope(...)` to get fail-closed rollout defaults and validated task-kind formatting.

## Completion Models

Base type:

- `Completion`
  - `id`
  - `partitionKey`
  - `type`
  - `model`
  - `durationMs`
  - `createdAt`
  - `usage?`

Specialized variants:

- `ChatCompletion`
- `TextCompletion`
- `ImageCompletion`
- `SpeechCompletion`
- `VideoCompletion`
- `ModelCompletion`
- `BalanceCompletion`

## Agentic Foundation Contracts

### Feature flags and rollout

- `AI_FEATURE_FLAGS`
- `AI_AGENTIC_FOUNDATION_ROLLOUT`
- `VIDEO_PROVIDER_PLATFORM_HARDENING_FEATURE_FLAG`
- `resolveAIRolloutDecision(control, snapshot?)`
- `isAgenticFoundationEnabled(snapshot?)`

Rollout descriptors are public contracts only. Host applications remain the source of truth for remote flag evaluation.

### Task-kind helpers

- `AITaskKind`
- `AITaskKindParts`
- `createAITaskKind(parts)`
- `isAITaskKind(value)`

Task kinds use dot-delimited lowercase segments such as `routing.select` or `game.npc-dialogue.near-cache`.

### Policy, catalog, and metering types

- `AIRequestActor`
- `AIRequestPolicy`
- `AIExecutionBudget`
- `AIProviderDescriptor`
- `AIModelCatalogEntry`
- `AIUsageMetrics`
- `AIPricingRate`
- `AICostEstimate`
- `AICostLineItem`
- `AIConfidenceScore`
- `AIExecutionMetrics`

## Adapter Composition

### `AICapabilityAdapter`

Provider adapter contract with capability declarations and optional operation handlers:

- `id`
- `capabilities`
- `chatWithAI(request)?`
- `synthesizeSpeech(request)?`
- `transcribeSpeech(request)?`
- `generateImage(request)?`
- `produceVideo(request)?`
- `generateModel(request)?`
- `checkBalance(request)?`

### `createAdapterPlatform(userId, props)`

Builds an `AIPlatform` by routing capability calls to registered adapters and injecting developer-supplied API keys from `props.apiKeys`.

### `HttpClientPolicy`

Shared HTTP resilience policy used by built-in adapters:

- `maxAttempts?`
- `timeoutMs?`
- `baseDelayMs?`
- `maxDelayMs?`
- `jitterRatio?`
- `respectRetryAfter?`
- `retryableMethods?`
- `retryableStatusCodes?`

### `createOpenAIAdapter(options?)`

Creates a built-in OpenAI adapter implementing:

- `chatWithAI`
- `synthesizeSpeech`
- `transcribeSpeech`
- `generateImage`
- `generateModel`

`options.httpPolicy` applies retry/timeout behavior to all OpenAI adapter HTTP requests.

### `createOpenAIResponsesClient(options)`

Import from `@plasius/ai/openai-text` for focused server runtime/declarations.
The existing root export remains compatible; the focused entry loads no UI.

Server-only additive protocol; existing capability adapters remain compatible.
Options provide `credentials(): { apiKey, projectId } | undefined`, optional
injected fetch and optional monotonic clock. No credential is serialized by the
client or result. Each method requires the original `deadlineAtMs` and signal.

- `listModels(context)` returns bounded immutable account model identifiers.
- `countInputTokens(request)` counts the same selected model/messages used for
  generation, including role/framing tokens, without output-generation settings.
- `completeText(request)` accepts bounded role-preserving messages and a 1–4096
  output-token ceiling; returns completed text/model/validated actual usage.

Fixed failure reasons never contain upstream errors. `dispatch` distinguishes
`not-started` from `attempted`; attempted requests can be billable on failure.
The host supplies stored rollout, scoped knowledge, reviewed prices/capabilities,
atomic budget reservations and output validation. Availability/model fidelity is
not calibrated semantic confidence or authority. No automatic retry, tool call,
redirect, API persistence, world effect or budget reset is introduced.

### `createGeminiAdapter(options?)`

Creates a built-in Gemini adapter implementing:

- `chatWithAI`
- `generateImage`
- `generateModel`

`options.httpPolicy` applies retry/timeout behavior to all Gemini adapter HTTP requests.

### `createGrokAdapter(options?)`

Creates an xAI Grok adapter (OpenAI-compatible transport) implementing:

- `chatWithAI`
- `generateImage`
- `generateModel`

### `createMetaAIAdapter(options?)`

Creates a Meta AI adapter (Llama-compatible transport) implementing:

- `chatWithAI`
- `generateModel`

### `createPixelverseAdapter(options?)`

Creates a Pixelverse adapter implementing:

- `produceVideo`
- `checkBalance`

### `createVideoProviderPlatform`

Builds a `VideoProviderPlatform` from a `VideoProviderAdapter`.

## Exported Schemas

- `completionSchema`
- `chatCompletionSchema`
- `textCompletionSchema`
- `imageCompletionSchema`
- `speechCompletionSchema`
- `videoCompletionSchema`
- `modelCompletionSchema`
- `balanceCompletionSchema`

## Unpublished semantic research

The semantic prototype lives only under experiments/semantic-intent/runtime. It is
not an @plasius/ai export or published runtime. See ADR0014 and the research design;
actual downstream actor orchestration and real-model qualification remain open.
