# Exact real training continuation, 28 December 2026

Task ai#93 / Feature site#2606 / Story site#2614, ADR0015/TDR0018. All actor flags
off; semantic confidence/250ms/accuracy and resource guards unchanged.

Corrected source54692711790eb142c3045fada07fad8300824f4d passed
[CI52295406930](https://github.com/Plasius-LTD/ai/actions/runs/52295406930), CodeQL,
public integrity and patch checks before model use. The first failed sentinel
attempt remains preserved; this is a fresh source identity and fresh workers.

Three workers ran serially on the same pinned G corpus/base/query/rate0.0002/
batch4/seed17: original50, new25, exact restore plus25more. Each had the unchanged
10minute shared cap. All three strict guards finished exit0 with source integrity
and owned cleanup true. Other process observations never vetoed work.

| Required equality | Result |
|---|---|
| All50 losses and batch IDs | Exact |
| All50 clipping norms/scales | Exact |
| Observed training forwards | One per executed update |
| Final60 trainable parameters | Byte-identical |
| Both AdamW moments for all60 parameters | Byte-identical |
| Actual training-thread PRNG | Byte-identical after perturbation and restore |
| Final original/resumed weight files | Byte-identical |

100new physical training forwards total:50original+25part+25resume. The resumed
journal additionally retains25historical updates with their source provenance;
these are never counted as fresh physical work. The original control's final
loss1.0486197471618652 and weight file also reproduce the preserved first control.

The comparison checks complete bound snapshots/receipts/trajectories, not only
final loss. A separate CPU artifact audit verifies all file seals, exact tensor
inventory, all50loss/batch/clipping records, parameter/moment/PRNG state and
physical/history counts. It never loads a model, chooses an answer or repairs
outputs. The whole safetensor byte equality includes all181state tensors.

Local immutable evidence root: semantic-intent-ai/output/semantic-durable-rate-v2.
- Outer study file SHA:7b2b0a3b76b925fdfdca279a9b1f50033fb141f63d1c62131e0c1d184a2c5477
- Parity proof SHA:009e58e704b9e928b2c490badb50bdfdd46710e20dd706a04c0f591da62dd406
- Complete tensor-state SHA:6493040784e520fdf9f855b3a4efd90f393b5669e10e24e051d4ddba0d76f7cf
- Final model SHA:b9bcaaa6b046eff03ed70c4feec05f608d444b97db8f8c9a06530c5586c406ff

PASS for exact continuation on this pinned runtime/architecture only. Independent
samples0, qualified:false. No inference accuracy, calibrated confidence, full
catalogue, native host latency, release or Digital Actor completion is established.
This unlocks the separately predeclared G-rate3,000-update stage and its full
original3,000-request evaluation. Predeclared4,500/6,000extensions require complete
prior evidence. The additive corpus needs its own real parity before any use.
