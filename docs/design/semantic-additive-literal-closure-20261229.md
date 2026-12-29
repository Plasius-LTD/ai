# Completed additive/literal evidence and next control

Reported 29 December 2026 UTC. Tasks ai#72 / ai-game#154, support ai#93;
Feature site#2606 / Story site#2614. TDR0032 is complete. All actor flags off;
90% independently calibrated confidence, full 250 ms deadline and accuracy checks
remain required.

The best complete public-development result is the retained additive corpus with
literal-mentions.v1 at 6,000 updates: 2,963 exact, 37 wrong proposals and no withheld,
other nonexact, late or error rows. It fixes 139 original failures, leaving five;
all 60 prior regressions are fixed, but it introduces 32 new regressions. Its p95
is 162.210709 ms and maximum 177.392833 ms. Remaining overlapping field errors are
resource15, strength10, forbidden8, target2 and condition2. No model qualifies.
See the [complete staged report](semantic-additive-mentions-results-20261228.md)
and [paired static-role report](semantic-additive-index-results-20261228.md).

Both studies passed separate real 50 versus25+restore+25 continuation proofs before
fresh training. Every loss, batch and clipping record matches, and all60parameter/
120moment/PRNG bytes match after deliberate perturbation. Each proof executed100
new physical forwards and retained25historical records in its resumed journal.
The complete first stages selected mentions2,821overindex2,749 under the previously
declared allocation. Its fixed4,500/6,000continuations each completed all original
3,000requests. Training allocation never accepts a model.

Both controllers have completed successfully and released owned model resources.
Independent closure rehashes every artifact, verifies all training/evaluation
receipts and original audits, and makes the retained files read-only:

| Closed study | Files | Full evidence manifest SHA256 |
|---|---:|---|
| semantic-additive-mentions-v2 |196|`40bb7c5ad7434ede4e3379405030c36dce50195c5ddb1543f84addff58a0d470`|
| semantic-additive-index-v2 |120|`dda2e8ec2fe602eaf81197cb4db794fa191f64372e93d939e235ab63af1c0160`|

Each local closed-evidence-manifest.json binds every other file in that study;
the reports retain raw/weights/stage/proof hashes. No failed evidence is removed.

The next already-declared TDR0033 hybrid query control uses separately sealed
source5531fb1, its408passing local tests and exactCI52386306168/all six checks.
It completed its own real continuation proof, independently audited before fresh
3,000-update training:

- Proof SHA256: `b49b148ed57e406d4946c31c0ce3cc7990f4c48b8682332d3a8a8459130d848a`.
- Complete181tensor state SHA256: `9fd67ba03c56ad045e0ae00d5b5c6e4f8896804fdacc020ad96844c394d11d0b`.
- Proof weights SHA256: `c33ae7f21bdc2e787aeee29abc17ea81ee3f0c4bec06893e9619ca7c92cae68f`.

Every50loss/batch/clipping record and all60parameters/120moments/PRNG bytes match
after perturbation. This proof executed100new physical forwards; the resumed25
historical records are not new computation. All source/clock/time/owned-cleanup
receipts passed. It proves continuation, not model quality. The new candidate
starts from the original pretrained base; no completed failed model initialises it.

The full original3,000-request evaluation and independent case/token/batch/state/
timing audits remain required. Fixed cosine and learned-evidence controls remain
queued sequentially without owned GPU overlap. Other Python processes remain
observations. No warmup, hidden retry, score cache, phrase parser, gold-derived
mask, output repair, confidence fit or private-bank prediction. Known public
development is not fresh held-out/full30,000catalogue/native-host or independent
complete-binding confidence qualification. Confidence/binding remain null,
independentSamples0, qualified:false. PR92 remains draft and tasks open. No model
promotion, provider/voice/world action, merge, publication or rollout.
