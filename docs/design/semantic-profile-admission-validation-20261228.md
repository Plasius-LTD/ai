# Fresh-process profile admission validation, 28 December 2026

Tasks ai#72 / ai-game#154, support ai#93; Feature site#2606 / Story site#2614.
TDR0027 design commit61a5c76 precedes this implementation. All actor flags off;
90% confidence, full 250 ms deadline and all accuracy checks remain unchanged.

The original mentions v1 reference stopped before destination creation, any
model load, training update or inference forward. Profile validation loaded local
definition dependencies before the frozen origin check. The source guard rejected
those cached modules. The failed stdout SHA256 is
`3ae4db36095cf01692d8175b96ac6d2203c156296c0186f22bd3443a0ad33ff3`.
The v1 failure record and dependent direct-query queue stop remain preserved.

The new verifier first checks the complete sealed source closure and a shape-only
known profile identifier. It then constructs the expected study, admitting the
immutable parent/frozen dependencies before loading definitions. Full study
comparison still rejects any altered text, policy, digest, extra/missing fields
or configuration. No dependency check, source guard, module cache, clock, timeout,
cleanup or model maths is bypassed or patched.

Two requirements-first tests failed before the fix: a clean subprocess caught
locally cached definition modules before dependency admission, and invalid profile
identifiers invoked definition loading. Both now pass. Existing invalid complete
profiles and source-drift rejection remain covered. Real metadata preparation and
verification ran in separate fresh CPU processes for all four profiles; each
passed with zero model imports, loads or calls.

All 387 local tests passed: 229 TypeScript, 151 semantic research and seven resource
checks. Public/research types, lint, dual build, package output policy and production
dependency audit passed (zero reported vulnerabilities). Actual combined LCOV:
4,212/4,412 lines (95.47%), 2,163/2,615 branches (82.72%),
588/620 functions (94.84%). All 56 source files are unique and every
changed executable is present. LCOV SHA256: `372ca0c5c1e55112bdb1dfc8cb6b433ee1db77240cdeece6b4f1ae3fe8947e61`.

New immutable replacement studies retain the same profile declarations, G parent,
all original 3,000 requests and every encoded token sequence byte-for-byte:

| Study | Outer study SHA256 | Max tokens | Token digest audit SHA256 |
|---|---|---:|---|
| mentions v2 | 25d53a81e7e221ac10b29e58b35ea05fe8b26aabe7c21e3a6515b2e9cd823ae1 | 1394 | 035fd3a5f34d30815abc9d6db70ea4a4275e8b59909e2e9c72c818971582ab60 |
| direct query v2 | 0450e86d1141d47e272d2092e9d5466b191e0c85d11987a9d9e2b177fbf53d5b | 887 | f541b48a120c9ca34cb688499ff8b908d53d500e090f1937590c949e708dbb8a |

Each contains 33 bound sources, zero model loads/calls/truncation. Source closure
is new; no v1 study or failed artifact is edited or reused for model execution.
Local roots: semantic-profile-admission-preflight-v1, semantic-literal-mentions-v2,
semantic-value-query-v2 under semantic-intent-ai/output.

Exact pushed-source CI remains required before model execution. Each study then
requires its own real profiled-loop 50 versus 25+restore+25 proof with all losses,
batches, clipping, parameters, moments and PRNG identical. Fresh 3,000-update
training and the full original 3,000-request audit follow only if that proof
passes. TDR0024 training allocation, all model acceptance gates and independent
fresh/full-catalogue/native-host/confidence qualification remain open.
No model quality, full-system readiness, publication or rollout is claimed.
