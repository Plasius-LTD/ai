# TDR 0001: Qualify semantics before executable bindings

Status: development; production qualification pending.

The shared model port interprets text into a typed semantic intent before
catalogue lookup. A provider must preserve the original request and character
knowledge; it cannot require a grammar hit or a fixed eight-action shortlist to
access the model. Unsupported meaning remains explicit. The model proposes
semantics; the host assembles and validates an executable binding.

The initial development experiment scores semantic field choices in one actual
backbone invocation. Field choices describe effect primitives and target policies,
not 30,000 action IDs. The host combines field selections and validates the IR.
Dynamic concepts can enter the experiment as supplied vocabulary/definitions.
A fixed demonstration ontology is an experiment limit, not a core capability limit.

Use an independent softmax/loss per field during training. Do not treat all field
choices as one mutually exclusive action list. Reject missing scores, nonfinite
values, tied maxima, incomplete inputs and token truncation. Keep complete token
counts, source/model/data hashes, original raw selections and actual backbone
counts. Raw scores are not calibrated confidence.

The public pretrained probe is a zero-shot baseline using tied-embedding Yes/No
score directions. It is not the prior fine-tuned binding model relabelled as a
semantic model. A fine-tuned variant requires a new grouped-loss training protocol,
construction-disjoint development data, declared exposure inventory and independent
calibration. Reusing old language banks or cached logits cannot qualify it.

Qualification must include:

- full 30,000-entry matching and candidate completeness;
- unseen action identities, novel defined concepts, unseen effect/role compositions
  and independently authored player phrasing;
- corrections, source/destination inversions, prohibitions, ambiguous requests,
  unknown conditions and current 3D target policies;
- exact semantic and complete-binding accuracy before admission filtering;
- separate model and learned-route calibration, then frozen final first-pass tests;
- chronological learning episodes with explicit verified feedback, preserved first
  errors, and no extra independence samples for cached/repeated observations;
- end-to-end p50, p95 and maximum latency, including model, lookup, authority and
  confidence, with the unchanged 250 ms deadline and 0.90 admission threshold.

No provider is qualified by this TDR. Failure at a development gate blocks private
bank consumption and production admission. Retain failed epochs without overwriting
or relabelling them as fresh tests. Further development belongs to the linked
experiment task; game integration depends on a reviewed released package.
