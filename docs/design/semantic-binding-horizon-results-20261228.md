# Full intermediate binding-horizon result, 28 December 2026

Task ai#72 / ai-game#154, Feature site#2606, Story site#2614. TDR0016 fixed
4,500 updates before execution; only that horizon changes from TDR0015's
binding curriculum. Same base, seed17, batch4, learning rate0.0001, architecture,
public data, query, optimiser, evaluator, bucket32 and original3,000case golds.
All actor flags remain off. No provider, voice, world actions or release.

Source dd9b1adf1ffa02e196c56a3e5c3fdb35fdd2fd1f passed
[CI52274992015](https://github.com/Plasius-LTD/ai/actions/runs/52274992015) before
model use. Training completed every4,500update, one observed forward per batch;
batch IDs exactly match the retained control's first4,500. Training and full
scoring guards both finished exit0, sourceIntegrityAfter:true, cleanupSucceeded:true.
Shared-resource observations never vetoed other processes. The separate clock
observer closed before evidence was sealed; no guard was relaxed.

| Measure | Result |
|---|---:|
| Original public requests scored | 3,000 |
| Exact intent | 2,783 |
| Wrong ACT proposals | 190 |
| Withheld clear requests | 26 |
| Other nonexact responses | 1 |
| Late/error rows | 0/0 |
| Actual inference forwards | 3,000 |
| Fixed of original144 / remain | 77/67 |
| Fixed of prior60 regressions / remain | 41/19 |
| New regressions against retained baseline | 150 |
| p50 / p95 / max interpretation ms | 130.5971/145.4524/161.8942 |

Reject:217nonexact responses versus144 in the retained2,856/3,000baseline.
Fixing a subset does not satisfy unchanged zero-wrong/clear-request accuracy.
No confidence fitting or promotion; >=90% confidence and full250ms host deadline
remain requirements. Timing covers semantic interpretation only, not full host
resolution/dispatch. Reusing the public development population is not fresh
held-out evidence or full30,000catalogue/native-host qualification.

Primary field errors: resource120, forbidden59, strength34, target32, mode27;
these counts overlap. Independent artifact audit checks all original packets,
golds, IDs, full-population completeness, raw equality indicators, actual forwards,
processed-token accounting and deadline/error counters. It never repairs outputs.

Local immutable artifact root: semantic-intent-ai/output/semantic-binding-horizon-v1/execution-1.

- Study SHA256: 2fcd1f658a78f3ec159311dbe27e6ff0758410f961770ec8234627cca2942e6d
- Weights SHA256: 397a2dfac42d0ce26cbb0cdf8878d1305b4598b7b85f4b7025d86afbbd2e7ba7
- Evidence manifest SHA256: 16821aa26831213416932458bafbd9d33d4669951725aefa7e1defc89e574e51 (29files)
- Raw SHA256: 9dac9664d4293ade1bbffc0c3cea511254173e6be8594d63568912976eb998de

Keep PR92 draft and tasks open. The predeclared G-data rate0.0002 candidate is
separately sealed; no result is claimed here. Full-state tooling under ai#93
must pass source CI and real exact-continuation parity before it is used.
