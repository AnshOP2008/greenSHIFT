# Waste recognition model card


Updated 14 November 2026. The authoritative current evaluation is `models/greenshift-selected/evaluation.json`; `models/final-evaluation/metrics.json` belongs to historical v1.

## Current packaged model: v3

The litter-adapted ResNet18 initializes from v1, never the restricted RealWaste weights. It uses 89 new TACO training crops plus 1,515 original TrashNet training images. All 149 new source photos carry individual CC BY attribution. Source IDs/hashes exclude both previously consumed external cohorts; physical-item, photographer and location independence are not established.

The 29-photo validation cohort selected adapted epoch 4 (macro-F1 0.673571 versus 0.344935 for the unmodified baseline) before the 31-photo final test. Final test: **17/31 correct (54.84%)**, **macro-F1 0.45593 across five represented classes**, **paper 0/3**. No trash target is present. Fixed-heuristic coverage is 90.32%, with 53.57% selective accuracy; it is not a reliable correctness filter. Scores are uncalibrated. This small same-source crop holdout establishes neither whole-scene nor local-user accuracy.

Current checkpoint SHA-256: `9467d86426b38de2cb27455257c02e4a4895121411914387c97aeb6cfe3f617f`. See `docs/litter-round-v3.md`, `models/litter-v3-final`, and `artifacts/benchmark-v3/manifest-attribution.json`. Test results did not choose the checkpoint. The different historical test sets below cannot establish an improvement comparison.

## Newly consumed whole-phone-photo test

The same frozen v3 weights scored **49/100 (49%)**, versus **20%** balanced majority-class accuracy, on a restricted five-material Bower packaging convenience sample. Macro-F1 across five represented classes: **0.50046**. Recall: cardboard40%, glass55%, metal65%, paper45%, plastic40%. One unsupported trash prediction is retained in the six-column confusion matrix. The fixed ambiguity heuristic flagged19/100;45/81 unflagged predictions were correct (55.56%). This does not justify automated disposal or a reliable correctness filter.

Source revision, image hashes, amended plan, deterministic reserve order and agent visual eligibility decisions were frozen before the one-time inference. No model or threshold changed afterward. No source photographs were used for training. The original whole-image bytes were evaluated; these differ from browser JPEG preparation. Historical overlap could be checked for244 local images, while6114 prior referenced pixels were unavailable. Physical-item, photographer, location, temporal independence and upstream pretraining overlap are not established. Creator labels were not physically audited; this is not an Indian resident pilot or population-representative accuracy. See [full evidence and reproduction](phone-evaluation.md). Runtime exposes only checkpoint-bound minimal metrics from `phone-evaluation.json`; raw predictions remain separate evidence.

## Historical v1 training design

The primary route trains original six-class classifiers from generic ImageNet weights, comparing ResNet18 and EfficientNet-B0. No waste checkpoint pretrained on the complete TrashNet dataset initializes these candidates. Original TrashNet resized data is pinned to commit `c536e5eeb7399d1a8912118e7447f8493c9d3413`; the preparation script records its archive SHA-256 and MIT source license. It prepared 2,527 images in 2,513 heuristic duplicate groups. AppleDouble resource forks in the archive are metadata and excluded; corrupt actual images still fail validation.

Fixed seeded 60/20/20 grouped splits keep exact and heuristically detected near-duplicates together. This does not prove physical-object independence. Training-only augmentation, class-balanced loss, head training then final-stage fine-tuning, validation macro-F1 checkpoint selection and early stopping are recorded. Each candidate uses `--skip-test`. `ml/evaluate_transfer.py` chooses the validation winner, persists selection and checkpoint hash, then evaluates its test split once against a training-majority baseline. Do not rerun choices against test performance.

A scheduled remote H100 MIG job completed this comparison and the frozen test evaluation. Both checkpoints and run records have been downloaded. Isolated dependencies/caches/temp/data/checkpoints remain on a separate data filesystem. The job capped CPU threads at two, reserved GPU memory and used batch eight. No unrelated workloads or system packages were changed.

## Historical v1 measured results

Fixed split sizes: 1,515 training, 507 validation and 505 test images. Validation selected ResNet18 (epoch 10, macro-F1 0.881) over EfficientNet-B0 (epoch 6, macro-F1 0.861). Each candidate had zero test evaluations; the frozen winner was tested exactly once.

| Evaluation | Accuracy | Macro-F1 | Scope |
| --- | --- | --- | --- |
| ResNet18 final TrashNet holdout | 90.89% (459/505) | 0.898, six represented classes | Same-source heuristic grouped split |
| Training-majority paper baseline | 23.56% (119/505) | See metrics record | Same untouched test split |
| Frozen external TACO crops | 45.0% (18/40) | 0.403, five represented classes | Eight crops/class, source-distinct convenience sample |

The external result is a material failure of generalization. Glass and plastic each had only one correct result out of eight; seven glass crops were called metal. Dirty/flattened packaging, reflections, occlusion and clutter expose the white-background training domain gap. The annotation caveats recorded before inference also apply. Do not present 90.89% as everyday camera accuracy.

The fixed clarification heuristic retained 88.3% of same-source test samples at 94.4% selective accuracy. On the external set it retained 70% at only 53.6% selective accuracy. Therefore it does **not** establish reliable rejection, even for apparently strong suggestions. Manual material/content confirmation remains essential; no automatic disposal decision is justified. There are no unsupported-class examples in this stress set, so no OOD accuracy is claimed.

All 40 external inferences succeeded. On the local Windows Intel CPU with two compute threads and PyTorch 2.7.1+cpu, cold first inference took 4.38 seconds; warm median was 0.038 seconds and warm p95 0.099 seconds. These are local measurements, not server latency or a device-wide performance guarantee.

Evidence: `models/final-evaluation/frozen-selection.json`, `metrics.json`, both candidates' configuration/history/selected-validation/training-run records, `data/trashnet/provenance.json`, and `artifacts/external-evaluation.json`. The v1 checkpoint remains preserved at `models/greenshift-selected-v1-preserved`; `models/greenshift-selected` now contains v3. Exact dependency versions are in `models/dependencies.txt`. Seeds and deterministic flags were recorded, but CUDA emitted a CuBLAS workspace nondeterminism warning; bitwise reproducibility is not claimed.

## Runtime

After bringing back the chosen bundle, install CPU inference dependencies:

```powershell
python -m venv .venv-ml
.\.venv-ml\Scripts\python.exe -m pip install -r requirements-inference.txt --index-url https://download.pytorch.org/whl/cpu
$env:GREENSHIFT_MODEL_PATH='models/greenshift-selected'
$env:GREENSHIFT_ENABLE_ML='1'
.\.venv-ml\Scripts\python.exe server.py
```

`config.json` and `best_model.pt` must be present. Architecture, six-class mapping and preprocessing are validated; state dictionaries load with `weights_only=True`. Inference performs no downloads. Runtime supports either trained architecture. The separate Hugging Face Trash-Net adapter is optional legacy integration, not the primary experiment and not evidence for these models' accuracy.

## Interpretation and failure handling

The classes are cardboard, glass, metal, paper, plastic and trash. They describe appearance, not polymer identity, composition, local recyclability, contamination or hazardous contents. Batteries/electronics/unknown materials remain available in manual guidance. Closed-set softmax scores are uncalibrated and can be confidently wrong on unfamiliar objects. The fixed clarification heuristic (top score below .65, top-two margin below .15, or generic trash class) is not validated OOD rejection. Every suggestion requires material/content confirmation. Mixed packaging and dirty items can need collector-specific decisions.

The independent source-distinct TACO crop stress set verifies each original photograph's specific license and attribution, selects at most one crop per source image, and is frozen separately from training. It is not a representative Indian user-photo benchmark, whole-image detector benchmark, local user pilot or proof of disposal accuracy. `ml/evaluate_external.py` records actual app inference failures, latency, per-class results and fixed-heuristic coverage. Do not use this final stress set for model selection.

No model can establish collected weight, landfill diversion, carbon savings, legality or environmental benefit from an image alone. No user pilot or collector-validated disposal benchmark has been completed.

## Sorting sources and rights

Guidance links to the Ministry of Environment's Solid Waste Management Rules 2026 four-stream baseline and CPCB in `waste_model.py`. National categories do not establish local collector acceptance and there are no universal bin-color assumptions. Dataset source: https://github.com/garythung/trashnet . Generic torchvision weights retain upstream terms: https://docs.pytorch.org/vision/stable/models.html . All original project software is MIT; third-party photos/weights/data retain their own terms.


Historical v2 (restricted research): see [measured v2 results and limits](research-round-v2.md). The adapted model reached89.95% on717 RealWaste test images but37.5% on40 fresh external crops; no autonomous-sorting claim is justified. Research weights are excluded from the ordinary submission bundle pending rights review.



Manual safety-route update: mixed-material items and special-care/unknown hazardous contents now have explicit user-selected guidance routes. They are not new learned classes and no hazard-detection accuracy is claimed. Both require clarification and local collection confirmation; special-care guidance does not route the item into ordinary dry waste. The existing six-class model and checkpoint remain unchanged. Focused tests and an actual390px Chromium manual-guidance journey passed. The national four-stream source was rechecked at the linked PIB release; individual material/collector acceptance remains unverified.


A frozen SigLIP image-feature classifier improved reused development validation to0.757 macro-F1 but did not improve a new25-photo whole-original-phone cohort: both it and v3 scored15/25, while v3 had higher macro-F1 (0.603 vs0.546). No model was promoted or tuned from those outcomes. This very small cohort is now consumed, not a representative deployment benchmark. See fresh25-evaluation.md and siglip-feature-probe.md.
