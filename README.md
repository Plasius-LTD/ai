# @plasius/ai

Packed affine projection materialization is a separate unqualified diagnostic
candidate; see [TDR0046](docs/tdrs/tdr-0046-affine-projection-materialization.md).
It retains packed downloads and does not alter the default runtime.

Private device diagnostics include an opt-in, bounded kernel timing collector
for latency investigation. It does not load a model or enable profiling on
import; normal actor inference is unchanged. See
[TDR0044](docs/tdrs/tdr-0044-device-kernel-timing.md) and the
[device guide](experiments/semantic-intent/device/README.md).

An isolated JSEP diagnostic candidate compares the installed alternate WebGPU
build without changing the default native worker. Its runtime assets and static
manifest have separate identities and confer no model qualification (TDR0045).

Portable intent consumers can import pure contracts and helpers from
`@plasius/ai/adaptive-intent` in ESM, CommonJS and strict browser TypeScript. See
[ADR0013](docs/adrs/adr-0013-pure-adaptive-intent-entry.md) and
[TDR0005](docs/tdrs/tdr-0005-pure-intent-entry-qualification.md).
The existing root API remains compatible; host authority, service rollout,
calibrated confidence and full admission deadlines remain required.

```ts
import { parseAdaptiveResolvedPlan, assessAdaptiveFreshness } from "@plasius/ai/adaptive-intent";
import type { AdaptiveResolvedPlan } from "@plasius/ai/adaptive-intent";
```

This entry performs no model calls and does not authenticate evidence, authorize
actions or activate the remote service flag. The package retains its legacy UI
dependencies for existing root consumers; the focused runtime import and its
declarations do not load them.

[![npm version](https://img.shields.io/npm/v/@plasius/ai.svg)](https://www.npmjs.com/package/@plasius/ai)
[![Build Status](https://img.shields.io/github/actions/workflow/status/Plasius-LTD/ai/ci.yml?branch=main&label=build&style=flat)](https://github.com/Plasius-LTD/ai/actions/workflows/ci.yml)
[![coverage](https://img.shields.io/codecov/c/github/Plasius-LTD/ai)](https://codecov.io/gh/Plasius-LTD/ai)
[![License](https://img.shields.io/github/license/Plasius-LTD/ai)](./LICENSE)
[![Code of Conduct](https://img.shields.io/badge/code%20of%20conduct-yes-blue.svg)](./CODE_OF_CONDUCT.md)
[![Security Policy](https://img.shields.io/badge/security%20policy-yes-orange.svg)](./SECURITY.md)
[![Changelog](https://img.shields.io/badge/changelog-md-blue.svg)](./CHANGELOG.md)

AI capability contracts, completion schemas, and agentic foundation contracts for Plasius applications.

## Local on-device Analyst diagnostics

The unpublished [device diagnostic tooling](experiments/semantic-intent/device/README.md)
provides pinned runtime model downloads, a WebGPU worker and opt-in encrypted
request/outcome history. It keeps execution, semantic accuracy, user feedback,
deadline and model qualification separate. It does not activate any actor flag or
change published APIs. The initial F32 browser export was about1.98GB; the INT4 candidate is about321MB and
requires separate numerical, performance and physical-device qualification.

## Scope

This package currently provides:

- capability contracts (`AICapability`, `AIPlatform`)
- agentic foundation contracts for request envelopes, task kinds, rollout metadata, provider/model catalogs, and metering
- adaptive intent contracts and pure validation for canonical names, grounded templates, field evidence, spatial/ordered bindings and admission freshness
- completion model interfaces (`ChatCompletion`, `ImageCompletion`, `ModelCompletion`, etc.)
- schema definitions for completion entities
- adapter contracts/factories for multi-provider routing with developer-supplied API keys
- a bounded server-only OpenAI Responses text client with project binding,
  exact input-token counting and account model discovery

Provider wiring and runtime adapters are documented in [`docs/providers.md`](./docs/providers.md).

Import `createOpenAIResponsesClient` from `@plasius/ai/openai-text` for focused
server runtime and declarations without the legacy UI/React barrel. Existing
root imports remain compatible. The factory accepts `{ credentials, fetchFn?, now? }`
and exposes
`countInputTokens`, `completeText` and `listModels`. Resolve credentials from the
server environment, never a browser bundle. Every call carries the original
monotonic `deadlineAtMs` and `AbortSignal`; text calls also carry a selected
`model`, role-preserving `messages` and `maximumOutputTokens` (1–4096).
The client caps input at 96 KiB/64 messages, response bodies at 1 MiB and accepted
text at 12,000 characters. It disables redirects, retries, tools and API storage.
The requested remaining allowance cannot exceed the 120-second transport ceiling.

Model/voice choices, usage rules, catalogue, spending allowance and credentials
are site specialities and stay in private server/operator configuration. This
package supplies transport mechanics and has no application routing defaults or
automatic environment loader. The host chooses a suitable model using reviewed pricing/capability metadata and
account availability. Count the exact immutable input, reserve maximum priced
input/output cost in the shared project/month budget, then invoke generation.
Successful responses include actual token usage. `dispatch: "attempted"` may be
billable even on failure: timeout or cancellation is not proof of no charge.
Host rollout, character knowledge, output checks and budget admission remain
mandatory. The client does not activate actor services or infer action confidence
from model choice. See [ADR0011](docs/adrs/adr-0011-bounded-openai-text-and-model-discovery.md).

## Install

```bash
npm install @plasius/ai
```

## Module formats

This package publishes dual ESM and CJS artifacts.
When CJS output is emitted under `dist-cjs/*.js` with `type: module`, `dist-cjs/package.json` is generated with `{ "type": "commonjs" }` to ensure Node `require(...)` compatibility.


## Usage

```ts
import {
  AICapability,
  type AIPlatform,
  completionSchema,
  chatCompletionSchema,
} from "@plasius/ai";

const capabilities = [AICapability.Chat, AICapability.Image];
void capabilities;
void completionSchema;
void chatCompletionSchema;

// Host apps provide the concrete runtime implementation.
const platform: AIPlatform = {
  chatWithAI: async () => ({
    id: crypto.randomUUID(),
    partitionKey: "user-1",
    type: "chat",
    model: "gpt-4.1-mini",
    durationMs: 42,
    createdAt: new Date().toISOString(),
    message: "Hello world",
    outputUser: "assistant",
  }),
  synthesizeSpeech: async () => {
    throw new Error("Not implemented");
  },
  transcribeSpeech: async () => {
    throw new Error("Not implemented");
  },
  generateImage: async () => {
    throw new Error("Not implemented");
  },
  produceVideo: async () => {
    throw new Error("Not implemented");
  },
  generateModel: async () => {
    throw new Error("Not implemented");
  },
  checkBalance: async () => ({
    id: crypto.randomUUID(),
    partitionKey: "user-1",
    type: "balance",
    model: "",
    durationMs: 0,
    createdAt: new Date().toISOString(),
    balance: 0,
  }),
  currentBalance: 0,
};

void platform;
```

## API Surface

- `AICapability`: enum describing logical capability routing.
- `AIPlatform`: interface your runtime adapter must implement.
- Agentic foundation contracts and helpers:
  - `AI_FEATURE_FLAGS`
  - `AI_AGENTIC_FOUNDATION_ROLLOUT`
  - `createAITaskKind`
  - `createAIRequestEnvelope`
  - `resolveAIRolloutDecision`
  - `AIProviderDescriptor`
  - `AIModelCatalogEntry`
  - `AIUsageMetrics`
  - `AICostEstimate`
  - `AIConfidenceScore`
- Generic multi-capability adapter contracts and helpers:
  - `AICapabilityAdapter`
  - `AdapterPlatformProps`
  - `HttpClientPolicy`
  - `createAdapterPlatform`
  - `createOpenAIAdapter`
  - `createGeminiAdapter`
  - `createGrokAdapter`
  - `createMetaAIAdapter`
  - `createPixelverseAdapter`
- Generic video-provider adapter contracts and helpers:
  - `VideoProviderAdapter`
  - `VideoGenerationRequest`
  - `createHttpVideoProviderAdapter`
  - `VideoProviderPlatform`
  - `createVideoProviderPlatform`
    - Contract key: `platform.repo-hardening-sweep.enabled`
- Pixelverse component translation helpers:
  - `pixelverseEnGbTranslations`
  - `pixelverseTranslationKeys`
  - `translatePixelverseText`
- `Completion` + typed completion variants:
  - `ChatCompletion`
  - `TextCompletion`
  - `ImageCompletion`
  - `SpeechCompletion`
  - `VideoCompletion`
  - `ModelCompletion`
  - `BalanceCompletion`
- Schemas:
  - `completionSchema`
  - `chatCompletionSchema`
  - `textCompletionSchema`
  - `imageCompletionSchema`
  - `speechCompletionSchema`
  - `videoCompletionSchema`
  - `modelCompletionSchema`
  - `balanceCompletionSchema`

Completion schemas validate persisted records, including the internal `partitionKey` used to associate requests with a user or system actor. When returning completion payloads to clients, prefer `completionSchema.serialize(...)` so internal fields stay out of the default response shape.

## Documentation

- Architecture: [`docs/architecture.md`](./docs/architecture.md)
- API reference: [`docs/api-reference.md`](./docs/api-reference.md)
- Provider guidance: [`docs/providers.md`](./docs/providers.md)

## Known Limitations

- The supported package surface is the root module export from `src/index.ts`; internal `src/**` files remain implementation details unless they are explicitly re-exported.
- Provider-specific runtime adapters are still under stabilization and should be wrapped by host applications.
- The package focuses on contracts/schemas first; runtime behavior is expected to be composed by consumers or downstream `@plasius/ai-*` packages.

### Multi-Capability Adapter Composition

```ts
import {
  AICapability,
  createAdapterPlatform,
  createGeminiAdapter,
  createGrokAdapter,
  createMetaAIAdapter,
  createOpenAIAdapter,
  createPixelverseAdapter,
} from "@plasius/ai";

const openAIAdapter = createOpenAIAdapter({
  id: "openai",
  httpPolicy: {
    maxAttempts: 3,
    timeoutMs: 30000,
    baseDelayMs: 250,
    maxDelayMs: 4000,
    jitterRatio: 0.2,
  },
  defaultModels: {
    chat: "gpt-4.1-mini",
    speech: "gpt-4o-mini-tts",
    transcription: "gpt-4o-mini-transcribe",
    image: "gpt-image-1",
    model: "gpt-4.1-mini",
  },
});

const geminiAdapter = createGeminiAdapter({
  id: "gemini",
  httpPolicy: {
    maxAttempts: 3,
    timeoutMs: 30000,
  },
  defaultModels: {
    chat: "gemini-2.0-flash",
    image: "imagen-3.0-generate-002",
    model: "gemini-2.0-flash",
  },
});

const grokAdapter = createGrokAdapter();
const metaAdapter = createMetaAIAdapter();
const pixelverseAdapter = createPixelverseAdapter();

const platform = await createAdapterPlatform("user-1", {
  adapters: [openAIAdapter, geminiAdapter, grokAdapter, metaAdapter, pixelverseAdapter],
  apiKeys: {
    openai: process.env.OPENAI_API_KEY ?? "",
    gemini: process.env.GEMINI_API_KEY ?? "",
    grok: process.env.XAI_API_KEY ?? "",
    "meta-ai": process.env.META_AI_API_KEY ?? "",
    pixelverse: process.env.PIXELVERSE_API_KEY ?? "",
  },
  defaultAdapterByCapability: {
    [AICapability.Chat]: "grok",
    [AICapability.Speech]: "openai",
    [AICapability.Image]: "gemini",
    [AICapability.Model]: "gemini",
    [AICapability.Video]: "pixelverse",
    [AICapability.Balance]: "pixelverse",
  },
});

void platform;
```

### Client-safe completion payloads

```ts
import { completionSchema } from "@plasius/ai";

const persistedCompletion = {
  id: "completion-1",
  type: "chat",
  model: "gpt-4.1-mini",
  durationMs: 42,
  createdAt: new Date().toISOString(),
  partitionKey: "user-1",
};

const publicPayload = completionSchema.serialize(persistedCompletion);
// partitionKey is omitted by default.

void publicPayload;
```

### Agentic foundation contracts

```ts
import {
  AI_FEATURE_FLAGS,
  createAIRequestEnvelope,
  createAITaskKind,
  resolveAIRolloutDecision,
} from "@plasius/ai";

const rollout = resolveAIRolloutDecision(
  {
    featureFlag: AI_FEATURE_FLAGS.agenticFoundation,
    evaluator: "remote-flag-service",
    defaultEnabled: false,
    fallbackMode: "fail-closed",
  },
  {
    [AI_FEATURE_FLAGS.agenticFoundation]: true,
  }
);

const envelope = createAIRequestEnvelope({
  requestId: "req-1",
  taskKind: createAITaskKind({
    domain: "routing",
    action: "select",
  }),
  actor: {
    actorId: "user-1",
    actorType: "user",
  },
  input: {
    prompt: "Choose the cheapest safe model.",
  },
});

void rollout;
void envelope;
```

### Generic Video Adapter Composition

```ts
import {
  createHttpVideoProviderAdapter,
  createVideoProviderPlatform,
} from "@plasius/ai";

const videoAdapter = createHttpVideoProviderAdapter({
  uploadImagePath: "/provider/image/upload",
  generateVideoPath: "/provider/video/generate",
  getVideoResultPath: (videoId) => `/provider/video/result/${videoId}`,
  getBalancePath: "/provider/account/balance",
});

const platform = await createVideoProviderPlatform("user-1", {
  apiKey: process.env.PROVIDER_API_KEY ?? "",
  adapter: videoAdapter,
});

void platform;
```

### Pixelverse UI Translations

Pixelverse editor components keep their display text in the package-owned `en-GB`
dictionary and resolve defaults through `@plasius/translations`. Host
applications can pass a `translate` function to `VideoGenerationEditor` or
`Balance` when they need a different locale while preserving the package
fallbacks.

```tsx
import type { PixelverseTranslate } from "@plasius/ai";

const translate: PixelverseTranslate = (key, args) => i18n.t(key, args);

<VideoGenerationEditor
  apiKey={apiKey}
  adapter={videoAdapter}
  translate={translate}
/>;
```

## Development

```bash
npm install
npm run build
npm test
npm run test:coverage
npm run demo:run
```

## Demo Sanity Check

```bash
npm run demo:run
```

## Publishing

This package is published via GitHub CD only.

1. Bind the npm trusted publisher for `@plasius/ai` to repository
   `Plasius-LTD/ai`, workflow `cd.yml`, and environment `production`.
2. Run `.github/workflows/cd.yml` via **Actions -> CD (Publish to npm) -> Run workflow**.
3. Select the version bump (`patch`, `minor`, `major`, or `none`) and optional pre-release id.

Publication uses Node 24.18.0 LTS and npm OIDC trusted publishing. The publish
job does not configure `NODE_AUTH_TOKEN` or a registry auth line; npm exchanges
the GitHub OIDC identity for a short-lived publish credential. Do not publish
from a local machine or configure a long-lived npm token.

Before publication, CD proves that the prepared commit is still the exact
`origin/main` head and waits for a successful push-triggered `ci.yml` run for
that SHA. The publish job also enforces Node 24 with npm 11.5.1 or newer and
refuses to continue unless GitHub Actions exposes the OIDC request context
required by npm trusted publishing.

## Public Artifact Integrity

CI rejects the administrative contributor-registry path from both the exact Git
index and the npm dry-run inventory without reading its contents. The integrity
gate runs on same-repository pull requests and trusted `main` pushes; fork pull
requests never execute repository code on self-hosted runners. CI runs on the
approved self-hosted runner group; package publication runs only through the
GitHub-hosted `production` CD job.

## Build Outputs

- ESM: `dist/`
- CJS: `dist-cjs/`
- Types: `dist/*.d.ts`

## License

MIT

Adaptive recognition follows [ADR0009](docs/adrs/adr-0009-adaptive-intent-contracts-and-authoritative-evidence.md) and [TDR0003](docs/tdrs/tdr-0003-adaptive-intent-contract-validation.md). These contracts do not authenticate evidence, grant abilities, invoke models or admit gameplay. The separate `harmony.actor.services.enabled` rollout remains default off; independent confidence, accuracy and complete-path deadline gates apply to every live route.

See the [adaptive contract foundation and acceptance matrix](docs/design/adaptive-intent-contracts.md) for the distinction between structural checks, independent evidence and gameplay admission.

`assessAdaptiveEvidenceAuthority(eventId, events, receipts)` assesses a selected
event's receipt-bound origin separately from its current effectiveness. It
supports claim-free corrections, explicit character/experience grants and exact
target binding. Its immutable sorted ID sets describe evidence, never an action
queue. A withdrawn correction does not restore its former targets; later
independent learning needs a new event identity.

The host must authenticate receipts, resolve issuer-qualified references and
supply relevant withdrawal history. Missing information remains pending; known
model/execution provenance and mismatched receipts deny evidence authority.
An exactly bound model diagnostic may itself be withdrawn under an independent
correction's grant without becoming trusted knowledge. This helper adds no
numeric confidence, current action permission, publication or provider call.
See [ADR0010](docs/adrs/adr-0010-evidence-origin-and-withdrawal-assessment.md).

Adaptive identifiers retain their declared 1–256-character boundary and exact
whitespace policy. Correction grants retain 1–128 unique target IDs. Custom
predicates compose with these bounds; a whitespace or uniqueness check must not
replace the length checks.

## Semantic research (repository only)

Model qualification remains blocked. Best completed public-development result:
2,963/3,000 exact,37wrongACT,zero withheld/late/errors. It fixes139original
failures, leaves5 and introduces32new regressions;all60prior regressions are fixed.
All actor flags remain off; independently calibrated90%complete-binding confidence,
the full250ms deadline and all accuracy checks are unchanged.

| Completed control | Exact /3,000 | Wrong ACT | Withheld clear | Other nonexact | Late/errors |
|---|---:|---:|---:|---:|---:|
| Original reference |2,856|144|0|0|0/0|
| Literal mentions,6,000updates |2,903|97|0|0|0/0|
| Field heads,original corpus,3,000updates |2,673|298|29|0|0/0|
| Field heads,retained additive corpus,3,000updates |2,747|224|29|0|0/0|
| Field heads,retained additive corpus,4,500updates |2,294|683|23|0|0/0|
| Field heads,retained additive corpus,6,000updates |2,770|195|35|0|0/0|
| Retained additive + literal mentions,3,000updates |2,821|154|0|25|0/0|
| Retained additive + literal mentions,4,500updates |2,902|96|2|0|0/0|
| Retained additive + literal mentions,6,000updates (best) |2,963|37|0|0|0/0|
| Retained additive + static roles/literal index,3,000updates |2,749|235|16|0|0/0|
| Hybrid literal/value queries,original corpus,3,000updates |2,526|474|0|0|0/0|
| Fixed cosine rate,original corpus,3,000updates |2,893|87|20|0|0/0|
| Fixed cosine rate,original corpus,4,500updates |2,926|62|12|0|0/0|
| Fixed cosine rate,original corpus,6,000updates |2,945|46|9|0|0/0|
| Learned literal evidence,original corpus,3,000updates |2,921|79|0|0|0/0|
| Learned literal evidence,original corpus,4,500updates |2,839|114|1|46|0/0|
| Learned literal evidence,original corpus,6,000updates |2,904|42|0|54|0/0|
| Retained data + fixed cosine,3,000updates |2,924|47|29|0|0/0|
| Retained data + fixed cosine,4,500updates |2,937|34|29|0|0/0|

[Best result](docs/design/semantic-additive-mentions-results-20261228.md) and
[paired additive result](docs/design/semantic-field-heads-additive-results-20261228.md)
retain every failure and independent artifact audit. The prospective TDR0031rule
selected additive data for completed fixed4,500/6,000continuations, each with all
3,000original requests. The final2,770exact result remains rejected. Training allocation never accepts a model. G extensions remain
unexecuted. TDR0032's [paired literal/data comparison](docs/design/semantic-additive-index-results-20261228.md)
completed both separate real proofs and full first-stage evaluations. Its fixed
allocation selects literal mentions (2,821exact versus2,749) for4,500/6,000update
continuations; each still requires the complete original3,000request evaluation.
The static-role variant fixes96original failures but adds203new regressions and
leaves17prior regressions. Neither candidate is accepted. TDR0033's hybrid query
control has also completed its own real proof and rejected full evaluation.

The selected [4,500-update continuation](docs/design/semantic-additive-mentions-results-20261228.md)
fixes125original failures and52prior regressions, leaving19and8respectively, but
adds79new regressions. Its96wrong proposals and2withheld clear requests remain
failures; p95 161.903208ms,max173.258625ms. Its predeclared6,000continuation completed
all3,000requests at2,963exact,37wrongACT and zero withheld/other/late/errors;
p95 162.210709ms,max177.392833ms. It fixes139original failures and all60prior
regressions, leaving5original failures and adding32new regressions. The paired
study is complete; this improved model still fails acceptance. The next fixed
hybrid profile completed its separate real proof and full first-stage evaluation.

Current hybrid source5531fb1 passes all408local code tests, actual combinedLCOV
including every changed executable, and [CI52386306168](https://github.com/Plasius-LTD/ai/actions/runs/52386306168).
Its CPU audits passed without model use. Its own real continuation proof passed,
but its [complete3,000-request result](docs/design/semantic-hybrid-query-results-20261228.md)
is2,526exact/474wrongACT,zero withheld/other/late/errors,p95 151.454041ms,
max162.367583ms. It fixes118original failures,leaves26 and adds448new regressions;
10prior regressions remain. TDR0024defers its unexecuted4,500/6,000horizons without
relaxing acceptance. The [hybrid closure and separate cosine proof](docs/design/semantic-hybrid-closure-cosine-proof-20261229.md)
retain immutable rehashed failed evidence and the next control's independently
verified full-state/every-effective-rate continuation. Its full first-stage model
result is below; no semantic quality result is inferred from that proof.

The [cosine control's full first stage](docs/design/semantic-cosine-training-results-20261228.md)
completes all3,000requests at2,893exact/87wrongACT/20withheld,zero other/late/errors;
p95 163.018084ms,max176.009458ms. It fixes115original failures,leaves29 and adds78
new regressions;12prior regressions remain. Every actual effective rate matches
the declared global-step schedule. It improves the matched first stage but fails
acceptance; the predeclared4,500/6,000continuations remain full-case evaluations.
Relative to the best additive6,000model, it fixes32of37errors,leaves5 but regresses
102previously correct cases. This CPU-only comparison is diagnosis, never output
selection, fusion, confidence fitting or a training label source.

The full4,500cosine continuation improves to2,926exact/62wrongACT/12withheld,
zero other/late/errors,p95 162.520667ms,max176.548667ms. It fixes122original
failures,leaves22,+52new regressions;10prior regressions remain. Relative to the
37-error reference it fixes30,shares7errors and regresses67previously correct
cases. The fixed6,000continuation completes at2,945exact/46wrongACT/9withheld,
zero other/late/errors,p95 163.267916ms,max179.768542ms. It fixes125original
failures,leaves19,+36new regressions;10prior regressions remain. Against the37-error
reference it fixes32,shares5errors and regresses50previously correct cases. The
cosine study is complete and rejected. The [cosine closure and learned-feature proof](docs/design/semantic-cosine-closure-feature-proof-20261229.md)
retain217read-only rehashed artifacts and the next control's separate real
continuation proof. All60parameters/120moments/PRNG bytes match; the903-wide head
and its moments pass inspection, with nonzero learned weights in its initially
zero feature block. Its [complete first-stage result](docs/design/semantic-literal-feature-head-results-20261228.md)
is2,921exact/79wrongACT,zero withheld/other/late/errors,p95 164.864125ms,
max175.302041ms. It fixes128original failures,leaves16,+63new regressions;four
prior regressions remain. All actual float32 feature fingerprints match the
independent CPU reference. Against the37-error reference it fixes29,shares8errors
and regresses71previously correct cases. Fixed4,500/6,000continuations still require
every original request; no model passes acceptance.

The full4,500learned-evidence continuation regresses to2,839exact/114wrongACT/
one withheld/46other nonexact,zero late/errors,p95 164.521458ms,max178.511417ms.
It fixes121original failures,leaves23,+138new regressions;eight prior regressions
remain. Against the37-error reference it fixes32,shares5errors and regresses156
previously correct cases. Every actual token/float input and audit still matches;
all161incorrect results remain failures. The declared6,000continuation completes
at2,904exact/42wrongACT/54other nonexact,zero withheld/late/errors,p95 164.198042ms,
max175.398542ms. It fixes132original failures,leaves12,+84new regressions;three
prior regressions remain. Against the37-error reference it fixes33,shares4errors
and regresses92previously correct cases. The study is complete and rejected;
all96incorrect rows remain failures. Its219-file evidence is rehashed/read-only.
The [feature closure and retained-data/cosine proof](docs/design/semantic-feature-closure-additive-cosine-proof-20261229.md)
retain all219rehashed read-only artifacts and the next configuration's separate
real continuation proof after predecessor cleanup and exact source/design CI.
Every loss/batch/clipping/effective rate and all60parameter/120moment/PRNG bytes
match after perturbation. Its [full first-stage result](docs/design/semantic-additive-cosine-results-20261229.md)
is2,924exact/47wrongACT/29withheld,zero other/late/errors,p95 162.173875ms,
max203.020625ms. It fixes122original failures,leaves22,+54new regressions;nine
prior regressions remain. Every declared15,000-row batch and effective rate
matches. Against the37-error reference it fixes31,shares6errors and regresses70
previously correct cases. It remains rejected; fixed4,500/6,000continuations require
every original request and all prior acceptance gates.

Its full4,500continuation reaches2,937exact/34wrongACT/29withheld,zero other/
late/errors,p95 162.144167ms,max185.813958ms. It fixes125original failures,
leaves19,+44new regressions;nine prior regressions remain. Against the37-error
reference it fixes33,shares4errors and regresses59previously correct cases.
The final6,000continuation completes at2,957exact/40wrongACT/three withheld,
zero other/late/errors,p95 162.205334ms,max176.053125ms. It fixes128original
failures,leaves16,+27new regressions;six prior regressions remain. Against the
37-error reference it fixes31,shares6errors and regresses37previously correct
cases. The completed study is rejected; its214-file evidence is rehashed and
read-only. No model passes acceptance.

[TDR0036](docs/tdrs/tdr-0036-combine-retained-data-with-fixed-cosine.md) specifies a
separate retained-data/cosine combination after unchanged predecessor campaigns.
Its [CPU preparation](docs/design/semantic-additive-cosine-preparation-20261229.md)
verifies that only data configuration changes, all original3,000tokens and6000rates
remain, and all seven fresh admissions load no model. The complete results above
retain all original requests, failed proposals, withholding and regression cohorts.

[TDR0037](docs/tdrs/tdr-0037-explicit-identity-and-value-contract.md) specifies a
separate generic identity/exact-value input contract under the same research
boundary. The existing ontology distinguishes resource identities from their
properties and preserves explicit integer strengths; the new profile states that
contract without changing candidates, labels, original context or output assembly.
The isolated implementation passes433local CPU tests and all code/package checks;
actual combinedLCOV includes every changed executable. All eight old declarations
are pinned unchanged. A scoped fixture cleanup fixes leaked guard doubles without
changing guard assertions. Exact source CI, real-tokenizer CPU audits and its own
real proof govern model admission; no earlier study is changed.

The [exact-value CPU preparation](docs/design/semantic-exact-values-preparation-20261229.md)
passes all3,000real-tokenizer audits, adding exactly33tokens (maximum1427), with
every original context/query/candidate retained and all eight older declarations
unchanged. All nine fresh admissions import no model. Exact source32fb58c and
designb05c125 CI/all six checks are green. After predecessor cleanup, its own
[real continuation proof](docs/design/semantic-additive-cosine-closure-exact-value-proof-20261229.md)
passes every loss/batch/clipping and all60parameter/120moment/PRNG comparisons.
That proof establishes reproducibility, not accuracy.

The [first complete exact-value result](docs/design/semantic-exact-values-results-20261229.md)
scores2,693exact/276wrongACT/one withheld/30wait-to-clarify errors,zero late/errors,
p95 165.703167ms,max178.194833ms. It fixes92original failures,leaves52 and
introduces255new regressions;19prior regressions remain. Against the37-error
reference it fixes23,shares14errors and regresses293previously correct cases.
All original cases and declared token/batch/state/source/clock/time/cleanup
audits pass. This stage fails acceptance. Its2,693exact cases narrowly exceed
the predeclared2,692training-budget screen. The full4,500stage scores2,848exact/
152wrongACT,zero withheld/other/late/errors,p95 178.457500ms,max215.039125ms.
Its final6,000stage completes at2,928exact/72wrongACT,zero withheld/other/late/
errors,p95 165.546583ms,max180.430750ms. It fixes127original failures,leaves17,
introduces55new regressions and leaves6prior regressions. Against the37-error
reference it fixes28,shares9errors and regresses63previously correct cases.
The completed study is rejected; its216-file evidence is rehashed/read-only.
Budget eligibility never accepts a model.

The [paired evidence closure](docs/design/semantic-additive-literal-closure-20261229.md)
retains fully rehashed read-only evidence and the next control's own proof. The
completed corpus/profile combination stays on sealed/admitted source283017d;
the completed cosine and retained-data/cosine studies use checked
source108c6a3; the completed learned-evidence control uses its own exact
six-check-qualified source3a84cf0. All
experimental code remains outside published package exports/artifacts. Public
development is not freshheldout/full30,000catalogue/nativehost or confidence
qualification. PR92draft/tasksopen; no model promotion or rollout.

[TDR0038](docs/tdrs/tdr-0038-retained-ontology-contrast-grid.md) prospectively
compares a training-authored ontology role/strength contrast grid with independent
ontology-sampled additions. Both retain the complete15,000-row byte prefix and
append1,472rows, yielding16,472rows with10,295ACT/4,118WAIT/2,059CLARIFY. Registered
resource definitions, all original development requests/labels/menus/knowledge and
the existing literal-mentions scalar model remain. The comparison reports actual
marginals and does not assume pairing alone is causally isolated. Requirements-first
tests, exact manifests/source CI, each arm's own real continuation proof, completed
predecessor horizons and unchanged2,692/zero-late/errors budget eligibility govern
any model use. The isolated CPU implementation is documented in the
[contrast-grid source validation](docs/design/semantic-ontology-contrast-source-validation-20261229.md); all actor
flags remain off and90%/250ms/accuracy gates remain unchanged.

[ADR0019](docs/adrs/adr-0019-fresh-data-profile-provenance.md) separates an admitted
fresh-data plan from completed training evidence. The prospective
fresh-data-role-training.v1 constructor binds the verified exact corpus and
original base/control provenance without claiming a completed new-data checkpoint.
The existing matched-role-training.v1 completed-parent guard remains unchanged;
the separate constructor still requires its own real proof before model use.
Its separately confirmed implementation prepares fresh-data studies for the
existing guarded workers; CPU tests confer no completed training or model acceptance.

The [closed exact-value study and paired ontology CPU preparation](docs/design/semantic-exact-value-closure-ontology-preparation-20261229.md)
retain all failed evidence and admit exact source568324d with453passing CPU tests,
actual combinedLCOV covering every changed executable, and exact source/design
CI/all six checks. Both16,472-row corpora retain the full15,000-row byte/token
prefix. All38,944CPU token packs pass actual padding/collation, source and original
development comparisons; maximum training1417tokens, original development1394.
All nine legacy profiles pass fresh process admission with no model imports.
The CPU preparation makes no model calls. Each arm requires its own real
continuation proof before fresh training, then complete evaluations and every
qualification gate.

The control arm's [own real continuation proof](docs/design/semantic-ontology-control-parity-20261229.md)
now passes every loss/batch/clipping and all60parameter/120moment/PRNG byte
comparisons after perturbation, including actual181-tensor headers and finite
payloads. It executed100new physical training forwards and retained25historical
resumed records. The fresh-base3,000candidate paused at update1,000 for an app
update and now resumes from its verified complete state, preserving the original
journal and stopped receipt:1,000historical plus2,000new updates. Its complete
[first-stage evaluation](docs/design/semantic-ontology-contrast-results-20261229.md)
has 2,843/3,000 exact, 157 wrong proposals and zero withheld/other/late/errors. It
fails acceptance. The grid arm's separate full-state proof passes, followed by
2,816/3,000 exact, 156 wrong proposals and 28 withheld clear requests, with no
late requests or execution errors. The fixed score-based rule selects the control
for the 4,500/6,000 continuation; grid extensions remain deferred. Neither model
passes acceptance. The control's full 4,500 stage has 2,881 exact, 116 wrong
proposals and 3 withheld clear requests, with zero late/errors. Its fixed 6,000
continuation completed at 2,885 exact, 115 wrong proposals, zero withheld/late/errors.
All four full evaluations completed 12,000 actual single forwards; the 399-file
evidence is rehashed/read-only. Neither arm improves the existing 37-error
reference, and no model qualifies or is promoted.

### Retained experiment history

The following phase notes preserve their as-recorded status. Current measured
results are above; linked reports retain complete evidence. GitHub Project and
linked Tasksai#72/ai-game#154/ai#93 govern work definition and completion.

Current functional comparisons use the [shared-resource runner](docs/design/semantic-shared-resource-probes.md)
under the user's direction. Other processes are recorded without blocking work;
source/time/owned-cleanup controls and all model qualification gates remain.
No reserved-window or process-pause confirmation is required for these trials.

The [completed shared comparison](docs/design/semantic-shared-paired-results-20261227.md)
scored29/60 complete intents for control and22/60 for each instruction variant.
Other candidate processes did not block it. Both variants remain rejected;
training-language coverage is the next controlled factor.

The full-catalogue semantic prototype is in `experiments/semantic-intent/runtime`,
excluded from published source/builds/exports. Its CPU tests preserve the original
matching, target, confidence and correction oracles. This is neither a released
resolver nor a qualified language model. Product orchestration belongs downstream
under [ADR0006](docs/adrs/adr-0006-agentic-foundation-contracts-and-package-family-split.md);
[ADR0014](docs/adrs/adr-0014-semantic-research-outside-published-foundation.md) records
the research boundary. Model work uses recorded bounded shared-resource authorization, no overlapping
owned GPU experiments, and the unchanged full250ms/.90/accuracy gates.

The [27 December public-development experiment](docs/design/semantic-factor-window-20261227.md)
completed the fixed3,000-update run and retained an interrupted249-row evaluation.
Recognition improved, but cancellation, clear-command and latency failures still
block qualification. All actor flags remain off; the saved checkpoint allows a
full development replay without repeating training.

The [complete 3,000-request replay](docs/design/semantic-full-development-20261227.md)
has now finished:1,400 exact intents,1,042 deadline misses and500 incorrect ACT
interpretations of cancellation. These remain failed public-development results.

[Controlled role-context profiles](docs/design/semantic-context-profile-preparation.md)
are prepared in the repository-only experiment module. They preserve complete
original requests, menus and all expected fields while testing clearer static
instructions. The completed shared comparison below records their failed
inference-only results; neither profile is promoted or enables actors.

The [paired probe adapter](docs/design/semantic-context-probe-preparation.md)
reuses the frozen model/evaluator to compare control and both prefixes on the
same60 public requests. The [completed shared results](docs/design/semantic-shared-paired-results-20261227.md)
retain every wrong/late result: control29/60, both prefixes22/60 exact intents.

The [first paired admission window](docs/design/semantic-paired-admission-20261227.md)
produced no model scores: two preflight resource stops and an unnecessary
coordination wait are retained. The retry procedure is clarified while preserving
the historical evidence and all qualification gates. Current functional work
uses the user's shared-resource direction; other processes do not veto work.

[Training-language coverage](docs/design/semantic-language-trial-preparation.md)
is the next isolated factor. The repository-only generator preserves all labels,
menus and knowledge, authors22 training constructions, and copies the original
3000development rows byte-for-byte. Its sealed controller reuses the frozen
trainer/evaluator, starts from the original base and retains3000fixed updates.
Shared operator limits are75minutes for training and20minutes for evaluation;
inference probes retain the10minute default. FactorF completed its fixed training
plan and [full public-development evaluation](docs/design/semantic-language-factor-f-results-20261227.md):
1794/3000exact intents,736wrong raw ACT proposals and1028deadline misses. The
authority regressions fail unchanged gates. No actor flag or qualification gate changes.

The [retained/compositional comparison](docs/design/semantic-retained-trial-preparation.md)
keeps one original row and one literalF row per four-row mode group, then authors
two compositional variants. Its37training families include short/long cancelled
orders, history, information, current permission and effect references. The
originalF source/data/model/journal remain frozen. New source contracts pass;
exact source CI passed. The [complete G comparison](docs/design/semantic-retained-factor-g-results-20261227.md)
finished at 2,692/3,000 exact intents, with all observed cancellation/history/
unspecified cases correct. Its 304 wrong raw ACT proposals, four withheld clear
actions and 983 deadline misses still fail qualification.

[Fixed parameter-blend probes](docs/design/semantic-parameter-blend-preparation.md)
are also CPU-prepared for afterG completes. Three predeclared blends of completed
B/F trainable tensors test retention of their different strengths. Each is an
explicit untrained intervention with25sealed source paths and one backbone per
request. [All three completed probes](docs/design/semantic-parameter-blend-results-20261227.md)
failed at 12/60, 11/60 and 30/60 exact intents; none is retained. All wrong and
late outputs remain failures. No actor activation or qualification is implied.

[Causal shape-bucket probes](docs/design/semantic-shape-bucket-preparation.md)
are CPU-validated for the next timing comparison. They append future padding to
32- or 64-token boundaries, preserve complete requests and query positions, and
compare scores and every field/intent decision with G's full control record.
Both 60-case probes completed with identical score vectors/decisions and zero
deadline misses. The [complete bucket32 comparison](docs/design/semantic-shape-bucket-results-20261227.md)
preserves every score/decision on all 3,000 requests: zero deadline misses,
p95 139.915 ms and maximum 151.622 ms, at about 1.25% additional padding tokens.
These shared interpretation timings do not prove a full host SLA; the unchanged
304 wrong raw ACT proposals and four withheld clear requests still block model
qualification. All flags remain off.

TDR0013 declares the next binding-convergence candidate: 6,000 fixed updates
from the original base on the unchanged G corpus. The default remains 3,000.
Direct padded evaluation reuses the verified 32-token configuration and scores
all original cases, retaining every wrong, withheld, late and error result.
The [full convergence result](docs/design/semantic-binding-convergence-results-20261228.md)
is 2,856/3,000 exact, zero withheld clear cases and zero deadline misses, but
144 wrong raw proposals remain, including 60 regressions. The requested fix is
unfinished; all actor flags and qualification gates remain unchanged.

[TDR0014](docs/tdrs/tdr-0014-binding-scope-probes.md) defines three generic
resource/prohibition and target/predicate instruction probes on the completed
checkpoint. They retain each original packet, unchanged labels and every
development case. The reusable padding diagnostic preserves its old defaults.
These are research interventions, not promoted behaviour or calibrated confidence.

[TDR0015](docs/tdrs/tdr-0015-binding-curriculum.md) introduces a separately
verified training-language variant. Three of four per-mode G rows remain literal;
the fourth uses new binding compositions with varied parameter order, passive
requests and effect-selection discourse. All labels, menus, knowledge and
development bytes stay unchanged. Its fixed fresh-base candidate is unqualified
until full accuracy, latency and calibration gates pass.

The [full binding-scope comparison](docs/design/semantic-binding-scope-results-20261228.md)
rejects all three instruction variants: 2,750/2,741/2,483 exact against the
2,856-case baseline. Every new regression, withheld request and deadline miss
is retained. The original 144 wrong proposals remain an open fix.

The [first binding-curriculum execution](docs/design/semantic-binding-curriculum-interruption-20261228.md)
stopped at update 5,249 on the existing strict clock-reversal guard. No
checkpoint or evaluation exists. A fresh identical plan preserves that failure
and adds observation-only clock diagnostics; all guards and model gates remain.

[TDR0016](docs/tdrs/tdr-0016-intermediate-binding-horizon.md) predeclares a
separate 4,500-update candidate on the same binding corpus. The default remains
3,000, the explicit 6,000 option remains, and the 6,000 run retains its
unchanged sealed source for replay. The intermediate candidate is unmeasured until its
complete fixed-plan training and all-case evaluation have actually run.

The [full binding-curriculum result](docs/design/semantic-binding-curriculum-results-20261228.md)
rejects the 6,000-update candidate: 2,807/3,000 exact, 174 wrong proposals and
19 withheld clear requests. It fixes 69 old errors but adds 118 regressions.
All cases, guards and gates remain; the earlier 144-error baseline stays open.

[TDR0017](docs/tdrs/tdr-0017-declared-learning-rate.md) prepares an isolated
learning-rate candidate on byte-identical original G data. Default optimiser
settings remain; explicit rates are recorded in the immutable study before
training. Runtime overrides are rejected. Preparation is not a model result.

The [4,500-update binding comparison](docs/design/semantic-binding-horizon-results-20261228.md)
completed all3,000 public requests with2,783exact,190wrong ACT proposals,26withheld
clear requests and0deadline misses. It is rejected; the2,856exact baseline remains
better. These are reused public-development cases, not independent qualification.

[Exact training-state checkpoints](docs/adrs/adr-0015-exact-experiment-state-checkpoints.md)
are opt-in repository research tooling under ai#93. `training_state.py` atomically
stores parameters, every AdamW moment, training-thread PRNG and exact committed
batch history. `durable_trial.py` seals a parent rate study and runs unchanged
shared clock/source/time/owned-cleanup guards. [TDR0018](docs/tdrs/tdr-0018-exact-training-continuation.md)
requires real50-update uninterrupted versus25+restore+25 parity before any
candidate. Full-state continuation and model accuracy are separate gates; failed
models remain unqualified, and all actor flags remain off.

The [first real checkpoint diagnostic](docs/design/semantic-training-state-runtime-correction.md)
completed the original50control but rejected part25 before any update because
MLX0.33 exposes a nonmutable random-state sentinel. The corrected adapter restores
the exact saved current key through public APIs and verifies both words. A fresh
real parity run is required before candidate use; the failed attempt is retained.

[Additive binding preparation](docs/design/semantic-additive-binding-preparation.md)
keeps all12,000earlier training rows verbatim and adds3,000binding compositions
without replacing earlier coverage. Development bytes and semantic labels remain
unchanged. Local source checks pass; exactCI and real parity are required before
any new model use. This is not an accuracy result.

The [fresh real continuation comparison](docs/design/semantic-exact-training-parity-20261228.md)
passed: original50 versus25+restore+25 matched all losses/batches and byte-identical
weights, moments and PRNG. This validates continuation on the pinned runtime,
not semantic accuracy. All [higher-rate stages](docs/design/semantic-binding-rate-results-20261228.md)
failed: 2,660/2,678/2,694 exact of3,000 at3,000/4,500/6,000 updates, with no
deadline/error rows. Exact full-state continuation executed only6,000 new physical
updates in total; retain the2,856exact baseline and all accuracy gates.

[Full completed-model combinations](docs/design/semantic-completed-blends-preparation.md)
reuse the interpolation/runtime while evaluating every original3,000request at
each fixed profile. Both completed parents and their complete source/raw/cleanup
evidence are required. [All three complete combinations](docs/design/semantic-completed-blends-results-20261228.md)
failed, despite zero deadline/error rows; all9,000 requests and original regressions
remain in raw evidence. No combination is promoted.

[Matched field-role training](docs/design/semantic-role-training-preparation.md)
uses the existing static role definitions consistently during fresh training and
inference, retaining original source packets/golds. All3,000inputs fit the unchanged
cap with310extra tokens. Source2690eae passed exactCI52313609287 and377local tests
before the separately labelled [real profile-parity check](docs/design/semantic-matched-role-parity-20261228.md).
It passed with identical losses/batches/weights/moments/PRNG. The
[completed first model stage](docs/design/semantic-matched-role-results-20261228.md)
failed with2,189/3,000exact,775wrongACT,36other nonexact and0late/errors. It fixes31
old errors but adds698new regressions. Extended horizons are deferred under the
unchanged acceptance gates and adaptive training-budget rule; no model is promoted.

[The retained-rate additive control](docs/tdrs/tdr-0022-additive-retained-rate-control.md)
isolates the existing15,000-row additive corpus at the retained0.0001learning
rate. The new isolated durable runner admits that rate only for the exact additive
version/variant/row-count declaration; the old0.0002route is retained. Full corpus
verification, exact sourceCI and its own real continuation parity precede model
use. The [real additive continuation proof](docs/design/semantic-additive-retained-rate-parity-20261228.md)
passed. Its [complete model results](docs/design/semantic-additive-retained-rate-results-20261228.md)
record 2,787/2,889/2,442 exact at 3,000/4,500/6,000 updates, with zero late or error rows.
The best stage still has 93 wrong ACT proposals and 18 withheld clear requests.
The final stage regressed to 558 wrong proposals; every failure remains retained.
No model is promoted; all acceptance checks stay open.

[The generic literal-index control](docs/tdrs/tdr-0023-generic-known-literal-index.md)
adds a separately declared `literal-index.v1` input profile. It lists occurrences
of known literal identities with original text/offsets, choosing no requested,
excluded or target role. The existing `field-context.v1` remains the unchanged
default. Select the new profile only during immutable research preparation with
`role_training.py prepare --input-profile literal-index.v1`; subsequent execution
uses the sealed study. Source CI and its own real continuation proof precede model
use. This is preparation, not an accuracy or latency qualification.

[Training-budget selection](docs/tdrs/tdr-0024-adaptive-training-budget.md) compares
each complete first stage with the measured3,000-update G control before allocating
the fixed4,500/6,000continuations. A weaker stage is rejected and its extensions
deferred; every original3,000request still runs. Model acceptance,90%confidence,
250ms and all actor flags remain unchanged.

[Isolated literal mentions](docs/design/semantic-literal-mentions-preparation.md)
use `literal-mentions.v1`, retaining the neutral metadata header/index without
static role definitions. Both previous profiles remain byte-identical; the combined
profile's model schedule is deferred. All3,000real-tokenizer inputs fit below the
unchanged cap, max1,394tokens. SourceCI and its own real parity precede model use.

[The field/value query control](docs/design/semantic-value-query-preparation.md)
retains the original context and every candidate, while encoding the internal
queries as field=value and scoring at the final value token. All older profiles
remain unchanged. The CPU-only audit saves270tokens on every original request,
max887tokens. Its model accuracy remains untested and requires its own sourceCI,
real continuation proof and full evaluation.

The [profile admission correction](docs/tdrs/tdr-0027-profile-admission-before-definition-import.md)
preserves the frozen dependency guard. A fresh-process mentions reference stopped
before any model load because profile validation imported local dependency names
before frozen-source admission. The new isolated source corrects
the order; the failed attempt and blocked direct-query queue remain preserved.
All four profiles passed actual preparation and verification in separate CPU
processes. Replacement mentions/direct-query studies retain all 3,000 token
sequences byte-for-byte. Each still requires exact-source CI and its own real
continuation proof before candidate training.

The corrected mentions v2 source passed exact CI and its
[own real continuation proof](docs/design/semantic-literal-mentions-parity-20261228.md),
including all losses, parameters, optimizer moments and PRNG. Fresh candidate
training is active; semantic quality remains unproven.

[First-stage comparison scheduling](docs/tdrs/tdr-0028-compare-first-stages-before-extensions.md)
finishes the entire mentions evaluation before testing the unmeasured direct-query
first stage. Extended horizons are deferred pending both full audits; all model
acceptance criteria and available fixed horizons remain unchanged.

The mentions v2 [complete first-stage evaluation](docs/design/semantic-literal-mentions-results-20261228.md)
failed: 2,739 exact of 3,000, 164 wrong ACT proposals, 60 withheld clear requests
and 37 other mismatches; zero late/error rows. Its extended horizons are deferred
while the direct-query first stage is tested under TDR0028. No model is promoted.

The direct-query v2 [real continuation proof](docs/design/semantic-value-query-parity-20261228.md)
passed, including the independent full-state/loss audit, after exact source and
scheduling CI. Fresh 3,000-update training is active; quality remains unmeasured.

The [complete direct-query first stage](docs/design/semantic-value-query-results-20261228.md)
failed with2,354exact,622wrongACT and24withheld clear requests, zero late/errors.
Its p95 was105.321083ms, but the accuracy gate still fails. TDR0028 defers its
extensions and selects mentions2,739for the declared4,500/6,000continuations.
No model is accepted, and the best completed score remains additive4,500.

[ADR0016](docs/adrs/adr-0016-field-typed-experimental-scorer-heads.md) and
[TDR0029](docs/tdrs/tdr-0029-independent-field-head-control.md) define an isolated
field-head capacity experiment. Host field metadata routes independent MLP heads
over one shared backbone pass; original tokens, data, loss and all gates stay.
CPU preparation can proceed while selected mentions extensions run. No model
quality or implementation result is claimed by the design.

The [field-head control preparation](docs/design/semantic-field-heads-preparation-20261228.md)
passes401local tests and all five fresh-process profile checks. Its3,000CPU token
sequences match the unprofiled original exactly; routing uses host field metadata.
The new profile still requires exact-sourceCI and its own real100parameter/200moment
continuation proof after the selected mentions campaign. No model quality is claimed.

The mentions4,500[full result](docs/design/semantic-literal-mentions-results-20261228.md)
regressed to2,526exact/474wrongACT, with no deadline/error rows. The declared6,000
continuation is running; all failures remain retained and no model is accepted.

The [complete mentions sequence](docs/design/semantic-literal-mentions-results-20261228.md)
ends at2,903exact/97wrongACT with no withheld, late or error rows. It fixes119of
original144,but introduces72new regressions;10prior regressions remain. This is
the best complete development score, still unqualified. The selected campaign
finished and released owned resources before the new field-head real proof.

The field-head v1 real reference stopped after its first optimizer update because
the new adapter counted nested AdamW entries as flat moment tensors. No proof,
checkpoint or candidate training completed. [TDR0030](docs/tdrs/tdr-0030-validate-nested-optimizer-moments.md)
corrects the representation check while retaining100parameters/200moment tensors
and all signatures/guards. The failed source and artifacts remain preserved.

The [nested-state correction](docs/design/semantic-field-moments-correction-20261228.md)
passes403local tests and fresh-process/token/routing checks. It requires100exact
optimizer keys with two moments each (still200tensors), rejects absent post-update
state, and preserves observed counts in failure diagnostics. A new v2 source/study
awaits exact CI and its own real proof; failedv1 evidence remains immutable.

The corrected field-head v2 [real continuation proof](docs/design/semantic-field-heads-v2-parity-20261228.md)
passed after exact source CI and an independent audit of all 301 state tensors and
loss records. Its [complete original-corpus evaluation](docs/design/semantic-field-heads-results-20261228.md)
returned 2,673 exact, 298 wrong ACT and 29 withheld clear requests, with zero late
or error rows. It fixes 67 of the original 144 failures and introduces 250 new
regressions; 20 of the prior 60 regressions remain. p95 was 138.302166 ms. This
candidate fails the unchanged accuracy gate and is below the extension budget screen.

[TDR0031](docs/tdrs/tdr-0031-paired-field-head-corpus-control.md) prospectively pairs
the same field-head architecture with the existing retained additive corpus. Its
[separate study](docs/design/semantic-field-heads-additive-preparation-20261228.md)
passed original development/token/routing and retained-prefix audits, exact source
CI, and its own real 100-parameter/200-moment/PRNG continuation proof. Fresh
3,000-update training is active; its semantic quality remains unmeasured. Complete
first-stage results will allocate eligible fixed extensions. No model is promoted.

[TDR0032](docs/tdrs/tdr-0032-combine-retained-data-with-literal-evidence.md) plans
separate combinations of the existing additive corpus with literal mentions and
with mentions plus static role definitions. CPU preparation may proceed during
the unchanged paired field-head campaign; each combination needs its own real
proof and complete original evaluation before any training allocation or claim.

[TDR0033](docs/tdrs/tdr-0033-hybrid-value-query-control.md) specifies a fixed hybrid
query experiment: unchanged literal context and original questions except direct
value queries for strength and prohibitions. Tests and CPU preparation precede any
model use; existing campaigns finish unchanged and all acceptance gates remain.

The [retained additive/literal preparations](docs/design/semantic-additive-literal-preparation-20261228.md)
pass separate fresh-process and complete original3,000token-fit audits with zero
model use. They keep the admitted source283017d and separate continuation proofs.
The [hybrid query implementation/preparation](docs/design/semantic-hybrid-query-preparation-20261228.md)
passes408local tests, actual combined coverage and all six fresh-process admissions.
Its3,000original contexts/choices/positions match the fixed policy with no truncation;
exact sourceCI and separate real model proof remain prerequisites, not quality claims.

[ADR0017](docs/adrs/adr-0017-source-bound-step-based-training-schedules.md) and
[TDR0034](docs/tdrs/tdr-0034-fixed-global-step-cosine-control.md) specify a fixed
cosine learning-rate control under identical literal context/query bytes. The
schedule uses the restored global step and remains in full-state contracts;
requirements-first CPU tests and separate real proof precede any model claim.

The [fixed cosine control preparation](docs/design/semantic-cosine-training-preparation-20261228.md)
passes414local tests and actual combined coverage, seven fresh-process admissions,
and all3,000token/position plus6,000exact-rate CPU audits. Literal context/query
bytes remain unchanged. Exact sourceCI and a separate real full-state proof remain
required after prior campaigns; no model quality result follows from CPU preparation.

[ADR0018](docs/adrs/adr-0018-learned-literal-evidence-features.md) and
[TDR0035](docs/tdrs/tdr-0035-shared-head-literal-evidence-control.md) specify a learned
literal-evidence channel for the shared head. It retains every candidate and all
original tokens; untrusted occurrence features never select or authorise actions.
CPU preparation is prospective and needs separate source/model proof gates.

The [literal-evidence head preparation](docs/design/semantic-literal-feature-preparation-20261228.md)
passes426final code tests, actual combined coverage and eight fresh admissions.
All3,000tokens/positions and1,449,000feature floats match their CPU audits without
model loading. Exact sourceCI and its own real continuation proof remain required;
no accuracy or confidence improvement is inferred from these code contracts.

The [paired field-head closure](docs/design/semantic-paired-field-head-closure-20261228.md)
retains fully rehashed immutable evidence and all failed full evaluations. The
retained additive/literal-mentions combination separately passes its own real
60parameter/120moment/PRNG continuation proof before fresh training. Its candidate
quality remains unmeasured; source and proof evidence never imply model acceptance.

The [feature CI rebind](docs/design/semantic-literal-feature-ci-rebind-20261228.md)
preserves an unrun preparation whose external patch check is absent, and creates
a fresh study at the code-identical commit with all six checks green. Exact source
identity and the separate real proof remain mandatory; no CI gate is waived.

The [feature source rebind](docs/design/semantic-literal-feature-ci-rebind-20261228.md)
is complete at actual clean/locked3a84cf0 with all six CI checks green. A distinct
v2study repeats every token/float/fresh-process audit with no model use; the unrun
old preparation remains closed and no prior proof is substituted.

The [first retained-data/literal-mentions result](docs/design/semantic-additive-mentions-results-20261228.md)
completes all3,000requests at2,821exact/154wrongACT/25other nonexact,zero withheld/
late/errors. The25other errors are18wait-to-clarify and7incorrect unresolved payloads.
Its p95 is165.551083ms,max196.741958ms. It fixes108original144,leaves36 and adds143
new regressions;17prior60remain. It improves matched first stages but remains
unqualified. The static-role/literal combination now requires its own real proof
and full original evaluation before the predeclared training allocation.

The [retained-data/static-role/literal real proof](docs/design/semantic-additive-index-parity-20261228.md)
passes every loss/batch/clipping and all60parameter/120moment/PRNG comparisons before
its fresh3,000training stage. Its model quality remains unmeasured; this proof does
not reuse the other profile or relax full evaluation/acceptance requirements.

The forward-free grouped-rotary layout candidate under TDR0042 retains the
INT4 model maths while grouping repeated head rotations. Synthetic ONNX
equivalence is not GPU parity, semantic accuracy or latency qualification.

TDR0043 defines offline retained-MLX reference diagnostics. Trusted operator
source/data/CI admission precedes all model imports; late outcomes remain
failures and these exposed probes do not qualify confidence or gameplay.

The separately scoped [native packed affine operator probe](docs/tdrs/tdr-0048-direct-packed-affine-operator-probe.md)
tests original packed-word affine arithmetic without changing the installed
ORT/JSEP scorer, model or qualification.

A [bounded same-device GPU tensor carrier](docs/tdrs/tdr-0049-native-affine-gpu-buffer-carrier.md)
is a distinct research prerequisite for future native packed operator integration.
The [actual synthetic operator result](docs/design/semantic-native-affine-operators-20270102.md)
records physical outcomes without claiming full model qualification.
