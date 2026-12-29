# Retained/compositional language: complete Factor G results

Task ai#72 / ai-game#154 / Story site#2614 / Feature site#2606. Unqualified known
public development; all actor flags remain off and PR#92 stays a held draft.

Both fixed training and full evaluation completed with source integrity and
owned cleanup. Training verified all 3,000 updates, 12,000 distinct row IDs,
the exact control batch plan, 44 supervised decisions and one observed backbone
forward per batch. All 18 sealed source files and the saved checkpoint match.
Other candidate processes were observed without blocking work: maximum three
during training, four during evaluation. Their GPU activity was not measured.

All 3,000 original evaluation IDs, complete packets, gold fields and gold intents
were independently verified. Every per-request token count matches the control.
There were 3,000 observed forwards, zero errors and zero unknown forward counts.
No warmup, retry, cached-score substitution, private bank or confidence fit.

| Complete semantic intent | Control B | Factor F | Factor G |
| --- | ---: | ---: | ---: |
| All 3,000 | 1,400 | 1,794 | 2,692 |
| Passive necessity / 500 | 419 | 433 | 386 |
| Effect reference / 500 | 0 | 383 | 394 |
| Indirect order / 500 | 5 | 427 | 412 |
| Historical report / 500 | 478 | 36 | 500 |
| Cancellation / 500 | 0 | 15 | 500 |
| Unspecified request / 500 | 498 | 500 | 500 |
| Wrong raw ACT proposals | 599 | 736 | 304 |
| Deadline misses | 1,042 | 1,028 | 983 |

G is 89.73% exact overall, with all 11 fields exact on the same 2,692 cases.
Active complete intents are 1,192/1,500; WAIT 1,000/1,000; CLARIFY 500/500.
Four clear active requests wrongly select wait, in addition to the 304 wrong raw
ACT proposals. Only 1,834 cases are both exact and on time. This fails the
unchanged 100%-exact-clear, zero-wrong and full 250 ms requirements.

Compared with B, 1,362 cases become exact and 70 lose exactness. Compared with F,
1,105 become exact and 207 lose exactness. Retaining and composing training
surfaces fixes the observed authority/uncertainty regression; active binding is
still unreliable. Per-field errors include resource identity 111, prohibitions
96, conditions 73, target 26 and strength 25. Cases can have several errors.

These are six already exposed complete constructions repeated across varied
semantic parameters, menus and character-known contexts. Cancellation/history
500/500 does not mean 500 independent phrasings or broad language qualification.
No unseen-spell/effect, private held-out, independently calibrated confidence or
full 30,000-action host claim follows from this one-effect pilot.

Shared interpretation p50/p95/max is 138.610/830.459/3,705.905 ms; first cold
129.832 ms, load 1,125.868 ms. Input is 1,092–1,157 tokens/request, 3,365,899 total,
zero generated, identical per request to B. This is complete interpretation
tokenization/scoring/selection/IR assembly, excluding catalogue/target/confidence/
authority host work. No exclusive benchmark or causal timing gain is claimed.

## Evidence and follow-up

Study `dea38d4f01b7d032ea4b707ff9731109b77b9fc92fdaa7aceadaa91dbe3e57a4`;
corpus `dc2f86bc60738b5950ee55bbdf333f8633f64f6724a154adc8811aaaafa5a117`.
Weights `3697fe7ab3313949f77db95098d44fbafc876776e4fd11a60217830efafe9133`;
metadata `d25ffb1a2506592094038741324ac4eda0e902cb6ecc308db2214f9ee761fe53`.
Raw `ac69a6f4e6a41734e4c7e823cacc7276b34a3a9c96dbd60f3fa02b71c6506acd`;
analysis `b6bc1626e53ae598321cba04a4f82571a30897020fc3a12347c762a064f58e8c`;
evidence `2f540e5edfea1332669821e5ed34872675d0bc127158ff2f6a97ba36fe8a353e`.
Artifacts remain under output/semantic-retained-trial-v1/execution-1 and source
paths are detached/locked at 38f2cc9. All earlier failures remain preserved.

[All three parameter blends](semantic-parameter-blend-results-20261227.md) fail
to improve recognition. Both initial shape-bucket probes preserve every score
and decision on the same first 60 cases; the separately declared full bucket32
comparison is running. It changes timing only, not these semantic shortcomings.

Keep the independently calibrated >=90% complete-binding threshold, full 250 ms
deadline, exact-clear and zero-wrong proposal/dispatch gates. No actor activation,
paid provider, voice, world action, package publication or rollout. Model,
Tasks#72/#154 and the Digital Actor suite remain unfinished.
