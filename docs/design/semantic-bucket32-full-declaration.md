# Declared full comparison: G with 32-token future padding

Task ai#72 / ai-game#154, under TDR0012. Declared before full prediction; no
implementation, model, confidence, accuracy or rollout change. All flags off.

Both declared 60-case probes completed. Each preserved all 60 raw score vectors
exactly (maximum difference zero), all 11 field decisions and full intent
decisions. Both retained the same 58/60 correct intents and had zero deadline
misses. Shared p95 was 114.733 ms for bucket32 and 125.692 ms for bucket64.
The smaller-padding profile also had lower observed latency; select bucket32
for the next complete-population check. Neither prefix is qualification.

Use a new immutable full-1 study and execute only its bucket32 arm on all 3,000
original public development requests, in their original order. The schema's
available profiles remain 32/64; bucket64 is not part of this full declaration.
All original packets, gold fields/intents, complete encoding, query mappings,
model/config/base/source identities and control observations remain fixed.
No old result, prefix or failure is overwritten or called fresh/independent.

Verify every raw score difference, complete field/intent decision and actual
forward/token count. Count every 250 ms miss, raw wrong ACT proposal, withheld
clear action and error. Latency-only retention requires unchanged complete
decisions on all 3,000; gold accuracy must also remain unchanged. No output
repair, retry, warmup, cache or confidence fit. First cold request is included;
setup is separate and no full-host SLA or exclusive benchmark is claimed.

Use the existing 10-minute bounded shared inference operator limit, source/time
integrity and owned cleanup. Other processes never veto work. Preserve any
interrupted execution as incomplete, never relabel it complete. Private banks,
providers/voice/world actions, publication and rollout remain untouched. Full
model and Digital Actor qualification stay open regardless of this timing result.
