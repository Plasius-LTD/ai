# Physical synthetic packed affine operator results (2027-01-02)

Exact source 1e5fdfbe4482b0b5061c43a67a51b41c52e3b63b, source CI
53273537232, external Codecov diff100.00% (target93.59%). See PR109 result receipt.
This is a bounded synthetic operator comparison, not a model or actor result.

The existing small projection, representative 128x896 input projection, and
three-index embedding graph/reference identities were rechecked against their
prior admission. Independent byte-nibble double arithmetic vs archived
references differed by 3.6944e-8, 1.9824e-6 and zero.

Physical headless Chrome CDP reported Apple M2 Max ANGLE Metal; each isolated
arm's adapter reported Apple metal-3, isFallbackAdapter:false. Installed
ORT1.31.1 native passed all eight controls. JSEP reproduced errors in all
three packed cases (0.13607085, 0.81029848, 3.25); all three dense controls
passed and both materialized candidates were rejected rather than allowing
CPU fallback. The separate direct packed WGSL operator passed all three at
the unchanged absolute 1e-4 tolerance: max differences from archived outputs
8.9407e-8, zero, zero; from the independent oracle 5.4978e-8, 1.9824e-6, zero.
Host setup plus queue/copy/readback totals were 21.285, 17.635, and 1.300ms;
dispatch/copy/readback 1.485, 15.605, and .815ms respectively. Adapter/device
setup was separate and the first native arm initialized the driver. These
are single cold-order diagnostic samples, not a timing guarantee or a model
performance/physical mobile comparison.

The physical MLX GPU separately evaluated the same small synthetic projection
and embedding using actual float32 and float16 quantized operators; projection
max errors from archived output were 5.9605e-8 and 8.7142e-5, both pass;
embedding both zero. Cold projection operator times were47.81/10.89ms;
embedding713.76/39.05ms, setup separately recorded. This establishes actual
float16 rounding on this fixture but does not establish the source of full
native model-score drift. No model/backbone forward, weights change, frozen
probe access, CPU fallback, provider, warmup, retry, calibration or promotion.

Raw private receipts: browser results e607698d26b5b356767ddfa566da102c6dc0bc011d8fecf8212bd134e2c8a7cf;
admission753e81ffc7d0e7b4dbcd6be4b99c54b4d569c6f8c1bae1ceb26c776964a51493;
browser completion4c5bbc3310b621e3b569bd4a20dac6313a22646a1b0158e9c610e080bb5497ec;
MLX results2d5c1bc41a38082126672607b95535c86473afd0c50b28fdc106dd991765b50b;
MLX completion36874070d0563143bc530d8e7dba4705530b61ce72226bb838d5d4fafc45f.
Owned browsers, devices and servers closed. No private model or test content
is included here. Full score parity, accuracy, latency, memory and calibrated
complete-binding gates stay unqualified and unchanged.
