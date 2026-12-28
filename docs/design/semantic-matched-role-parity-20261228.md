# Matched field-role training parity, 28 December 2026

Task ai#72 / ai-game#154, support ai#93, Feature site#2606, Story site#2614;
TDR0021 and ADR0015. All actor flags remain off; 90%/250ms/accuracy unchanged.

Source2690eae passed [CI52313609287](https://github.com/Plasius-LTD/ai/actions/runs/52313609287)
before model execution. The real pinned MLX runtime completed the explicitly
labelled **profiled-loop uninterrupted50 reference**, fresh25, then25+restore+25.
Each worker ran serially after all three completed TDR0020 parameter combinations
had passed owned cleanup. These are training compatibility samples, not intent
accuracy samples or a calibrated model qualification.

The same existing field-context.v1 static definitions prefix structured context
in training and inference. Original packets/golds/knowledge/menus, base, original
factory/maths, G data, query, batch4/seed17 and optimizer0.0001 stay unchanged.
The immutable original runner has no profile hook: this new-loop reference is
deliberately distinguished from the preserved unmodified unprofiled control.

The comparison passed, and an independent CPU artifact audit confirmed:

- All50 loss, batch-ID, forward-count and clipping records match exactly.
- All60 final trainable parameters,120 optimizer moments and the saved PRNG key
  are byte-identical between uninterrupted and resumed execution.
- Exactly100 new physical training forwards executed across the three workers;
  the resumed run's25-row historical prefix is not counted as new compute.
- Each worker finished exit0 with sourceIntegrityAfter:true and
  cleanupSucceeded:true under the unchanged shared10minute cap and strict guards.
- Deliberate PRNG perturbation preceded restore; the snapshot restores its saved
  current key, rather than resetting the initial seed.

Outer study SHA:f523e1b57e20c5dde91b23955a3f36e7d3b7ba0bef16d0898fbb4b0855aaca0e.
Profile text SHA:ef0099560a8f59c9efc7c89db4d273240ede771fd72904bca20ecc0bd8960b1d.
Proof SHA:6253feb4571746a4aaf92c0d6c45587c7a5ab1cea14981bc8922c87ec939bfd8.
State SHA:e26d3fccc1a3d215b6f86e992c791c40c3bdc1af04225cd8043382c45af990bb.
Weights SHA:5cb232649ecd93a6b144665084da8674f040d82f154848806c243d69fcd6c28a.
Local evidence: semantic-intent-ai/output/semantic-role-training-v1, including
compat-reference-1, compat-part-1, compat-resumed-1, parity-1.json and the independent
compatibility-audit.json. Prior failed/unprofiled receipts remain untouched.

This proves exact continuation for the profiled training path. Candidate training
starts fresh from the original base only after this proof; no parity checkpoint
is promoted into an action model. Each selected fixed3,000/4,500/6,000horizon still
requires all original3,000 evaluation requests, full timing, original144/prior60
cohort audit and source/owned-cleanup evidence before continuing. No partial model
selection, output repair, score cache, warmup, hidden retry, confidence fit or
private-bank prediction. IndependentSamples0/qualified:false throughout.

No candidate accuracy is claimed by this report. Public-development success would
still require fresh held-out, full30,000catalogue, native-host and independent
complete-binding confidence qualification. Keep PR92 draft and all actor flags
disabled/default-disabled/0%; no provider/voice/world action, merge, publication
or rollout.
