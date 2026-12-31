# TDR0046: Packed affine projection materialization

Task100 / Story site2614 / Feature2606 / Epic2602. All actor flags off.
Compare the original MatMulNBits affine-correction path with a separate graph
that computes blocked unsigned dequantization, adds the original affine bias,
and uses ordinary MatMul. Keep LoRA separate and unchanged. Standard ONNX
ReferenceEvaluator and independently computed NumPy references must establish
operator arithmetic before real runtime trials. Nonuniform nibbles/scales/biases,
multiple blocks, negative inputs and adapters are required cases.

Preserve original exporters, checkpoints and artifacts. The candidate inherits
all tensor identity/accounting checks and emits a distinct graph/receipt/manifest.
Packed weights remain the download representation. Dense projection tensors may
be folded/materialized at load or recomputed by the backend; neither reuse nor
speed is assumed. Measure cold setup, resident memory and request time explicitly.
Large resident memory cannot qualify a mobile device merely because download
size remains compact. No profile, tolerance or precision qualification is implied.

No default loader change, warmup, retry, CPU execution fallback or score cache.
Constant preparation is not a model warmup, but its costs must be recorded.
The 90% complete-binding threshold, 250 ms deadline, 1e-4 numerical tolerance
and every accuracy check remain unchanged. Source CI/external coverage precede
GPU/session work; run bounded operator comparisons first, then model tests only
if those pass. Retain failures; no promotion or actor activation.
