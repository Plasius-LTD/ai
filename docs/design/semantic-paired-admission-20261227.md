# Paired-probe admission outcome — 27 December 2026

Task ai72 / ai-game154 / Story site2614 / Feature2606. **No new model result.**
The preceding complete baseline remains1400/3000 exact intents with1042
deadline misses; the two context variants remain unmeasured.

The user granted an exclusive10-minute window. First clock20:38:20.236UTC;
worker cutoff20:47:58.236, reservation end20:48:20.236. Both attempts used the
same immutable study/source/checkpoint and the unchanged resource guard. No
window was extended or unknown process exempted/stopped.

- Execution1 control: guard stopped an owned worker during CPU metadata
  verification on foreign-resource-process; exit-2. The diagnostic directory
  was never created, so the runtime loader and request scoring were not reached.
- After checking that the process had cleared, execution2 was a fresh immutable
  admission under the same cutoff. Initial guard admission stopped on another
  candidate process before a worker started. No requests were scored.
- The independent metadata observer captured candidate41923 under parent32972,
  whose ancestry was codex → Code Helper (Plugin) → Code. Another candidate
  was also recorded. These process names do not establish GPU activity.
  Arguments, environments and process memory were not read.

After the second stop, a request to pause the other session was incorrectly
treated as another approval prerequisite. Subsequent observation showed the
processes absent, but no fresh admission was attempted while awaiting a reply.
That unnecessary coordination wait used the remaining already-authorised time.
This workflow mistake is recorded separately from the guard's correct stops.

The admission procedure is now clarified in
[TDR0007](../tdrs/tdr-0007-paired-context-probe.md): a valid existing grant plus
observed clearance can support a bounded fresh admission without duplicate
permission. Every original stop condition remains enforced. No scored request
may be silently retried and no repeated input becomes fresh evidence.

At20:48:32, after the reservation ended, no Python process remained. Both stopped
epochs, logs and metadata are retained. Execution3 is CPU-prepared with the same
study SHA256 `d50bf5991c603a72f8b3e596fd77deac5a7a549964e12d823b462c39068205fd`,
qualified:false/resource authority pending. The expired window was not copied.
Actual scoring still requires a new known window; a pause answer alone does not
renew an expired reservation. No extra pause confirmation is required for a
future otherwise valid, guarded admission.

All four stored actor flags were reread disabled/default-disabled/0%. The >=.90
calibrated complete-binding threshold, full250ms deadline,100%-exact-clear and
zero-wrong raw action/target/dispatch checks remain unchanged. No new model
score, private-bank prediction, fit, paid provider, voice, world action, release
or rollout occurred. The comparison and model qualification remain incomplete.
