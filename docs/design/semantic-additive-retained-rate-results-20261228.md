# Additive retained-rate model results, 28 December 2026

Task ai#72 / ai-game#154, Feature site#2606, Story site#2614; TDR0022/TDR0024.
All actor flags off, >=90% confidence, full250ms and accuracy checks unchanged.

Source663f161 passed [CI52318055783](https://github.com/Plasius-LTD/ai/actions/runs/52318055783)
before real model use. Its own unmodified original50 versus25+restore+25 proof
passed, including every loss/batch/clipping record and all60parameters/120moments/
PRNG with deliberate pre-restore perturbation. This validates continuation, not
semantic accuracy. Fresh training starts from the original base, using the existing
15,000-row additive corpus at retained0.0001, no input prefix. Keep every original
12,000G row byte-for-byte and append3,000authored binding examples; development
bytes/golds/menus/knowledge remain unchanged. Same original factory/query/maths,
batch4/seed17, other optimizer fields and fixed3000/4500/6000horizons.

| Updates | Exact/3,000 | Wrong ACT | Withheld clear | Other nonexact | Late/errors |
|---|---:|---:|---:|---:|---:|
| 3,000 | 2,787 | 183 | 30 | 0 | 0/0 |
| 4,500 | 2,889 | 93 | 18 | 0 | 0/0 |

At3,000updates: fixes85 of the original144errors,
leaves59 and introduces154new regressions.
Of the prior60, fixes43 and leaves17.
p95=135.481542ms,max=145.129834ms.
New physical training updates3,000; historical prefix0.
Weights SHA:3f1617fda406b9ce1d3226aa99454cc807eeb3c80649863a75d280e04a34a196.
Raw SHA:b65a00013b3b37c39018f60b9815163a0bbe0caf0e1dc3a59a99318309044103.
Evidence manifest SHA:886fdb60fc6ac1bf513df1274fad15d7a6c010add0d952b6dafc2e6e4de230ac (38 files).

At4,500updates: fixes115 of the original144errors,
leaves29 and introduces82new regressions.
Of the prior60, fixes52 and leaves8.
p95=135.574667ms,max=145.664333ms.
New physical training updates1,500; historical prefix3,000.
Weights SHA:55e01cbfeccc12f2e608c5c701a1dd741def51d80e325e250044702374d46f83.
Raw SHA:afd17ac8ade5a7ddd6ee87f87bd7a5b291c039982aa637897c03a060e6037a85.
Evidence manifest SHA:cef7790e0ec77d6d0cec3eebc7256348662afdac61ce5d18b1cd03afedc9563c (34 files).

Completed stages account for4,500 new physical training updates and6,000 actual inference forwards.

Every original packet, gold, menu and knowledge context remains unchanged; the
independent audit checks unique IDs, every raw IR/gold comparison, original144,
prior60, new regressions, field errors, actual forwards and elapsed/timeout counts.
Every batch ID matches the declared15,000-row additive training plan. Every stage
listed above completed all3,000requests and passed both guards with exit0,
sourceIntegrityAfter:true and cleanupSucceeded:true. No partial result selection.
Only complete failed prior stages permit declared full-state continuation.

Actual tokenisation/padding/scoring/selection/IR assembly stays inside
the unchanged request timer. Raw original packets and actual token/padding counts are recorded separately;
no truncation. Measurement scope is semantic
interpretation, not the catalogue/target/native-host dispatch SLA. Confidence and
binding remain null, independentSamples0/qualified:false. No warmup, hidden retry,
score cache, output repair, defaults remapping, phrase rule or private-bank use.

Known public development is not fresh held-out/full30,000catalogue/native-host or
independently calibrated complete-binding confidence qualification. Retained J
remains an unqualified reference with2,856exact/144wrong, including60regressions;
do not promote a failing stage. Other prepared controls have separate source/data/
profile/proof identities and wait for complete owned cleanup. PR92 remains draft;
Tasks72/154/93 stay open. No provider/voice/world action, merge/publication/rollout.

Local evidence: semantic-intent-ai/output/semantic-additive-control-v1.
Outer file SHA:45f40c242b536555287328e2250d11cd26d63bcb4f0a73b5fecf11005a510a4c.
Proof SHA:c5ad826c51fdbcb9e64457d67b79e6300da917d257ddd1952306e802fdf4bca4.

At4,500the model remains rejected for use despite exceeding the original6,000-update
reference by33exact cases. It fixes115of144original errors, leaves29and adds82new
regressions;52ofprior60fixed,8remain.93wrongACT and18withheld clear requests fail
acceptance. Both guards/full-case audits passed before exact-state6,000continuation.
No6,000quality result is claimed. Total new physical training through4,500is4,500,
not the sum of logical horizons. All accuracy/confidence/deadline/actor flags stay.
