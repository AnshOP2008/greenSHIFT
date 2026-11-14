# New field data feasibility — 14 November 2026

This is the initial feasibility record. The subsequent pinned Bower audit and100-photo evaluation are now complete; see [phone evaluation](phone-evaluation.md) for measured results and limits. Initial-stage statements below describe what was known before that follow-up.

## Decision

**Bower waste annotations is the best next bounded inspection candidate.** Its creator explicitly licenses the dataset work under MIT and supplies consumer phone images with separate material labels. It can support a new external phone-image evaluation after provenance, duplication and label checks. It cannot currently support a claimed photographer-grouped or temporal holdout: the documented schema lacks photographer, capture date and site. No dataset has been downloaded or admitted to training/test here, and no accuracy claim follows from this research.

**OpenLitterMap is not cleared for photo training.** Its public metadata API works and has promising capture-time/location fields, but the current terms license geographic data under ODbL without clearly licensing image pixels for reuse/ML. Code GPL does not resolve that gap. Optional identity prevents a guaranteed photographer-separated holdout.

This does not reopen consumed TACO evaluations or the known RealWaste licence conflict. The human pilot remains unperformed.

## Bower: concrete next source

Primary creator card: https://huggingface.co/datasets/BowerApp/bower-waste-annotations/blob/main/README.md

Raw card verified HTTP 200, 18,904 bytes: https://huggingface.co/datasets/BowerApp/bower-waste-annotations/raw/main/README.md

Public repository tree verified HTTP 200, 3,995 bytes: https://huggingface.co/api/datasets/BowerApp/bower-waste-annotations/tree/main

The card identifies Bower/Sugi Group AB as publisher, describes 1,440 consumer-camera images with material/object annotations and boxes, and explicitly states the work is MIT licensed. This is a dataset statement, not merely a code repository licence. No ML-only/noncommercial restriction or special bulk restriction appears in the inspected card; retain its licensing statement and MIT notice when importing. The tree contains README, data directory and example images, but no standalone LICENSE file at root. No images were fetched.

The taxonomy supplies a defensible initial material mapping:

| Target | Explicit Bower material |
|---|---|
| paper | Fiber - Paper |
| cardboard | Fiber - Cardboard / Paper Packaging |
| glass | Glass - Coloured; Glass - Non-coloured |
| metal | Metal |
| plastic | Hard plastic; Soft plastic; Other plastic |

Composite, Fiber - Other, Other and hazardous/electronic/organic/textile/wood/rubber labels must remain excluded/unknown unless a separately justified policy is agreed. A bottle object label alone is insufficient. Cardboard's broader paper-packaging definition requires a mapping audit against the project's class definition.

Documented fields: image_id, embedded image, height/width, material, object, x1/y1/x2/y2. No documented capture timestamp, photographer ID, site or session ID. Never infer these from opaque filenames. YAML says train with 2,546 examples, whereas narrative says validation-only and 1,440 images. This may reflect multiple object rows per image, but has not been verified. Do not call the 2,546 rows independent photos.

Next useful operation is a bounded metadata/schema/label-count inspection, followed by image_id deduplication and overlap checks against all prior development inputs. Preserve an untouched external test manifest before inspecting predictions. Group every crop/annotation sharing image_id together. If used as single-item classification, inspect whether a whole image has exactly one eligible object or produce labelled crops and report a crop benchmark; crop results do not measure a user's whole phone photograph. Publisher quality claims are not independent validation. No class counts, actual unique-image count, visual domain fit or leakage status were verified here.

## OpenLitterMap: verified public API, unresolved image rights

Current primary terms: https://openlittermap.com/terms (17 March 2026).
Source terms: https://raw.githubusercontent.com/OpenLitterMap/openlittermap-web/master/readme/Terms.md
Primary privacy policy: https://openlittermap.com/privacy
API contract: https://github.com/OpenLitterMap/openlittermap-web/blob/master/readme/API.md
Tag semantics/migration: https://github.com/OpenLitterMap/openlittermap-web/blob/master/readme/Tags.md

Terms distinguish GPLv3 platform code from ODbL geographic data. They allow research/commercial metadata use with attribution and share-alike derivative databases, and forbid API misuse/licence-violating scraping. They do not explicitly grant reuse rights for the contributed photographs in the inspected text. Public display or an accessible filename is not enough to clear photo ML rights. No separate training or bulk-photo permission was found. Robots.txt returned an empty Disallow rule; that is crawl guidance, not an image licence.

The API contract documents unauthenticated GET /api/points and GET /api/points/{id}; map results include public visibility checks and identity masking. GET /api/points accepts bbox, zoom, pagination, material/object/category filters and from/to/year. It documents datetime, source id, coordinates, summary and conditional filename. No general numerical rate limit is documented for these two public reads; do not extrapolate that to permission for unrestricted harvesting. Export endpoints queue email links and some require authentication; none were called.

Two small live metadata responses were verified without credentials, on 14 November 2026:

1. https://openlittermap.com/api/points/2194 — HTTP 200, 463 bytes. Actual response below. This public source ID was present in a published map-link example; no ID enumeration was performed.
2. https://openlittermap.com/api/tags?materials=paper,cardboard,glass,metal,plastic — HTTP 200, 12,583 bytes. Catalog contains material IDs glass=1, plastic=2, metal=3, paper=6, cardboard=8. Catalog lists allowed object/material combinations, not observed labels or class counts.

```json
{"id":2194,"lat":51.86441111111111,"lon":-8.29603611111111,"datetime":"2017-10-10T14:35:20.000000Z","verified":2,"username":"Corkman","name":null,"social":[],"flag":null,"team":null,"summary":{"tags":[{"clo_id":null,"category_id":3,"object_id":185,"type_id":null,"quantity":1,"picked_up":false,"materials":[],"brands":[],"custom_tags":[]}],"totals":{"litter":1,"materials":0,"brands":0,"custom_tags":0},"keys":{"categories":{"3":"art"},"objects":{"185":"item"}}}}
```

The live response lacks filename despite verified=2; it has no observed material. This sample establishes API accessibility, not usable image availability. The public contract has optional name/username, not a guaranteed anonymous stable photographer key. Account deletion can null contributor linkage. Coordinates can create spatial groups and datetime can support a provisional capture-time split, but capture dates are supplied/extracted metadata and should be audited. Public site/visit/session IDs are not guaranteed. Consequently a truly photographer-separated plus temporal evaluation is not currently implementable from these fields alone.

Tagging supports multiple objects/materials per image; empty materials are valid. Migration can automatically add material from legacy object keys. Explicit-looking materials can therefore be migrated assumptions rather than direct material annotation. Keep provenance/version flags and visually audit any eventual eligible subset. Public map summaries are not documented object bounding boxes; bbox annotation endpoints require a special permission. Multiple-item scenes cannot become single-item labels by selecting the first tag.

## Other primary-source checks

- Humans in the Loop Recycling: https://humansintheloop.org/resources/datasets/recycling-dataset/ — creator states CC0 for a 3,200-image box dataset with material/object/brand tags. Access page requires a form; no form submitted or contact made. Actual five-material vocabulary, contributor/date/site fields and package availability remain unverified. Promising rights statement, but not yet an accessible verified corpus.
- SWiM3: https://github.com/Burhan-Ahmed/SWiM3-Dataset — creator describes smartphone collection and three broad materials, lacks glass, and uses a shuffled split with augmentation. README points to a licence but root listing has no LICENSE; wording limits availability to research/education. Reject as a complete five-material external benchmark without further rights and grouping evidence.

## Scope of this check

Read-only public docs and a few small metadata requests only. No account, key, charge, form submission, contact, publication, bulk enumeration, image download or model training occurred. Direct fetched text/API bodies total well below 5 MiB (the two OpenLitterMap responses together are 13,046 bytes). No authenticated/rate-limited barrier was bypassed. URLs under master/main are mutable and should be pinned with hashes before any approved data import.

## Pinned Bower follow-up details

Public metadata endpoint https://huggingface.co/api/datasets/BowerApp/bower-waste-annotations returned HTTP 200, 3,032 bytes, publisher `BowerApp`, revision `d76ea26fd69100d6ceac985721e4e1aba2ebc4cd`, lastModified `2025-01-29T14:15:43Z`, licence list `["mit"]`.

Pinned creator card: https://huggingface.co/datasets/BowerApp/bower-waste-annotations/blob/d76ea26fd69100d6ceac985721e4e1aba2ebc4cd/README.md

Pinned tree request for reproducibility: https://huggingface.co/api/datasets/BowerApp/bower-waste-annotations/tree/d76ea26fd69100d6ceac985721e4e1aba2ebc4cd

The SHA was obtained after the main-branch reads, so the pinned URLs are reproducibility targets; the pinned contents were not separately downloaded/compared. MIT appears both in dataset metadata and the card's Licensing Information for “this work.” The card does not reserve the licence for annotations only, and describes both images and annotations as the dataset; however it does not separately say “photographs are MIT” or provide contributor licence agreements. Record this precise scope rather than claiming verified individual-photo releases.

Exact material strings in the card: `Hard plastic`, `Soft plastic`, `Other plastic`, `Fiber - Paper`, `Fiber - Cardboard / Paper Packaging`, `Fiber - Other`, `Metal`, `Glass - Coloured`, `Glass - Non-coloured`, `Composite`, `Hazardous waste`, `Electronic waste`, `Organic waste`, `Textiles`, `Wood`, `Rubber & Leather`, `Other`.

Exact YAML bounding fields are float64 `x1`, `y1`, `x2`, `y2`, alongside int32 `image_height`, `image_width`. These names suggest corner coordinates, but the card does not explicitly document pixel versus normalized units or corner order/convention; neither xyxy semantics nor image-crop conversion was verified. Do not crop before checking values against decoded image dimensions and the publisher's export code.

Provenance stated by card: consumer phone capture; Grounding-DINO initial boxes/labels, manual LabelBox annotation, taxonomy-expert review. This is human-reviewed model-assisted labelling, not independently audited ground truth. The card names Lucas Nilsson, Linda Attby, Louise Rönne, Henrik Erskérs, Jeremy, and Suhani as contributors, but does not bind them to image IDs, capture dates or sites. Repository modification time is not capture date. Narrative intended use is validation; storage split is named train. The schema/narrative discrepancy and unique image count remain unresolved until grouping actual `image_id` values; no row endpoint or embedded image payload was fetched here.

For the next goal turn: preselect and freeze the existing v3 model/source before examining new test predictions. Inspect only the pinned dataset metadata and annotation schema first; count rows and unique `image_id`, material counts per unique image, multi-object/multi-material cases, missing/invalid boxes and duplicates against prior development images. Use a declared material mapping, preserve unknown/composite cases, and freeze the evaluation manifest. Benchmark the frozen model once on the eligible external phone-image subset and distinguish whole-photo from crop results. Do not train, tune thresholds, choose checkpoints or select examples based on this heldout source. Report missing photographer/time grouping as a limit, not a completed safeguard.
