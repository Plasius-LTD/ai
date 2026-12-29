# ADR0016: Explicit field routing for experimental scorer heads

- Status: Accepted for an isolated experiment, not model acceptance or rollout.
- Date: 28 December 2026.
- Work: ai#72 / ai-game#154, support ai#93; Feature site#2606 / Story site#2614.
- Related: ADR0014 research isolation, ADR0015 exact-state experiments; TDR0029.
- Inherited flag: harmony.actor.services.enabled. All four actor flags remain off.

## Context

The current model uses one scalar MLP head for every candidate of every semantic
field. Completed input controls fail differently: mentions3,000 reaches2,739exact
with164wrongACT/60withheld/37other; direct queries reach2,354 with622wrongACT/24withheld.
Direct queries reduce exclusion-field errors but severely damage mode/flow, while
mentions add condition errors. Added-data4,500 remains the best complete result,
2,889exact,93wrongACT and18withheld. None qualifies. These observations motivate a
capacity/interference hypothesis; they do not establish its cause.

## Decision

Permit an explicitly declared research scorer profile with one independent128-wide
MLP per supplied semantic field and the unchanged shared Qwen0.5B backbone/LoRA.
The host routes query representations using field IDs from packet group metadata.
Routing may inspect only group IDs, choice counts, ranges and padding validity;
never expected labels, request meaning, candidate scores, accepted actions or
confidence. It must support variable candidate counts and field-group permutations.
Unknown/missing/duplicate field IDs and inconsistent ranges reject before inference.

Keep one observed backbone call and score every choice. Use the original query and
context encoding, original per-group cross-entropy and original optimizer. This is
an architectural experiment, not an identical-maths control. Preserve all older
profiles, source trees, declarations, encoder bytes and saved artifacts unchanged.
No per-request expert selection, answer masking, score fusion or output repair.

Bind the new head geometry, field-ID vocabulary and host metadata policy into the
source/config/profile and full-state contract. All trainable parameters, optimizer
moments and actual PRNG state must be saved and compared exactly. Existing frozen
factory/admission/source/weight validators remain authoritative; new code supplies
explicit adapters rather than mutating shared module globals or origin guards.

## Consequences and validation

Independent heads increase parameters and head compute; measure actual latency
instead of assuming it stays below250ms. CPU preparation loads no model. Require
requirements-first tests, actual combinedLCOV>=80 with every changed source present,
exact pushed-source CI and a separate real50/25+restore+25 proof before fresh training.
The expected new trainables are56existing LoRA tensors plus44head tensors (100),
with200moments and one PRNG key; verify actual counts and every shape/dtype/key.
Old profiles remain60parameters/120moments. Missing tensors never receive defaults.

All original3,000 requests/golds/knowledge/menus and accuracy checks remain. Keep
independently calibrated90%complete-binding confidence and the full250ms deadline.
Known public development is not independent held-out/full30,000/native-host
qualification. No model acceptance, package API/publication change, provider/voice/
world action or rollout follows from this decision.
