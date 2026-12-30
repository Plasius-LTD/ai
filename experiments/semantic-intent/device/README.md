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

The default candidate is portable profile v2. The earlier `export_best.py` and
its v1 artifacts remain preserved: its graph was rejected by the strict GPU-only
session because some nodes were assigned to CPU EP. V2 uses rank2 per-head
attention and bounded deterministic host position geometry, retains every learned
weight, and keeps CPU fallback disabled. Its scores, timing and phone behavior
remain unqualified until independently measured. V1 profiles fail closed in the
v2 host; generate a new release and keep the old evidence.

Use Node 24 and `npm ci`. The browser runtime and tokenizer are exact development
dependencies, loaded locally and lazily; no CDN or provider key is required.
Install the CPU exporter dependencies from `../requirements-dev.txt` into a
separate Python environment. No model hub download is performed by these tools.
Use the already-authorized local base and checkpoint, not a public model URL.

```sh
python experiments/semantic-intent/device/export_portable.py \
  --base /private/path/to/original-base \
  --checkpoint /private/path/to/best/model.safetensors \
  --output /private/path/to/new-export
```

The exporter checks the known base/checkpoint hashes, merges every adapter and
scoring-head tensor, builds an external-data ONNX graph, and writes an export
receipt. Conversion and graph checking run no inference. The initial faithful
float32 export is approximately **1.98 GB**, versus approximately 293 MB for the
original compressed MLX distribution. It is not a compact mobile release. Keep
all weights, receipts, private requests and generated output outside git.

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
