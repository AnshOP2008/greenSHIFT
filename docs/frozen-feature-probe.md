# Frozen-feature development experiment — 14 November 2026

We tested whether a frozen general visual representation and small classifier would work better with limited labeled data. This was development validation only, not an independent final benchmark or deployed model change.

The original implementation uses the public `facebook/dinov2-small` backbone at pinned revision `ed25f3a31f01632728cabb09d1542f84ab7b0056`, official processor settings and normalized CLS features. Backbone attribution: Meta, DINOv2 (Oquab et al., 2023), Apache-2.0; [model card](https://huggingface.co/facebook/dinov2-small), [upstream license](https://github.com/facebookresearch/dinov2/blob/main/LICENSE). No waste-specific checkpoint or upstream reported accuracy is used as a greenSHIFT result. Upstream pretraining-image overlap is not independently established.

The protocol was saved before extraction. Only the 89 TACO development training photos and 29 validation photos were processed. Validation had already been used during v3 development; this adaptive history is explicit. No final test images were inferred. Candidate order, k values, temperature and logistic regularization grid were predeclared; ties favor the earlier, simpler candidate. Six guard tests include absent test-image files to verify the development reader does not open them.

| Candidate | Validation macro-F1, five represented classes |
| --- | --- |
| Training-majority baseline | 0.0865 |
| Nearest centroid | 0.5186 |
| Cosine kNN, k=1 | 0.4889 |
| Cosine kNN, k=3 or 5 | 0.5053 |
| Balanced logistic probe, C=1 | 0.5878 |
| Balanced logistic probe, C=10 or 100 | 0.5865 |

The selected probe classified 19/29 validation images correctly (65.52%). Its 0.5878 macro-F1 did not beat v3's 0.6736 on this same development cohort. It was not promoted to the app. This small reused validation set cannot establish generalization, and no new test score is claimed. A genuinely new, permissioned final evaluation cohort remains necessary for another model promotion claim.

The first scheduled GPU attempt stopped at its free-memory reserve guard before feature extraction. An explicit subsequent CPU job used two server threads and an 8 GiB scheduler reservation; the script refuses CPU execution outside a scheduler job and checks available host RAM. It completed in 24.1 seconds including model download/extraction/classifier evaluation. It did not train on the user's laptop or interrupt other workloads. The prior training environment was preserved; the probe environment reused its Torch libraries and installed its own scientific dependencies.

Records: `models/frozen-probe-cpu-v1/protocol.json`, pinned backbone revision, image-hash feature records, all candidate confusion matrices/predictions, safe NPZ feature/classifier artifacts, processor settings, dependency versions and weight hashes. Failed-attempt records remain separate. These probe artifacts are research evidence, not the packaged inference adapter.
