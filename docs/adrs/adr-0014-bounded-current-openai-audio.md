# ADR0014: Current bounded OpenAI audio and explicit reasoning policy

Status: proposed, Task94; parent site Story2738/Feature2637.

## Decision

Add a focused optional `openai-audio` server entry with concrete file-STT and
Realtime exact-text TTS protocols. Keep all legacy root/audio APIs unchanged.
Use current gpt-transcribe and gpt-realtime-2.1-mini models; older mini speech
models are deprecated. The host supplies scoped credentials, socket transport,
fresh admission and a pre-funded budget callback. No inference-time billing
poll, global budget singleton, hidden retry, model escalation or gameplay
authority belongs in the transport. Hosts inject the released API bounded JSON
body reader. This preserves focused ESM/CJS entries and avoids introducing API
server dependencies or private stream-parser copies into legacy AI consumers.
The actual reader is used in tests and installed consumers; absence denies STT
before I/O. Existing Responses error parsing reuses its bounded protocol reader.

File STT initially accepts canonical mono16kHz PCM16 WAV, at most12seconds, so
the host can quote duration without trusting user metadata. Preserve exact bytes
and MIME. TTS uses fixed voice, no tools, bounded PCM24kHz output, completed audio
and matching exact normalized transcript before return. Validate modality-specific
usage; missing/malformed usage cannot establish a settled charge. An attempted
call remains potentially billed after cancellation/error. Safe fixed billing
classifications let the host pause service without leaking provider messages.

Extend the existing optional Responses request with explicit reasoningEffort=none
for qualified small models, preserving the old omitted default. Retain Standard
service, tools disabled, no provider response storage, bounded content/output,
strict model identity, cancellation and host deadline.

## Validation and boundaries

Requirements-first synthetic tests cover actual multipart/Realtime protocols,
exact bytes/MIME/project, admission before I/O, deadlines/noncooperative abort,
input immutability, malformed/truncated/oversized response and audio, exact
transcript, modality accounting, billing/rate errors and privacy. Public archives
and installed ESM/CJS/strict type consumers must pass without importing UI.
No real speech/model quality, live safety, latency or monthly invoice is proven
by fixtures. All changed runtime in LCOV>=80%, types/lint/build/pack/audit and
approved source/main/CD/registry gates precede game adoption. Host flag/evaluator,
capabilities and persisted-disabled rollback remain authoritative.
