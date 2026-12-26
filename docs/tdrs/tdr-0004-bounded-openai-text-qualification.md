# TDR 0004: Bounded OpenAI text qualification

Work: ai#82 / ai#85. See ADR0011. Host rollout and application policy stay outside
the transport; credentials and publication never activate application services.

The client implements three canonical HTTPS endpoints under `api.openai.com/v1`:
Responses text, Responses input-token counting and account model listing. The
host provides the existing API key/project through a callback. Fixed projections
exclude credentials, raw errors and provider diagnostic bodies.

| Contract | Required observation |
| --- | --- |
| Scope | Exact selected model, project header and detached role-preserving input; no tools or stored responses |
| Bounds | 64 messages, 96 KiB input, 1 MiB body, 12,000 accepted text characters, 1–4096 maximum output tokens and at most 120 seconds remaining |
| Deadline | Original monotonic deadline bounds fetch and body, including a transport ignoring abort; no clock reset or fresh stage budget |
| Billing | `not-started` is distinct from `attempted`; failures after attempted dispatch never establish zero charge |
| Token count | Exact same model/input as generation, valid `response.input_tokens` protocol and safe integer count; no generation output parameter |
| Output | Completed model-matching text, no refusal/tool/noncompleted/error marker, safe consistent actual usage within output allowance |
| Discovery | Capped unique sorted IDs only, with no invented capability, price or confidence |
| Compatibility | Legacy OpenAI/Grok/Meta adapters and all package gates retained |

The host must freeze the counted request, intersect account availability with
reviewed capability/pricing metadata and atomically reserve maximum priced cost
before generation. Metadata freshness, model aliases, pricing/context limits,
the site-configured UTC-calendar-month allowance, concurrency, external spend
visibility and voice accounting belong to routing/host integration. Actual
model/voice choices, usage policy and all private configuration stay site-owned. Count and generation use
the same original host allowance, and a count does not authorize a model call.

The tests use synthetic keys, responses, streams and timers. They establish no
live model quality, provider free-credit balance, network SLO or game permission.
Keep the >=0.90 calibrated-confidence, complete 250 ms action-admission and
exact-clear/zero-wrong accuracy gates unchanged. No service flag is enabled by
publication or credentials. Approved package CI/CD precedes fixture adoption.

Official protocol references checked 25 December 2026:

- [Responses create](https://developers.openai.com/api/reference/resources/responses/methods/create)
- [Counting tokens](https://developers.openai.com/api/docs/guides/token-counting)
- [Authentication](https://developers.openai.com/api/reference/overview#authentication)
