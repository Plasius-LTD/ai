# ADR 0012: Focused server text entry

Status: accepted for ai#85, Story2672 / Feature2606.

The root barrel preserves legacy UI/completion APIs, so importing text client
types from it also loads React declarations. Downstream Node routing must not
need dummy UI declarations or relaxed type checks.

Expose `@plasius/ai/openai-text` directly from the already built standalone
Responses client, with matching standalone types and existing ESM/CJS scopes.
Retain the root export and every existing adapter API. This adds no implementation
copy, dependency, provider call or activation. Tests exercise actual focused
self-reference imports in ESM/CJS, reject UI loads and inspect standalone types.

The client still requires trusted host admission, exact request binding and
atomic budget reservation. Services stay off; confidence, deadline and accuracy
gates are unchanged. Approved CI/CD precedes downstream consumption.
