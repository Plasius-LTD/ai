# Full completed-model combination results, 28 December 2026

Task ai#72 / ai-game#154, Feature site#2606, Story site#2614; TDR0020.
All actor flags remain off. None of these combinations qualifies; retain the
2,856/3,000 exact baseline and its 144 wrong proposals, including 60 regressions.

Source cf03737 passed [CI52307582622](https://github.com/Plasius-LTD/ai/actions/runs/52307582622)
before any combination executed. Both parents completed 6,000 training updates
and all original 3,000 evaluation requests with source/clock/time/owned-cleanup
guards. The retained parent uses rate0.0001, the other rate0.0002, with identical
original G data bytes, base, query, architecture, batch4/seed17 and other optimizer
fields. Their complementary public correct cases justify the predeclared trial,
not a per-request selection rule: retained-only237, rate-only75.

All three fixed parameter interpolations ran serially over every original
request/gold/menu/knowledge context, with one actual backbone forward per request.
They are **untrained parameter interpolations**, not merged training histories.
The existing float32 weighted sum then original dtype retains LoRA factor cross
terms. No score fusion, per-request routing, output repairs or cached predictions.

| Retained/rate weights | Exact/3,000 | Wrong ACT | Withheld clear | Other nonexact | Late/errors |
|---|---:|---:|---:|---:|---:|
| 75/25 | 847 | 1,750 | 0 | 403 | 0/0 |
| 50/50 | 1,221 | 1,290 | 0 | 489 | 0/0 |
| 25/75 | 2,796 | 199 | 5 | 0 | 0/0 |

75/25: fixes 27 of the original144, leaves 117,
and introduces 2036 new regressions. Of the prior60, fixes
18 and leaves 42.
p95=136.416041ms,max=153.964875ms; 3,000 actual forwards.
Raw SHA:07487b16b812e5176efc5e520a8711a90d5944b0fe9d04d5326644c2f0356d59.
Evidence manifest SHA:bb6f9faf0e95f6e679a719195e7e81f81ca34b038d2a618763f21b679e72cf7d (10 files).

50/50: fixes 54 of the original144, leaves 90,
and introduces 1689 new regressions. Of the prior60, fixes
36 and leaves 24.
p95=135.689000ms,max=143.313958ms; 3,000 actual forwards.
Raw SHA:83848b303f7c47eb5a21c8455dd96b45029db094942f5c7ab0675c07262db37f.
Evidence manifest SHA:c0c87778202106e5f326bf3f478c4cc752f286e0029d159e7d3d2e1957f781ea (10 files).

25/75: fixes 75 of the original144, leaves 69,
and introduces 135 new regressions. Of the prior60, fixes
44 and leaves 16.
p95=136.271958ms,max=149.128875ms; 3,000 actual forwards.
Raw SHA:34709dc5bb2649921fdce9ce415f8c4aa841f9bfcd1861daea80820d8bb03504.
Evidence manifest SHA:1a0aa1f0c8d5ede5f2a7ea611099c5a95cc4a4b9488419d30f97c4001dfa9ad6 (10 files).

Study SHA:944ab1768142f0aa250cd8cc0b6e861c3a6920d561cbccd5c730ed53517b6187.
Retained weights SHA:7b43d1d454c47e6b89807d8a77fbb450a8cd689133ce6f090793197a7bbb4fb5.
Rate weights SHA:50f66a1d813bdda45494186692d872e2051da0d2ad6b1cb0897401d8c3d4d841.
Local evidence: semantic-intent-ai/output/semantic-completed-blends-v1/study-1,
including all raw rows, independent case audits, guard receipts and manifests.

Every guard finished exit0/sourceIntegrityAfter:true/cleanupSucceeded:true. All
9,000 requests executed; no partial selection, warmup, hidden retry or score-cache
substitution. Deadline remains full250ms; measured scope is semantic interpretation,
not catalogue/target/native-host action dispatch. Confidence and binding remain
null, qualified:false, independentSamples0. Observed accuracy is not calibrated
confidence. Keep >=90% independently calibrated complete-binding confidence,
100%-exact-clear, zero-wrong proposal/dispatch and all other accuracy gates.

No model is promoted. PR92 remains draft; qualification tasks stay open. Known
public development is not fresh held-out, full30,000catalogue or native-host
qualification. No private-bank prediction, confidence fit, provider/voice/world
action, merge, publication or rollout. TDR0021 separately tests matching existing
static role definitions during both training and inference; these failed blends
provide no evidence of its eventual result.
