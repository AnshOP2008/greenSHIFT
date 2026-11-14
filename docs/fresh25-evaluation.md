# Frozen fresh-phone comparison cohort

Before any new predictions, a25-photo cohort was frozen from previously reviewed, unused Bower reserve images: five each of cardboard, glass, metal, paper and plastic. The first five remaining eligible ranks per class were selected deterministically. Recorded eligibility exclusions were unchanged; the consumed100-photo cohort was excluded by both source ID and exact hash. Available prior-image and within-source near-duplicate flags were checked. No model predictions informed eligibility or reserve order.

Manifest: data/bower-phone-v1/fresh25-manifest.json. SHA256:513f9737e2ca0ef5da89d889ee15a07ac71c2f3fce0fe6ddb2a91581b610c40e. Protocol: artifacts/fresh25-protocol.json. Candidate coefficients and the v3 reference checkpoint are hash-bound in the protocol. The candidate was selected on development validation before this cohort was frozen.

The planned comparison uses original whole-image bytes, both frozen models and a20% majority baseline. Report accuracy, five-represented-class macro-F1, confusion including all six prediction columns, paired predictions, failures and latency. Do not fit or choose models, prompts or thresholds from these outcomes. No predictions have been produced at this preparation stage.

This is a small restricted convenience cohort with only five examples per material. It is not a representative local-user pilot, physical-material audit or proof of unknown/hazard detection. Original bytes differ from browser JPEG preparation. Historical pixel-overlap checks remain incomplete, and photographer/site/time independence is not established. Preserve these limitations with every reported result.
