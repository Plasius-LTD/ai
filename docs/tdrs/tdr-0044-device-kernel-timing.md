# TDR0044: Explicit offline WebGPU kernel timing

Task100 / Story site2614 / Feature2606 / Epic2602. All actor flags remain off.
The grouped-rotary candidate reduced graph nodes without useful end-to-end speed
improvement. Measure the installed ORT1.31.1 backend before choosing another
latency optimization; kernel counts alone do not establish cost.

Add a separate operator-imported timing collector, never a normal worker/RPC
option. It configures ORT's documented `env.webgpu.profiling` before loading a
session and restores the exact prior value after disposal. Reject already active
profiling. No model, tokenizer, download, warmup, retry, fallback or dispatch is
part of this collector. Default inference remains unchanged.

Retain bounded aggregate counts/durations by validated kernel type only. Discard
raw events, kernel/program/node names, tensor metadata, text and identifiers.
Reject malformed/negative/nonfinite timestamps, cap events and kernel categories,
report dropped/invalid events, and ignore late callbacks after closure. Prevent a
snapshot consumer from mutating internal state. A callback must not throw into
the backend. Restore only the owned configuration; report lost ownership.

ORT timestamp callbacks are asynchronous and may be unsupported or incomplete.
A snapshot explicitly has unknown completeness; zero events do not mean zero
GPU cost. Summed kernel durations are not end-to-end latency. Profiling overhead
means a profile cannot qualify the250ms actor SLA. Separately retain actual
wall-clock timing, original reference scores, exact outputs and late failures.
The90% calibrated complete-binding threshold,250ms deadline,1e-4 numerical
tolerance and all accuracy checks remain unchanged. No model is promoted.

Requirements-first CPU tests and unchanged source CI/external coverage precede
any separately admitted tiny private model probe. Preserve all original source,
checkpoints, exports, frozen cases and raw results. No frozen probes train or tune
the model; future generalization needs separate train/development and holdouts.
