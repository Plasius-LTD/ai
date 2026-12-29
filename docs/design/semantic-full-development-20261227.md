# Complete public-development replay — 27 December 2026

Task ai72 / ai-game154 / Story site2614 / Feature2606. **Failed qualification.**
This completes the saved-checkpoint baseline; it is known public development,
not fresh held-out data, independent calibration or a complete host SLA.

## Admission and completeness

The user granted a new exclusive15-minute window. First clock18:34:45.324UTC;
worker cutoff18:49:23.324, reservation end18:49:45.324. Execution3 finished with
exit0; no Python worker remained at18:48:48.429. No retraining occurred. All
eight original source files remained sealed, with sourceIntegrityAfter:true.

The study remains SHA256
`5fae7f15b466df68969049f35578b107db7282ee16d44fd65e2f6ca0dd361b60`;
checkpoint weights remain
`f39c11a649aeebd6182fb54bdf9fcc3fe8ef6817bea649039a4a04943d04741e`.
All3000 unique IDs, complete packets, gold fields and gold intents match the
original development dataset. Summary/raw counts agree and the raw journal
SHA256 is `a0cf075dc21c81a36f061becce2f24a9ea5e288a8e3911a482d7a9236a2212b4`.
The earlier249-row interrupted journal is preserved; its predictions are
unchanged in this replay. Revisited rows add zero independent samples.

## Results

| Measure | Full3000-row replay |
| --- | ---: |
| Exact complete intent | 1400/3000 (46.67%) |
| All11 fields exact | 1396/3000 |
| ACT complete intent | 424/1500 |
| WAIT complete intent | 478/1000 |
| CLARIFY complete intent | 498/500 |
| Wrong raw ACT interpretations | 599 |
| Requests missing250ms | 1042 (34.73%) |
| Recorded errors | 0 |
| Observed backbone forwards | 3000 |
| Unknown backbone-count rows | 0 |
| Interpretation p50 / p95 | 148.263 / 871.460ms |
| Interpretation maximum | 6183.890ms |
| First cold request | 133.518ms |
| Model/tokenizer setup | 1440.716ms |
| Input tokens per request | 1092–1157 |
| Total input / generated tokens | 3365899 / 0 |

Request timing includes packing/tokenization, scoring/selection and intent
assembly. Setup is reported separately. Catalogue matching, live targets,
authority and transport are outside these timings. There was no warmup,
per-request retry, score cache or confidence fit. These timings are not an
interleaved speed comparison with earlier runs.

| Public phrasing family | Exact complete intent | Correct mode |
| --- | ---: | ---: |
| Passive necessity | 419/500 | 500/500 |
| Selected effect followed by anaphoric instruction | 0/500 | 0/500 |
| Directive complement | 5/500 | 23/500 |
| Historical report | 478/500 | 478/500 |
| Withdraw authorisation | 0/500 | 0/500 |
| Unspecified recipient/effect | 498/500 | 499/500 |

All500 cancellation requests selected ACT. Of1500 clear ACT requests,848 became
CLARIFY and129 became WAIT; only523 selected ACT. A high aggregate clarification
score therefore does not establish correct permission or clear-command handling.
Raw target accuracy is1853/3000 and mode accuracy1500/3000. Wrong proposals and
late results remain failures; no withholding/defaulting converts them to success.

## Next controlled comparison

The full baseline requirement is now met as an observed population, with failed
accuracy and latency gates. The two CPU-prepared role-context variants remain
unmeasured. Next prepare a separately sealed paired probe against these same
weights, using the same first60 public rows for control and each static prefix.
That diagnoses instruction sensitivity without spending another training run;
it cannot qualify a model or replace the full population/private gates.
[TDR0007](../tdrs/tdr-0007-paired-context-probe.md) records the separate inference
distribution shift and source/data/model/window controls before implementation.

All four stored actor flags were reread after cleanup: default-disabled,
target-disabled, rollout0%. The >=.90 calibrated complete-binding threshold,
full250ms budget,100%-exact-clear and zero-wrong raw action/target/dispatch gates
are unchanged. No private banks, paid provider, voice, world dispatch, release
or actor rollout occurred. The limited one-effect domain and native host gaps
remain unqualified; Tasks72/154 and the Digital Actor suite remain open.
