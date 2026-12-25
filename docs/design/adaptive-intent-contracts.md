# Adaptive intent contract foundation

Task ai#74 belongs to [Story2665](https://github.com/Plasius-LTD/plasius-ltd-site/issues/2665)
and Feature2606. The [accepted stages](https://github.com/Plasius-LTD/plasius-ltd-site/blob/main/docs/Design/Harmony/adaptive-intent-recognition.md)
cover the complete system. This package supplies Stage1 DTOs and pure checks;
it does not implement durable learning, template matching, publication, providers
or game admission. The existing model remains unqualified.

## Ownership and trust

`parseAdaptive*` functions check bounded wire-JSON structure and cross-field invariants using
`@plasius/schema`. Supply detached JSON-tree DTOs: cyclic or aliased in-memory
objects are not accepted wire records. They do not authenticate principals, verify a signature, obtain
independent evidence, fit confidence or reserve a universal name. Host producers
must derive identities from authenticated control, not from player payloads.
Deliberate new registration attributes the creating character; later readers and
NPC handovers preserve that credit. Player familiarity and character experience
remain separate identities, including actors without players or bodies. Experience
and embodiment tags are opaque host data, including flashbacks and future modes;
this contracts package does not define world-state entry rules.

Canonical meanings and parameter declarations are independent of wording templates.
A changed substantive meaning requires a new named intent. A slot or binding must
respect its referenced definition's revision, type, required/default rules and
bounds; parsing a spatial value alone does not establish compatible resolution.
Resolved action occurrences also carry the selected executable action ID and
revision, separately from the canonical intent. The host verifies that mapping
against the current actor-known catalogue; a canonical name is not an ability grant.
Game mechanics owns geometry, abilities, private knowledge and current authority.

Pure evidence assessment may report support only for the exact scoped claims
covered by host-verified independent evidence. Receipts must bind the immutable
payload, transaction, intent revision and occurrence; event IDs alone are not
content verification. Host-signed model echoes, mechanical success and nearby
inputs remain insufficient. Even fully supported evidence is not independently
qualified template generalization or permission to act. Personal raw text and
coordinates stay in access-controlled evidence, outside shared template content
and ordinary telemetry. The library opens no sender or logger.

## Acceptance matrix

| Requirement | Contract verification | Remaining system gate |
| --- | --- | --- |
| Universal stable names/character credit | Versioned normalization, canonical identity and deliberate registration consistency | Atomic first-valid host claim, receipt and replay |
| No model required for evidence | Independent event contract and scoped exact-content assessment | Authentic producer, journal and access control |
| No unsupported phrase promotion | Missing/conflicting/model-derived claims remain pending | Independently grounded generalization tests and qualification |
| Complete command interpretation | Explicit source accounting and typed canonical binding checks | Actual unseen language/effect interpretation and clause semantics |
| Spatial and ordered commands | Entity/point/region/direction/orientation frames; distinct ordered occurrences and delegation consent references | Geometry/control authority and accepted-command replay |
| Current authority | Principal/dependency/expiry lease checks retaining receipt-time deadline | Atomic final admission across every in-flight route |
| Truthful model work | Zero versus actual invocation/pass/token records; explicit incomplete/failure data | Actual provider telemetry, measured load and qualification |
| Shared learning/NPC continuity | Separate profile/character/template/evidence identities | Durable projections, atomic publication, correction and rollback |

## Release gates

The stored `harmony.actor.services.enabled` control defaults off and is distinct
from the foundation flag. Site#2622 owns registration and disabled-state verification.
No template is admitted because it literally matches a registered name; every
live route still requires its independent >=0.90 calibration, current authority
and the complete250ms allowance from original host receipt through final control
handoff acceptance. MCC's2:1 world clock does not change this real-time budget.

Keep first/cold and warm measurements, raw wrong proposals, clear failures,
timeouts and incomplete telemetry. One actual model attempt/backbone pass is the
limit; pure helpers do not erase evidence of a violation. Frozen first-encounter
qualification disables promotion and remains separate from calibration, admitted
replay and chronological learning. Supplied-contract tests cannot qualify a model.

The site backend owns reviewed Cosmos conditional-write and one-logical-table /
one-partition transactional batches. Claim, receipt, journal and outbox require an
atomic aggregate; profile/character projections use durable idempotent handoffs.
Dependent packages consume reviewed released contracts. No local publication or
alternate production deployment is permitted.
