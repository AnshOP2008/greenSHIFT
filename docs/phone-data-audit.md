# Bower phone-photo metadata audit — 14 November 2026

The pinned Bower corpus is small enough for a new external benchmark on this computer. The initial metadata stage found **951 candidate whole photographs**, including at least40 in each mapped class, before image verification. At that stage these were distinct image IDs with exactly one annotation, not verified unique pixels or single-object scenes, and no inference had run. The subsequent authorized100-image evaluation is now complete:49% accuracy and0.5005 macroF1; see `docs/phone-evaluation.md` for the separately frozen whole-photo protocol, result and limits.

The audit used the Data data-quality workflow as a bounded source/schema check. It did not alter the v3 checkpoint, consumed evaluations, thresholds or model selection. The frozen checkpoint remains the one named in `artifacts/phone-evaluation-plan-v1.json`: SHA256 `9467d86426b38de2cb27455257c02e4a4895121411914387c97aeb6cfe3f617f`.

## Pinned source and rights evidence

- [Dataset metadata API](https://huggingface.co/api/datasets/BowerApp/bower-waste-annotations).
- [Pinned creator card](https://huggingface.co/datasets/BowerApp/bower-waste-annotations/blob/d76ea26fd69100d6ceac985721e4e1aba2ebc4cd/README.md), fetched HTTP 200, 18,904 bytes, SHA256 `0cbd553fa548083933f539432281075e916c5eb6110a1515b33db3ca0dbe0b5f`.
- [Pinned data tree](https://huggingface.co/api/datasets/BowerApp/bower-waste-annotations/tree/d76ea26fd69100d6ceac985721e4e1aba2ebc4cd/data).
- [Pinned Parquet](https://huggingface.co/datasets/BowerApp/bower-waste-annotations/resolve/d76ea26fd69100d6ceac985721e4e1aba2ebc4cd/data/train-00000-of-00001.parquet): 225,427,984 bytes; LFS SHA256 `85bc4d92c37c6c09e0cc5b7b3e880cd78f685e363b48df2e693105ad4778b9a2` from tree, not independently verified by a full-file download.

The creator card labels the dataset MIT and its Licensing Information says “This work is licensed under a MIT license.” The statement applies to the described dataset work; it is not merely a code licence. Retain the card and creator attribution (Bower / Sugi Group AB) on import. There is no separately verified contributor release for each photograph, and no standalone root LICENSE was identified by the prior audit. Do not claim independently verified photographer ownership. This is a defensible publisher dataset licence statement, with that provenance limit recorded.

## Actual data

The Parquet contains 26 row groups, 2,546 rows and **1,578 distinct `image_id` strings**. The card narrative's 1,440-image figure does not match this count. Distinct IDs do not establish distinct pixel content. Columns are `image_id`, embedded `image` (`bytes` and `path`), `image_height`, `image_width`, `material`, `object`, `x1`, `y1`, `x2`, `y2`. No photographer, capture timestamp, site or session field exists in this schema.

1,034 image IDs have exactly one annotation. 544 IDs have multiple annotations; the maximum is 28. There are zero exact duplicate annotation rows and 282 IDs have more than one material value. All 2,546 boxes satisfy `0 <= x1 < x2 <= image_width` and the corresponding y inequality, consistent with pixel xyxy values. This numerical check does not prove box semantics against decoded photographs.

| Actual material | Annotation rows | Distinct IDs carrying label |
|---|---:|---:|
| Plastic - Hard | 658 | 451 |
| Plastic - Soft | 369 | 355 |
| Plastic - Other | 3 | 3 |
| Fiber - Cardboard / Paper Packaging | 497 | 471 |
| Fiber - Paper | 60 | 58 |
| Metal | 197 | 180 |
| Glass - Non-coloured | 111 | 107 |
| Glass - Coloured | 76 | 73 |
| Hazardous Waste | 387 | 46 |
| Composite | 118 | 115 |
| Electronic Waste | 55 | 11 |
| Textiles | 4 | 4 |
| Fiber - Other | 3 | 3 |
| Missing material | 8 | 5 |

Unique-ID counts overlap across rows of this table and must not be summed as independent photos.

**Required pre-inference schema amendment:** actual plastic labels are `Plastic - Hard`, `Plastic - Soft`, `Plastic - Other`; the prospective plan used the prose card's `Hard plastic`, `Soft plastic`, `Other plastic`. Map the actual three strings to plastic explicitly. Preserve unsupported and missing values. `Hazardous Waste` and `Electronic Waste` also differ in capitalization from prose and remain excluded. Cardboard's broader paper-packaging definition still needs visual mapping review.

| Class | Exactly one annotated object/material candidate |
|---|---:|
| cardboard | 380 |
| glass | 70 |
| metal | 77 |
| paper | 40 |
| plastic | 384 |
| Total | 951 |

These counts require no inferred materials from object names. Paper has exactly 40 metadata candidates, so a balanced 40/class sample has no paper reserve: a single visual or duplication exclusion reduces the achievable balanced sample size. Multiple unannotated background items can still invalidate whole-photo eligibility.

## Resource-bounded route to completion

1. Preserve the pinned card and attribution locally. Record the actual-label amendment in a versioned evaluation plan before predictions. Recheck the frozen checkpoint hash; leave all existing test artifacts untouched.
2. The complete Parquet is about 215 MiB. A single bounded full download, verified against the LFS SHA256, is simpler than repeated row-group fetching for 200 photographs: embedded image data is compressed by 100 annotation rows per group, so selecting a few rows can still require many image chunks. Download only this pinned file, with a byte cap and timeout. This remains a future step; it was not done in this audit.
3. Read metadata and images in bounded batches/one row group at a time; save each candidate image ID once, decode dimensions, and hash actual bytes. Compare exact hashes and perceptual/visual near duplicates against all prior development sources. Duplicate IDs across annotations must never become separate samples; distinct IDs with duplicated bytes must be grouped/excluded. Record unresolved provenance and upstream pretraining overlap.
4. Before predictions, visually inspect deterministic eligible candidates for whole-frame single-object eligibility, label fit and obvious hidden/mixed materials. Use a recorded fixed seed (20261118), and a deterministic order/reserve policy with exclusion reasons. Because paper has only 40 candidates, use up to the minimum surviving class count per class (capped at 40), or report an explicitly unequal fixed sample; never choose sample size/examples from predictions. A separate crop benchmark requires its own task label and cannot substitute for this whole-photo result.
5. Freeze a new manifest with source revision, image ID, image SHA256, mapping, eligibility decisions and overlap results. Evaluate the already frozen v3 model once on CPU in small batches, and report failures/runtime, per-class counts, represented-class accuracy, macro F1/confusion, and unchanged clarification behavior. No training, tuning, checkpoint selection or threshold change follows from these outcomes.

This does not establish photographer/time/site independence or an Indian user pilot. Small convenience-source results cannot establish deployment accuracy, disposal correctness or environmental impact.

## Audit footprint and reproducibility

`python ml/audit_bower.py` requires existing `requests` and `duckdb`. It verifies HTTP 206 and exact Content-Range, reads the 8-byte trailer and exact footer, then fetches only non-image annotation column chunks with a 2 MiB transfer cap and at most four concurrent requests. It writes a temporary sparse logical Parquet, queries selected columns only, and deletes the temporary file. It refuses to overwrite its audit output. The measured final audit transfer was **172,838 bytes**; this includes footer/trailer and annotation chunks. `artifacts/phone-data-audit.json` retains annotation rows, candidate IDs and counts, plus the footer hash.

Two exploratory 65,536-byte tail probes preceded the final exact-footer implementation. Their ranges overlapped some compressed image bytes in the last row group, but no image was decoded, written as an image or used for analysis. Other reads were the small card/tree/API metadata. No full dataset/image download, model execution, account, credentials, paid resources or publication occurred.

## Authorized follow-up

The later authorized preparation downloaded and SHA256-verified the complete pinned215MiB file, decoded original whole photographs, checked available local prior pixels and generated contact sheets. Agent visual review then excluded ambiguous/multiple-object cases before freezing20 photos per class and evaluating once. See `docs/phone-evaluation.md` for that separate stage, actual49% result and missing historical-image limitation. The audit-only footprint above describes the initial metadata stage; it is not the total footprint of the follow-up. No model predictions had been made at preparation time; the subsequent frozen evaluation is now consumed.
