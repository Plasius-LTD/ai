# TDR0030: Validate original nested AdamW state without weakening tensor checks

- Status: Accepted for an isolated correction; recorded before implementation.
- Date: 28 December 2026.
- Work: ai#72 / ai-game#154, support ai#93; Feature site#2606 / Story site#2614.
- Related: ADR0015/0016 and TDR0029. All actor flags off;90%/250ms/accuracy unchanged.

## Failure and preserved evidence

The new field-head v1 real reference at source9d2ed27 failed after its first
optimizer update, before the training journal commit. The adapter checked the
length of the optimizer-state dictionary against200. The unchanged original
AdamW returns100parameter-key entries, each containing an(m,v)pair:200moment tensors
when flattened. The CPU fixture incorrectly used200flat entries and missed this
representation error. The constructor's100parameter check passed; no completed
reference proof, checkpoint or candidate training exists. Guard failure has
sourceIntegrityAfter:true/cleanupSucceeded:true. Zero committed updates must not
be reported as zero attempted computation; the failed artifact does not retain
the internal counter value. Preserve all v1 files and traceback unchanged.

## Correction

Validate100parameters with the same exact100optimizer keys, require exactly two
moment values per key, and verify their flattened total is still200. Reject flat
200-entry maps, missing/replaced keys, incomplete pairs and wrong declared totals.
The existing snapshot/restore tensor signatures, dtype/finiteness, exact keys and
301complete-state-tensor requirements remain unchanged. No moment defaults or
state repair. Parameter-only constructor/inference checks must be explicit; a
post-update check cannot accept absent optimizer state.

Use the actual original AdamW helper in a requirements-first CPU regression,
rather than constructing an invented optimizer dictionary. Correct the existing
CPU doubles to match its real nested interface. If a post-update validation fails,
retain the returned observed backbone count in the exception diagnostic without
committing an invalid journal/state. Do not change frozen training/AdamW maths,
head architecture, input encodings, original G data, sampler, loss, seed, batch,
learning rate, clipping, source/clock/time/owned-cleanup guards or any evaluation
case/expected answer. This is a representation correction, not a new hypothesis
or a relaxation from200moment tensors.

Create a separate source and v2 study/output identity; never edit9d2ed27 or the
failed v1 tree, reuse failed weights, or hide the attempt. Run all tests/types/
lint/build/package/audit and actual combinedLCOV>=80/every changed executable.
Verify exact pushed-source CI. Repeat all original3,000CPU token/routing checks
and fresh-process admission. Then run the new source's own real50versus
25+restore+25 proof with100parameters,200moments, PRNG and every loss/batch/clipping
record exact, deliberately perturbing PRNG before restore. Any failure blocks
fresh candidate training. No overlapping owned GPU work or foreign-process veto.

Only a successful real proof allows fresh3,000training/full original3,000evaluation
under unchanged TDR0024 allocation. Known public results remain separate from
fresh-held-out/full30,000/native-host/independent calibrated confidence qualification.
No model acceptance, promotion, provider/voice/world action, merge, publication or
rollout. PR92 remains draft and all tasks open.
