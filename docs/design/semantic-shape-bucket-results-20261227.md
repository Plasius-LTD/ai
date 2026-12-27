# Causal shape buckets: complete measured comparison

Task ai#72 / ai-game#154 / Story site#2614 / Feature site#2606, under TDR0012.
All actor flags remain off. This is known public interpretation-only evidence;
the failed semantic model and full Digital Actor suite are not qualified.

Both declared 60-case probes completed before the separately declared full
comparison. Both preserve all raw score vectors, all 11 field decisions and
complete intents exactly, with the same 58/60 gold correctness and zero misses.
Shared p95 is 114.733 ms for bucket32 and 125.692 ms for bucket64. Select the
smaller/faster bucket32 for the declared full population; no gold-based repair.

The full bucket32 execution completed all 3,000 original requests in order, with
3,000 observed backbone forwards, zero errors and zero unknown forward counts.
An independent check verifies every ID, complete packet, gold field/intent,
raw score vector, field decision, intent, token-accounting value and raw hash.
All 3,000 score vectors are exactly equal to the unpadded G control, maximum
absolute difference zero. No warmup, retry, cached-score substitution, changed
model weights, precision, prefix, output default or repair.

| Observed interpretation metric | Unpadded G | G + bucket32 |
| --- | ---: | ---: |
| Complete exact intents / 3,000 | 2,692 | 2,692 |
| Wrong raw ACT proposals | 304 | 304 |
| Clear requests wrongly waiting | 4 | 4 |
| Deadline misses | 983 | 0 |
| Exact and on time | 1,834 | 2,692 |
| p50 | 138.610 ms | 132.684 ms |
| p95 | 830.459 ms | 139.915 ms |
| Maximum | 3,705.905 ms | 151.622 ms |
| First cold request | 129.832 ms | 124.439 ms |

The complete request encoding and query maps stay unchanged. The model receives
future zero tokens after every query, rounding its tensor length to 32-token
boundaries. Encoded text totals 3,365,899 tokens; 42,005 padding tokens give
3,407,904 processed tokens, about 1.25% extra. Processed lengths are 1,120–1,184;
zero generated tokens. Each processed count requires a returned model forward
with an observed count of one; all 3,000 meet that condition.

All runs are shared-resource observations. Original G observed up to four other
candidate processes; the full bucket32 run observed zero. Process metadata does
not establish GPU activity, and resource conditions were not held identical.
Therefore do not attribute the entire timing difference solely to padding,
claim an exclusive benchmark, or extend this interpretation-only result to a
catalogue/target/confidence/authority host SLA or concurrent production load.
The evidence supports bucket32 as a promising research serving configuration
with exact observed score preservation; native host/load qualification remains.

## Bound evidence and unchanged release gates

Prefix study `ebce13a653eebcd912f0143f5ad0a77b7340cb7ae87c94f270def0f3af39eef1`;
prefix evidence
`a28eeb27fadebbfcc893cf8914349c2eb5433cebb5369503ee6d36e6292495c9`.
Full study `0c6f15c3781edd49cf4fbaa8393bb6eff4a8558cadba36962c9ed0e25668bf95`;
full raw `e0199292ee4c37bac36902b457039b2ff9121edb8af75459ff5c091d7f7cae41`;
full analysis `2d59de3de4138562a4b675cf8f2c557d85d50235c9c56077cf50049fe095c769`;
full evidence
`9a71385e3b42d1784ae4139f6fca5390104f7d7fe3377a93896033097c9331ce`.
Checkpoint remains G's
`3697fe7ab3313949f77db95098d44fbafc876776e4fd11a60217830efafe9133`.
Artifacts remain under output/semantic-shape-buckets-v1/{execution-1,full-1}.
Source integrity and owned cleanup passed; every old failed epoch stays intact.

Source f829fe7 passed exact CI, CodeQL, artifact and patch checks before model
execution; the full declaration 244ecb1 changes documentation only. Latest local
source validation is 229 TypeScript + 108 CPU tests, real combined LCOV 94.36%
lines / 85.38% branches / 93.86% functions, every changed executable present;
types, lint, dual build, package policy and runtime audit all passed. Later result
commits change docs only; their exact post-push CI still requires verification.

All four stored runtime/services/knowledge/world-continuity flags were freshly
read disabled by default and targeting, with 0% rollout. No paid provider, voice,
world action, publication, merge or rollout. No private bank or confidence fit.
The independently calibrated >=90% complete-binding threshold, full 250 ms,
100%-exact-clear and zero-wrong raw action/target/dispatch requirements remain.
The 304 wrong proposals and four withheld clear requests still block release;
resource identity, prohibitions, conditions and target/strength binding need the
next semantic improvement. Timing success does not turn 89.73% accuracy into a
calibrated confidence score or complete model qualification.
