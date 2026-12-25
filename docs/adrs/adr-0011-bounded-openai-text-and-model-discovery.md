# ADR 0011: Bounded OpenAI text and account model discovery

Status: accepted for ai#82, Story2672 / Feature2606.

## Decision

Add `createOpenAIResponsesClient` alongside the existing OpenAI capability
adapter. The legacy adapter remains compatible. Its chat-completions contract
does not provide role-preserving history, project binding, a whole-body deadline
or Responses completion status, so the new text protocol has its own explicit
bounded contract in the same public package. Do not copy it into Hearthward.

The host supplies credentials through a callback, an explicit selected model,
bounded messages, output-token allowance, original monotonic deadline and abort
signal. Credentials are revealed only at dispatch to the canonical OpenAI HTTPS
endpoint. Redirects, tools, API response persistence and automatic retries are
disabled. The deadline bounds both fetching and reading a capped response body,
including an injected transport which ignores cancellation. Only a completed,
non-refused text response is accepted. Return actual validated usage separately
from text and fixed failure reasons, without raw provider errors or secrets.

Account model discovery is bounded and returns identifiers only. Availability
does not establish capability, quality, price or calibrated confidence. The host
intersects discovery with reviewed versioned metadata before selecting a model.
Use the Responses input-token-count endpoint with the exact same model and input
before generation; it includes role/framing tokens. The host must bind that
count to its immutable request and reserve priced input plus maximum output
before invoking generation. Counting has no generation output allowance.

## Host ownership

The host owns stored rollout/capability admission, character knowledge views,
importance and interaction observations, automatic model selection and the
durable project/month budget. Reserve maximum priced cost before any dispatch.
An attempted transport, refusal, timeout or malformed reply may still be billed;
the client never claims that cancellation makes a reservation refundable.

The user authorized automatic selection across suitable available models under
a $100 calendar-month ceiling. Hosted actor services remain disabled. Local
fixture configuration does not authorize production access. Model fidelity
changes neither actor identity/memory nor game authority. Keep >=0.90 calibrated
confidence, the original full 250 ms action admission and accuracy gates intact;
dialogue is a separate asynchronous stage. Protocol tests establish no model
quality, provider credit balance or real recognition latency.

## Validation

Requirements tests precede source and cover project/model/message binding,
input/output/body bounds, completion/refusal/usage validation, cancellation and
the original deadline through fetch and body reads, no retries/redirects, safe
failure projection and bounded discovery. Preserve legacy provider regressions,
all coverage gates and approved CI/CD before downstream release consumption.
