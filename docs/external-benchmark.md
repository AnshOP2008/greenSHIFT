# External waste-photo benchmark

A small evaluation-only benchmark is prepared from [TACO](https://github.com/pedropro/TACO), a litter-in-context dataset by Pedro F. Proenca and Pedro Simoes. The [original paper](https://arxiv.org/abs/2003.06975) describes object annotations, not a six-class disposal classifier. This is an independent **dataset source**, not a local-user study or proof of physical-object independence.

## Reproduce

```powershell
python ml/prepare_external_benchmark.py --output data/taco-benchmark --per-class 8 --seed 20261114
python ml/evaluate_external.py data/taco-benchmark/manifest.json --model models/SELECTED-BUNDLE --output artifacts/external-evaluation.json
```

## Bounded second research round

The original 40-source set has been evaluated and its weaknesses observed. It is now diagnostic/consumed; it cannot serve as an untouched test for a new development round. Original results, demo and documentation are preserved under `artifacts/v1-preserved`.

Before new training, prepare a separately seeded final set while excluding all original source IDs globally:

```powershell
python ml/prepare_external_benchmark.py --output data/taco-final-v2 --per-class 8 --seed 20261115 --exclude-manifest data/taco-benchmark/manifest.json
```

`--exclude-manifest` is repeatable. Each exclusion must use the same pinned annotation commit; malformed exclusion metadata fails rather than silently resampling consumed sources. All excluded source-image IDs are removed before candidate shuffling/selection. A downloaded source hash matching an excluded source is rejected as an additional safeguard. Exclusion-manifest hashes and source IDs are recorded in the new manifest. No model outputs influence photo selection. License/source availability exclusions remain explicit. The new set must undergo a visual/attribution audit and be frozen **before** the new validation-selected checkpoint is evaluated; no interim candidate scores or test tuning are permitted. It is still a small convenience crop benchmark, not a local-user or unknown-item benchmark.

Freeze the selected trained bundle, all training choices, and abstention thresholds before external evaluation. Do not train on these images or tune after seeing their results. The evaluator uses the actual `waste_model.classify` runtime path and refuses the optional upstream waste checkpoint architecture. It records successes/failures, confusion matrix, per-class metrics, coverage, selective accuracy, checkpoint/manifest hashes, cold inference time and warm median/p95 latency. Runtime suggestions always require confirmation.

## Construction and scope

Annotations are pinned to TACO commit `70479ad9adc3da971a8ae75ac97eb1026910eec7`. A fixed seeded annotation order selects up to eight distinct source images for each of paper/cardboard/glass/metal/plastic. At most one crop per source image is used globally. Bounding boxes must have an original side of at least 32 pixels and occupy at least 1.5% of their source image. Each crop adds 10% context on each side. Mapping is deliberately conservative: coated paper cups, drink cartons, blister packaging and unspecified wrappers are excluded. Exact category mappings, source-image IDs, download/license exclusions and hashes are retained in `data/taco-benchmark/manifest.json`.

Battery is an optional unsupported-class check only when a real annotated, license-verified source qualifies. No battery image means no claimed battery/OOD benchmark. No `trash` target is invented by collapsing unlike materials. Five-class macro-F1 is over represented classes; the six-class confusion matrix retains the model's `trash` predictions as errors for those five targets.

Ground-truth object crops make the task easier than full camera photographs. Backgrounds, dirty/flattened packaging and lighting differ from the training dataset, but this tiny convenience sample is not representative of every region, disposal system or phone camera. Source-image uniqueness does not establish physical-item or contributor independence. Contamination handling, mixed-material recognition, calibrated correctness and comprehensive OOD detection are not established.

## Image rights and attribution

The TACO toolkit's MIT license is **not** treated as a blanket photo license. Its pinned annotation file has an empty license catalogue and per-image values such as `None`, `CC` or `ODBL`. Those strings alone do not identify sufficient image rights for this workflow.

Instead, each selected original Flickr photo page is fetched and its own `ImageObject` JSON-LD must explicitly supply an allowed license, author and source page. Only CC BY, CC BY-SA, or CC0 URLs are accepted; missing, noncommercial and no-derivatives licenses are excluded. The specific author, supplied title, license URL, source page, downloaded image URL, evidence-page hash and crop changes are recorded **per image** in the manifest. These are public photographer attribution details, not greenSHIFT user account information. Preserve attribution whenever sharing crops, and comply with each image's individual share-alike terms if applicable. [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) permits derivatives with attribution; it does not imply photographer endorsement.

Images remain local under ignored `data/`, separate from original application licensing. Do not silently bundle them as original greenSHIFT artwork or ordinary submission source. Evaluation statistics and reproducible scripts can be shared without redistributing photographs. No dataset images have been externally published by this work.

## Visual audit before inference

The 40-crop contact sheet was visually inspected before any model predictions. It includes flattened/dirty packaging, occluded bottles and mixed backgrounds. Some TACO material labels remain uncertain from appearance alone: cardboard image 209 resembles molded packaging; paper 875 and 1192 resemble coated/mixed packaging; glass 1499 is heavily obscured; paper 866 contains multiple nearby objects. Keep these examples in the frozen benchmark and report these annotation/context caveats rather than silently removing difficult cases. Source labels are not independently verified by a physical-material inspection. No unsupported battery source met this preparation's license/source constraints, so the prepared set cannot quantify OOD rejection.
