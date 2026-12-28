# TDR0027: Admit frozen dependencies before importing profile definitions

- Status: Accepted for research correction; recorded before implementation.
- Date: 28 December 2026.
- Work: ai#72 / ai-game#154, support ai#93; Feature site#2606 / Story site#2614.
- Architecture: ADR0014 research isolation and ADR0015 full-state research evidence.
- Rollout: inherited `harmony.actor.services.enabled`; all four actor flags off.

## Problem and evidence

After the completed additive sequence, the fresh `literal-mentions.v1` reference
at source e067e49 stopped in `verify` before a destination, model load, training
update or inference forward. `profile.validate` imports `context_profiles`, which
loads local domain/protocol/dataset/training modules before the frozen dependency
loader checks their origin. The loader correctly rejects conflicting cached
modules. Preparation and unit fixtures had already loaded frozen modules, masking
the fresh-process order. The direct-query queue stopped without model use after
this failure. Preserve both v1 study trees and every failure log.

## Decision

Change only the new source's verification order. First verify the complete sealed
source closure, then validate the profile identifier's shape/membership without
loading profile definitions. Construct the authoritative study by admitting the
immutable parent and frozen dependencies before loading source-bound definitions.
Compare the complete supplied study with that constructed study, so extra/missing
or modified profile text, policy, digest and other fields still fail. Do not clear
`sys.modules`, mutate `sys.path` to defeat origin checks, patch the frozen loader,
relax source checks, or reuse the failed study identity.

Add a regression that starts a clean subprocess and proves the dependency loader
runs before local definition modules can be cached. Keep malformed profile and
source-drift rejection tests. Also run actual separate-process CPU metadata
preparation/verification for every profile with zero model calls.

Create separate immutable v2 mentions and direct-query studies, copying no
predictions or checkpoint state. Keep each original input profile, encoded bytes,
G corpus, seed, batch size, optimizer, factory, loss, fixed horizons and original
3,000 development cases. Before GPU use require the exact pushed-source CI, actual
combined LCOV with each changed executable, and each study's own real profiled
50 versus 25+restore+25 parity with all state and source/clock/time/cleanup checks.
No hidden model retry: the v1 failure contains zero model use and remains visible.

## Validation and gates

Define and run the fresh-process regression before implementation and retain its
failure. Run all package and research tests, types, lint, build, package integrity,
runtime dependency audit and actual combined LCOV at unchanged 80% coverage gate.
Original profile encodings must remain byte-identical. Follow TDR0024 training
allocation only after each complete 3,000-case audit. No change to independently
calibrated 90% complete-binding confidence, full 250 ms deadline or accuracy gates.
Known public development is not fresh held-out/full catalogue/native-host
qualification; no candidate is promoted while any required gate fails.
