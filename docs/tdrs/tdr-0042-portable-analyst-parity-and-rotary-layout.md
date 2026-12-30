# TDR0042: Separate model parity, language and graph layout investigations

Task ai100; Story site2614 / Feature2606. All actor flags OFF. User authorizes
release preparation plus continued fixes, preserving90% calibrated complete
binding, full250ms clock, <=1e-4 score parity and all accuracy requirements.

Preserve v3 bytes, original models and3000+48 frozen cases. No test-derived
training or tuning. Fresh48 is now exposed diagnostic data, not calibration.
Paired original MLX evaluation and layer comparisons must distinguish export
errors from existing language generalization failures. CPU rounding simulations
are not MLX evidence or proof of the source of final score drift.

The v3 graph contains6448nodes, including1200Slice/408Concat/384Neg. Declare
an independent graph-layout candidate grouping rotary position arithmetic by
projection before head slicing. Apply the same per-head half rotation, signs,
cos/sin frequencies and float32 arithmetic. Do not fuse attention, change
weights, LoRA, sequence/menus or mathematical attention. Preserve old graph
construction by default; use an explicitly injected optional projection hook.
Test synthetic vector equivalence and graph structure first; actual GPU field/
score parity with v3 and full original correctness/deadline checks remain gates.
Record cold versus subsequent requests with no hidden warmups or cached scores.
This candidate addresses graph overhead only and does not claim to fix MLX
precision or language errors. Stop/admit no gameplay from late diagnostics.

Source CI/coverage must pass before model/session execution. Preserve current
single-pass scope4096tokens/256queries and GPU-only execution. Site-owned
qualified model selection, released owner adapters and actual hosted CD remain
separate release prerequisites. No credentials/models/data in public artifacts.
