# Public semantic-factor experiment — 27 December 2026

Task [ai72](https://github.com/Plasius-LTD/ai/issues/72), qualification
[ai-game154](https://github.com/Plasius-LTD/ai-game/issues/154), Story site2614,
Feature2606. **Failed qualification; no model or actor rollout.** This is public
development evidence, not fresh held-out accuracy or independent calibration.

## Execution and preserved controls

The user granted an exclusive 45-minute GPU window. First clock: 13:54:52 UTC;
the predeclared worker cutoff was 14:39:30 UTC, before reservation end14:39:52.
The guard stopped evaluation at the cutoff. No Python worker remained at14:39:41.
Only owned workers were signalled; no unknown process was interrupted or exempted.

Execution used the original frozen research source484e973, not a modified copy
from this integration branch. All eight sealed source files and the original
checkpoint metadata remained unchanged. The study declaration still says
resourceWindow:pending/qualified:false; the separate confirmed window supplied
resource authority for these executions only.

| Identity | SHA256 |
| --- | --- |
| Immutable study | `5fae7f15b466df68969049f35578b107db7282ee16d44fd65e2f6ca0dd361b60` |
| Sealed source closure | `164d49952cc8a41ac099c967284794feb20aa29450bbd822f19006fd489e04da` |
| Preserved 200-update control weights | `6e66b67a563d6262cd0d79d99c39af5fecba9507a3762fd372b2f1f77561bb13` |
| Completed 3,000-update weights | `f39c11a649aeebd6182fb54bdf9fcc3fe8ef6817bea649039a4a04943d04741e` |

ArmA compared eight public-development requests with the same original weights,
original query positions and right-padding to32-token buckets. Every raw score,
selection and assembled intent matched exactly: maximum score difference0.
Both arms remained0/8 exact complete intents. Encoded input1107–1140tokens became
1120–1152 processed tokens with9–21padding tokens. Control/padded p50 was
109.755/107.161ms; maximum244.412/189.873ms. This small correlated diagnostic
establishes compatibility only, with zero independent samples and no host SLA.

The first armB attempt stopped at173/3000 updates when an unknown candidate
process appeared. No checkpoint was written. Its identity does not establish
GPU activity; the conservative stop and all partial records are preserved.

The second immutable execution restarted from the original base. It completed
the fixed3000updates, batch4, seed17, unchanged optimizer/query and original batch
order prefix, then saved a checkpoint. Its first200 batches and losses exactly
match the control; its first173 batches match the interrupted attempt. All3000
updates recorded finite losses/gradient norms and one backbone pass. Mean update
time709.947ms; first/last100 mean training loss1.248727/0.039050. Training loss
does not establish accuracy, confidence or generalisation. No partial optimizer
resume or development-selected checkpoint was used.

## Retained public-development prefix

The full3000-row development pass started after checkpoint completion and stopped
at the resource cutoff after249 journalled observations, with no final summary.
The following CPU analysis compares exactly the same249 request IDs and gold
fields in the preserved control journal. Both are known public-development data.
All249 forwards completed without recorded errors; an interrupted in-flight
request is not fabricated as another observation.

| Measure | 200-update control, same249 rows | 3,000-update checkpoint,249/3000 rows |
| --- | ---: | ---: |
| Exact complete intent | 5/249 | 116/249 |
| All11 fields exact | 3/249 | 115/249 |
| ACT complete intent | 3/126 | 35/126 |
| WAIT complete intent | 2/82 | 40/82 |
| CLARIFY complete intent | 0/41 | 41/41 |
| Wrong raw ACT interpretations | 208 | 51 |
| Requests missing250ms | 77 | 66 |
| Interpretation p50 | 125.350ms | 130.421ms |
| Interpretation p95 | 876.200ms | 773.880ms |
| Interpretation maximum | 2125.687ms | 2033.780ms |
| First cold request | 138.302ms | 131.190ms |

These timing measurements come from different runs, not interleaved controlled
speed trials. Both prefixes encoded1094–1154tokens/request,279347total; one
backbone pass/request, zero generated tokens. Request timing includes packing,
tokenization, scoring/selection and intent assembly. It excludes catalogue,
live targets, authority and transport, so it cannot qualify the full250ms host
budget. No warmup, per-request retries, score cache or confidence fit was used.

## Specific failures and next gates

More exposure improved complete interpretation but did not solve authorisation
or generalisation. Of126 clear ACT requests,70 became CLARIFY and11 became WAIT;
only45 selected ACT. All41 cancellation requests incorrectly selected ACT.
Historical reports scored40/41 complete intents; unspecified-recipient requests
scored41/41. The distinct development phrasing families remain important:

| Public phrasing family | Exact complete intent |
| --- | ---: |
| Passive necessity | 34/42 |
| Selected effect followed by anaphoric instruction | 0/42 |
| Directive complement | 1/42 |
| Historical report | 40/41 |
| Withdraw authorisation | 0/41 |
| Unspecified recipient/effect | 41/41 |

The overall gain conceals regressions: raw target accuracy fell171→161/249,
duration231→179, mode158→126, while conditions improved94→210 and prohibitions
104→199. Do not promote the checkpoint from aggregate accuracy or training loss.
Cancellation, clear commands and role/target errors remain release blockers.

An evaluation-only execution3 is CPU-prepared with an exact eight-file copy of
the completed checkpoint and the unchanged study. Metadata verification passed
without importing model libraries. Resource authority is **pending**, so no new
model work starts after the granted window. Next, run the full3000 public rows
from that checkpoint under a new exclusive evaluation window, preserving this
first interrupted prefix; it is a replay, not a fresh bank. No retraining is
needed. Then assess the separately controlled query-role, training-derived
weighting and field-readout factors from TDR0002 before declared combinations.
Do not add cancellation/anaphora answer grammars or rewrite gold expectations.

The >=0.90 independently calibrated complete-binding threshold, full250ms,
100%-exact-clear and zero wrong raw action/target/dispatch checks are unchanged.
No private calibration/final bank was consumed, no confidence was fitted, and no
world action, paid provider or voice request occurred. The one-effect pilot
cannot qualify broader/multi-effect intents. All four stored actor flags were
reread after cleanup: runtime/services/knowledge/world-continuity each default
disabled, target disabled, rollout0%. Tasks and the Digital Actor suite remain
open; research PRs remain held and no package publication is implied.
