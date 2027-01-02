# On-device Analyst diagnostic tooling

Task [ai#97](https://github.com/Plasius-LTD/ai/issues/97), Story site#2614,
Feature site#2606. This isolated mobile-web experiment does not change the
published SDK or activate Hearthward. All actor flags stay off; the services
flag is `harmony.actor.services.enabled`. It provides no gameplay command,
server inference, cloud fallback or training endpoint.

The sole model reference is the retained best literal-mentions scorer checkpoint
`c5e732ccb7171fb597dc7db1a1e89039af4407d1d0270ebb7e3b1dde69821950`.
Its existing development result is 2,963/3,000 exact, 37 errors. Confidence is
unknown, not a probability derived from logits. The 90% complete-binding
confidence gate and full 250 ms deadline are unchanged. This tool can report
predictions for diagnosis, but cannot authorize them for gameplay.

## Prepare a private model release

The default candidate is affine INT4 profile v3. Original packed base weights
and separate adapters are retained with explicit affine corrections. Earlier
`export_best.py` (v1) and `export_portable.py` (F32/v2) artifacts stay preserved.
V1 failed strict GPU-only loading; v2 loaded offline but its first request timed
out. Old profiles fail closed in the current v3 host. Export size, numerical
parity, accuracy, confidence and physical-device latency remain separate gates.

Use Node 24 and `npm ci`. The browser runtime and tokenizer are exact development
dependencies, loaded locally and lazily; no CDN or provider key is required.
Install the CPU exporter dependencies from `../requirements-dev.txt` into a
separate Python environment. No model hub download is performed by these tools.
Use the already-authorized local base and checkpoint, not a public model URL.

```sh
python experiments/semantic-intent/device/export_quantized.py \
  --base /private/path/to/original-base \
  --checkpoint /private/path/to/best/model.safetensors \
  --output /private/path/to/new-export
```

The exporter checks the known base/checkpoint hashes, accounts for every base
and adapter/head tensor, and builds a packed4bit ONNX graph with separate learned
adapters. Explicit affine corrections preserve the original MLX scale+bias
values without rounding fractional zero points. Conversion runs no inference.
The first distribution is **321.4 MB**, compared with the earlier **1.98 GB**
F32 export and approximately293MB MLX checkpoint. Keep all model files, receipts,
private requests and generated output outside git.

Inspect the receipt and compute its SHA-256 independently using the operating
system's checksum tool. Then stage a new immutable release (parent must exist):

```sh
npm run device:stage -- \
  --export-dir /private/path/to/new-export \
  --receipt-sha RECEIPT_SHA256 \
  --output-dir /private/path/to/new-release
npm run device:build -- --output-dir /private/path/to/new-app
```

Staging streams at most 16 MiB per chunk and prints the manifest digest and
actual bytes. Preserve the export receipt, reviewed source commit and release
receipt together privately. Trust the manifest digest through an independent
operator channel; a digest copied from an unknown download site establishes no
identity. Existing epochs are never overwritten. Interrupted staging leaves an
unblessed partial directory for diagnosis; choose a fresh output directory.
Neither staging nor building qualifies export numerical equivalence or inference.

## Serve and test on a device

Use an existing trusted development TLS certificate covering the LAN hostname or
IP. Never commit its private key. This is a local fixture, not a production
publication path. For a private LAN test:

```sh
npm run device:serve -- \
  --directory /private/path/to/new-app \
  --model-dir /private/path/to/new-release \
  --host YOUR_LAN_IP --allow-lan --port 4848 \
  --cert /private/path/to/certificate.pem \
  --key /private/path/to/private-key.pem
```

Open `https://YOUR_LAN_IP:4848/` on the test device. The default server binds only
loopback over HTTP for UI smoke tests; real model assets require HTTPS. The
server has no upload or inference routes and emits no request access log. It
serves only manifest-listed, digest-verified app/model bytes. Obtain certificates
through the site's existing development procedure; bypassing TLS errors is not
an on-device qualification result.

1. Enter the trusted `https://YOUR_LAN_IP:4848/model/` URL and separately obtained
   manifest SHA-256. **Inspect release** fetches only metadata and shows bytes.
2. Explicitly choose **Download, verify and load**. Chunks resume from the verified
   model cache; corrupt, missing or evicted assets never count as ready. Loading
   requests WebGPU only. Unsupported devices remain unavailable, with no fallback
   or warmup inference. Asset verification, model loading and successful inference
   are separate events.
3. The editor starts with a public synthetic practice packet. Replace the request
   text to test new phrasing. Preserve the eleven field menus and the complete
   character-known context; do not include gold answers or hidden world facts.
   This fixture tests the retained scorer's protocol, not arbitrary new game laws.
4. Run one diagnostic. The full 250 ms clock includes optional history admission,
   token packing, worker IPC, inference and output assembly. Late results remain
   late even if a prediction was computed. The worker is invalidated after a
   deadline, cancellation or session error; explicitly reload before another
   attempt. No automatic inference retry masks a first-use failure.
5. Separately choose **Cache app/runtime for offline reload** to authorize the
   approximately 30 MB app/runtime cache. After activation, reload the page,
   disconnect the network, inspect the same pinned release, and prepare/load/run
   again. Offline success requires both complete app and complete model caches;
   merely seeing the page is not evidence of offline inference.

CacheStorage is browser-managed and may be evicted. The tool does not request
persistent quota or conceal storage pressure. Use the browser's origin storage
controls to remove app/model downloads. The in-app history deletion control
removes private diagnostic history and rotates its encryption epoch; it does not
delete model assets or previously exported files. Keep the origin dedicated to
this diagnostic fixture.

## Track requests, success and failure

Every accepted diagnostic call has a correlation UUID and a terminal execution
state: succeeded, failed, cancelled or unavailable. Not-ready requests count as
unavailable rather than disappearing. Busy calls are rejected before admission;
the UI bounds concurrency to one and still permits cancellation. Setup counters
separately track inspection, download and model-load outcomes. All input and
error surfaces are bounded and do not echo private failure details.

Execution success is **not** semantic success. Unknown answers remain unverified.
Optional expected fields are explicitly user supplied, not independent gold.
Posthoc correct/incorrect/unverified feedback appends separately and preserves
the original result. It does not run inference again or change fixture accuracy.
Deadline success, semantic truth, user feedback and confidence qualification each
have separate fields. Current-session aggregates are capped at 500 calls and do
not merge or double-count stored history. Exported aggregates contain counts,
not requests, IDs, context, target coordinates, URLs or model outputs.

Exact-text history is **unchecked by default**. Opt in to store the original
request, unchanged character-known packet, pinned resolver manifest/runtime,
prediction, outcome and sourced user feedback
locally using standard WebCrypto AES-GCM and a nonextractable origin key.
Defaults are seven-day retention and at most 500 records. Live work in another
tab has a 60-second lease; expired pending work is recovered as interrupted with
unknown elapsed time. Atomic epoch/revision checks reject stale writes after
clear or key rotation. Legacy encrypted history remains readable. Local
encryption does not protect against compromised same-origin scripts or an
unlocked device. No raw history is uploaded automatically.

**Export private request history** intentionally reveals those records in a
local JSON download: keep it private. **Export current-session aggregate** is a
separate text-free export. **Delete private history** rotates the local key epoch
and deletes records. This diagnostic journal is not System's character-owned
memory; it does not replace character/server conversation history, train the
model or promote phrases into the universal intent registry.

## Validation and remaining evidence

The separate `jsep-candidate.js` entry exports `createJsepScorerLoader({url})`
for the existing operator qualification handler in a **new isolated context**.
It loads the installed `onnxruntime-web/all` JSEP build, explicit JSEP WASM/mjs
paths and the existing validated scorer; default worker/page inference continues
using the native build. It records `ort-jsep-webgpu` implementation identity and
offers `snapshotKernelTimings()`. Dispose it to release the model and restore
owned profiling/asset configuration. The two builds cannot share qualification:
retain exact source, static manifest and runtime asset hashes with each result.
No fallback, warmup, retry, activation or confidence/deadline change is provided.
The native build may expose timestamp support without delivering these callback
events; zero events mean unavailable evidence. See TDR0045.
Create that private build explicitly with `npm run device:build -- --output-dir
NEW_PRIVATE_DIRECTORY --jsep-candidate`. Normal builds retain the native-only
runtime assets, including their service-worker precache; unused JSEP assets are
not downloaded by default.
Instrumentation is off by default (`snapshotKernelTimings()` returns null).
Declare a separate `profileKernels:true` arm to collect timings. Instrumented
wall times cannot qualify an uninstrumented performance comparison.

For a separately admitted offline latency investigation, an operator may import
`profiling.js` and call `collectDeviceKernelTimings(ort)` before loading an
isolated installed ORT1.31.1 session. Snapshot bounded kernel-type timing
aggregates, dispose the session, then close the collector to restore the prior
profiling configuration. It is not imported by normal worker/page inference.
There are no raw tensor, node/program-name or request records. Callbacks can be
asynchronous/unsupported: completeness is always unknown and zero events do not
mean zero GPU cost. Summed durations are not end-to-end latency; instrumented
runs cannot qualify the250ms SLA. See TDR0044; all existing gates remain unchanged.

```sh
npm run test:device
npm run typecheck:semantic-research
npm run build
npm run test:coverage
python -m unittest discover -s experiments/semantic-intent -p 'test_*.py'
```

Synthetic CPU, DOM, storage and injected-backend tests prove tooling contracts.
Token IDs for all 3,000 retained packets were compared exactly with the original
Python protocol without any model forwards. Numerical ONNX/MLX equivalence,
actual browser backend execution, first-request timing, physical phone memory,
thermal/battery behavior, sustained rendering contention, cache eviction, offline
reload and calibrated confidence need their own measured evidence. Desktop
browser results and emulated mobile viewports never qualify a physical phone.
The known model errors remain open independently of tooling checks. Production
adoption requires owner-package extraction/release, existing remote capability
and flag evaluation, and authoritative action validation.

See [TDR0040](../../../docs/tdrs/tdr-0040-portable-scorer-structural-inputs.md),
[TDR0039](../../../docs/tdrs/tdr-0039-device-analyst-download-and-outcome-tooling.md)
and [ADR0020](../../../docs/adrs/adr-0020-private-device-diagnostics-and-qualification.md).

The v3 candidate retains packed4bit base tensors and separate full-precision
adapters. Explicit affine corrections preserve MLX scale+bias semantics. Its
first export is321,378,771bytes (321.4MB decimal); compactness is independent of
accuracy or250ms qualification. Earlier F32/profile-v2 artifacts stay preserved.
See TDR0041. Offline parity diagnostics may retain late completed scores, as in
the existing research protocol, while recording deadline failure; the actor
request path still cancels at250ms and never dispatches diagnostic results.

An independent grouped-rotary candidate can be exported with
`export_grouped_rotary.py --base PRIVATE_BASE --checkpoint PRIVATE_CHECKPOINT
--output NEW_PRIVATE_DIRECTORY`. It delegates original checkpoint/tensor guards,
retains profile-v3 I/O and math and has a distinct graph/manifest identity. Do not
replace the original v3 release. Source CI and measured v3/MLX score, field and
full deadline comparisons must precede any qualification claim (TDR0042).

`reference_mlx.py` is an operator-only offline library for paired retained MLX
diagnostics (TDR0043). It requires independently checked exact-source CI receipts,
pinned original factory/base/checkpoint/tokenizer identities, runtime versions
and data digest before model import. Receipt booleans are trusted local operator
evidence, not client authentication or production qualification. No module import
executes MLX, acquires a device or evaluates a model. It reuses the original
validated runtime, literal-mentions encoder, observed forward counter and250ms
research protocol. Every failed/late case remains a failure, with private raw
outputs, resource cleanup and post-run identity checks. No new training or
shared phrase promotion may use these frozen tests.

`export_materialized.py` emits a separate packed affine graph using blocked
DequantizeLinear and ordinary MatMul, retaining adapters and original tensor
guards. Download size is independent of potentially large dense resident memory.
Nothing switches the default exporter/loader or qualifies this candidate.
`projection_probe.prepare` produces bounded synthetic original/candidate graphs
and NumPy references with no model execution. Run operator comparisons before
model evaluations; preserve cold costs and every existing gate (TDR0046).

The independent `affine-operator-probe.ts` research-only native GPU operator
consumes original unsigned packed u32 nibbles and per64 scale/bias to gather
embeddings or project a bounded float32 matrix. It does not enter the scorer,
default loader, build assets or production package. The caller supplies an
attested physical native device and releases it; the operator owns every scratch
buffer, never uses CPU fallback and records host setup and dispatch/readback
times. Compare exact synthetic fixture identities with a separate byte-wise
arithmetic oracle and the original 1e-4 diagnostic tolerance. This is not a
full-model accuracy, drift, latency, memory or qualification claim (TDR0048).

The separate `affine-operator-carrier.ts` probe leases the direct operator's
bounded GPU storage output, wraps it using installed ORT's public same-device
GPU tensor carrier, and validates only the continuation's final result.
No intermediate CPU readback, hidden retry, default loader or portable
profile changes; borrowed buffer is retained until the actual continuation and
native queue settle. This operator-chain prerequisite is not a full retained
scorer or model latency result (TDR0049).

The independent `affine-embedding-row-slice.ts` source reader admits exact
separated packed-u32/F32-scale/F32-bias external file ranges for an original
embedding matrix but reads only uniquely requested numeric rows, preserving
first-occurrence order and duplicate-index output order under the existing
128-token and 1M-element operator caps. Source/file/graph digest admission and
read-only range access remain host obligations; no dense full source weight
materialization, model inference, tokenizer/held-out input, profile/default
switch or qualification. Compare independent archived and original-source
byte-wise oracles before any larger pipeline work (TDR0050).

The opt-in `gated-affine-carrier.ts` research continuation borrows two aligned
projection tiles over the same captured original input on one physical GPU
and passes the two base buffers and original input into an independently
admitted native graph. The caller pins the graph, such as the retained
`gate * Sigmoid(gate) * up` sequence after each original affine/LoRA branch,
and an independent final-output oracle. Both paired matrix, sample-output and
operation budgets remain bounded as an aggregate; no CPU intermediate
readback, model fallback or default scorer path is added. All tensor storage
is retained through native completion and released on success/abort/failure.
The result is a row-tile operator diagnostic only, not a full gated MLP,
model accuracy, or production latency qualification.
