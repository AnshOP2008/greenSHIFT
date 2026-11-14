# Frozen fresh-phone comparison cohort

Before any new predictions, a25-photo cohort was frozen from previously reviewed, unused Bower reserve images: five each of cardboard, glass, metal, paper and plastic. The first five remaining eligible ranks per class were selected deterministically. Recorded eligibility exclusions were unchanged; the consumed100-photo cohort was excluded by both source ID and exact hash. Available prior-image and within-source near-duplicate flags were checked. No model predictions informed eligibility or reserve order.

Manifest: data/bower-phone-v1/fresh25-manifest.json. SHA256:513f9737e2ca0ef5da89d889ee15a07ac71c2f3fce0fe6ddb2a91581b610c40e. Protocol: artifacts/fresh25-protocol.json. Candidate coefficients and the v3 reference checkpoint are hash-bound in the protocol. The candidate was selected on development validation before this cohort was frozen.

The planned comparison uses original whole-image bytes, both frozen models and a20% majority baseline. Report accuracy, five-represented-class macro-F1, confusion including all six prediction columns, paired predictions, failures and latency. Do not fit or choose models, prompts or thresholds from these outcomes. The one-time comparison has now completed; this cohort is consumed and must not be reused for tuning.

This is a small restricted convenience cohort with only five examples per material. It is not a representative local-user pilot, physical-material audit or proof of unknown/hazard detection. Original bytes differ from browser JPEG preparation. Historical pixel-overlap checks remain incomplete, and photographer/site/time independence is not established. Preserve these limitations with every reported result.


## Verified result

The scheduled server CPU job completed with exit0:0 in16seconds. All25 paired inferences succeeded. The downloaded result SHA256 matched the server:94201c1f9e7767dbb5a893b6330ae42a78bf5d07de0afb3d3f0a735cc8ef10ad. Manifest and paired prediction counts were independently checked locally.

| Frozen model | Correct | Accuracy | Five-class macro-F1 |
|---|---:|---:|---:|
| Existing v3 ResNet18 |15/25|60%|0.6025252525252525|
| SigLIP frozen features + logistic C100 |15/25|60%|0.5461038961038961|

The development improvement did not transfer into a better fresh-cohort result. The app remains on its existing checkpoint; no thresholds, examples or exclusions were changed afterward. artifacts/fresh25-comparison.json preserves paired predictions, confusion matrices, failures and timings. artifacts/fresh25-manifest.json is the portable manifest copy. The earlier100-photo49% result remains separate; do not use60% as an improvement claim across different cohorts.
