# Verification — 14 November 2026 IST


## Software checks

The current suite after community/profile participation and privacy improvements passed **167 checks**: 113 Python API/data/privacy/reward checks, 31 ML/data/probe guard checks and 23 JavaScript checks. Reward checks cover concurrent daily caps, transaction rollback, session isolation, duplicate reports/photos/disposal/evidence, unavailable classification and single lifetime resolution rewards. These software checks do not establish model accuracy, production identity or environmental outcomes.

```powershell
python -m unittest discover -s tests -q
python -m unittest discover -s ml -p 'test_*.py' -q
node --check public/app.js
node --check public/water.js
node --check public/moderate.js
node --check public/engagement.js
node --test tests/frontend.test.cjs tests/water-ui.test.cjs tests/privacy-ui.test.cjs tests/engagement-ui.test.cjs
```

The API suite uses actual HTTP parsing over in-memory streams and temporary SQLite. Renderer tests use minimal DOM stubs. Alert fixtures are synthetic software tests and are not represented as real warnings.

## Actual browser and network checks

`python scripts/browser-qa.py` uses real Chromium and a temporary app server/database. It exercises image-preview/unavailable fallback, manual guidance, decision-receipt download, activity/export/session isolation, report/evidence/follow/support persistence, moderator review/audit/lock and follower notification, water scenario/methods/brief, national alerts and 390/320px responsive screens. Final machine-readable results, gallery/full-page screenshots and a silent automated walkthrough are in `artifacts/browser-qa` and `artifacts/greenshift-walkthrough.webm`. See `docs/browser-qa.md` for exact scope. Zero uncaught page errors and document horizontal overflow are acceptance checks. Screenshots were visually inspected and layout defects corrected.

Current v3 recording evidence is in `artifacts/final-demo-v3/recording.json` (actual plastic suggestion for the fixed annotated plastic example, no page errors) with receipt and screenshots. `artifacts/greenshift-demo.webm` is the current captioned flagship. It requires explicit material verification and labels disposal as a simulated self-report. One demonstration is not an accuracy evaluation. Earlier `artifacts/browser-ml-confirmed` journeys and `artifacts/final-demo` evidence show v1's wrong-paper prediction and correction; they remain historical records.

`python scripts/check_providers.py` made real outbound requests for Delhi city-centre coordinates. Weather, CAMS, GloFAS, ERA5, Sentinel-2 STAC and Sachet RSS/CAP succeeded; Overpass collection/source lookup was unavailable. See `docs/live-providers.md` and `artifacts/provider-check.json` for timestamps, units, lag and evidence. One successful response is not a coverage or accuracy guarantee.

## Current v3 model evaluation

`models/greenshift-selected/evaluation.json` records 17/31 correct (54.84%), five-represented-class macro-F1 0.45593 and paper 0/3; trash has zero target support. Selection used 29 validation photos, choosing epoch 4 before final testing. See `docs/litter-round-v3.md`. The consumed historical cohorts below are different tests, not evidence of relative improvement.

## Historical v1 model evaluation

Training and evaluation completed on an isolated remote GPU scheduler allocation; model bundles and records are local. 2,527 original images were grouped into 2,513 heuristic duplicate groups. ResNet18 won the frozen validation comparison: macro-F1 0.880981 (epoch 10), versus EfficientNet-B0 0.860661 (epoch 6). Test 505 images: accuracy 0.908911, macro-F1 0.897539; majority accuracy 0.235644. See `models/final-evaluation/frozen-selection.json` and `metrics.json`.

The source-distinct 40 TACO object crops exposed weak transfer: accuracy 0.45, represented-class macro-F1 0.403104, fixed-heuristic coverage 0.70, selective accuracy 0.535714. `artifacts/external-evaluation.json` records all predictions, source counts, hashes and limitations. Physical-item independence, local representativeness, whole-scene detection, contamination/hazard identification and comprehensive unknown rejection are not established. Neither high in-domain accuracy nor retained suggestions justify autonomous disposal decisions.

## Not established

- Independent local-photo recognition accuracy, calibration or unknown-item rejection performance.
- Physical mobile devices, Safari/Firefox, camera/GPS hardware permissions or a complete WCAG audit.
- Operational flood/drought predictive skill, real inundation labels, causal source attribution or certified translations.
- Location-matched/exhaustive official alert delivery, continuously monitored emergency service or push.
- Verified resident identity, sustained abuse resistance or production hosting readiness.
- Participant pilot, measured material diversion/emissions savings or verified collection partnerships.

No public deployment or submission occurred. The actual authenticated Devpost fields were inspected read-only; requirements and remaining user decisions are in `docs/requirements.md`.


Historical v2 (restricted research): see [measured v2 results and limits](research-round-v2.md). The adapted model reached89.95% on717 RealWaste test images but37.5% on40 fresh external crops; no autonomous-sorting claim is justified. Research weights are excluded from the ordinary submission bundle pending rights review.



Official alert context update: selected points can be compared with supported geometry actually published in sampled CAP messages; names/geocodes are not geocoded. Current live sample has no usable geometry, so applicability remains unknown. Cached expiry is reassessed and exact sampled update/cancellation references are displayed. This is not exhaustive location-matched delivery or an all-clear service. See alert-context.md for actual evidence and limits.


Historical verification before the community/profile refresh (14 November, after alert-context and frozen-feature work):120 software checks passed (72 Python API/data/alerts,31 ML/data/probe guards,17 JavaScript). Actual official-alert browser checks also passed desktop/390px, with11 live messages whose location applicability correctly remained unknown. Frozen DINOv2 probe result is development-only and did not beat v3; see docs/frozen-feature-probe.md from project root. It was not promoted.


## Community/profile release verification

`python scripts/browser-engagement-qa.py` passed eleven actual Chromium journey groups with disposable SQLite: labelled synthetic-photo report and enlargement, support/follow without XP, own/other evidence rewards, self-reported disposal and duplicate replay, moderator timelines and once-only resolution, profile/reload/session isolation, rules/privacy download and clearing, and metadata-safe image preparation. A 2400×1440 fixture carrying innocuous EXIF Artist metadata became a stored 1600×960 JPEG without that tag or marker. This does not hide visible private details or sanitize direct API uploads.

Desktop, dark, 390px and 320px screenshots are in `artifacts/browser-engagement-qa`; the two `gallery-desktop-*` PNGs are actual 1440×960 viewport captures. All eleven groups passed with no uncaught page errors or horizontal overflow. The full existing browser suite also passed eleven groups after the upload change. The rules dialog close control is keyboard focusable and Escape closes it; this is not a complete accessibility audit.

The selected weights were exercised again through the sanitized browser upload path on desktop/mobile in `artifacts/browser-engagement-ml-sanitized`; actual predictions and attributed input records are in results.json. This repeats an integration example, not a fresh accuracy evaluation. The updated captioned demo includes the actual photo-led community feed and an 11-XP profile (scan1, simulated self-report5, fictional report5), plus moderation and water context. Synthetic reports and illustrations are explicitly labelled.


## New independent phone-photo test (frozen v3)

The selected checkpoint scored49/100 (49%) on a newly frozen, balanced five-material Bower whole-original-photo convenience sample; majority baseline20%, macro-F1 across the five represented classes0.50046. Agent visual review excluded ambiguous/multiple/unsupported items before freezing and inference. No model or threshold was changed. Original bytes differ from the browser JPEG-prepared upload path. Only244 locally available prior images could be checked for pixel overlap;6114 historical manifest references lacked local pixels. This is not an Indian user pilot, physical-material audit or production accuracy. Full provenance, timings, failures and per-class results are in `docs/phone-evaluation.md` and the hash-bound artifact records. The31-photo TACO crop result remains a separate historical evaluation of the same weights.

Secondary light-theme text now uses#627467 (4.98:1 on white and4.63:1 on the page background), and dark-mode growth icons, progress tracks, selected support state and earned symbols have separate contrasting colors. Screenshots were checked; these targeted improvements are not a full WCAG audit.


Owner-report withdrawal now requires explicit browser confirmation, hides the public report/thread, redacts linked notification text, and blocks future mutations. Original authored records remain in the ownership-filtered export; protected review retains the thread. A summary-only private endpoint avoids repeated image transfers. Migration, ownership, idempotence and reward retention are covered by three HTTP/SQLite tests. Eleven refreshed participation/privacy browser groups include confirmed withdrawal, protected moderator read-only retention and feed-refresh filter persistence. Current flagship video focuses on the main participation journey; withdrawal is demonstrated by the updated walkthrough and actual browser screenshots, not claimed as a video scene.


Release reconciliation:113 Python backend/data tests,31 ML/data tests and23 JavaScript tests pass (167 total). Additional coverage includes custom-MIG allocation guards, partial Overpass response rejection and explicit manual mixed/special-care routes. Real390px Chromium exercised both new manual routes. The completed SigLIP2 development comparison and live scheduler/CUDA checks are documented separately; neither changes deployed model accuracy.


Core-only extracted setup verification: `python scripts/verify-core-release.py` starts the source archive with Python -S (third-party site packages disabled), isolated SQLite and ML disabled. Actual HTTP checks passed for startup, battery/mixed/special-care guidance, empty community, a persisted simulated disposal/reward, and private-history clearing with reward retention. Its source-SHA-bound record is artifacts/core-release-verification.json. This establishes the standard-library core route, not a clean ML installation or public hosting.


Environmental display follow-up: a regression test verifies missing current-day precipitation cannot borrow tomorrow’s value for Rainfall today. Non-finite, nonnumeric, negative and duplicate-date rainfall values are rendered unavailable. This targeted renderer fix does not validate forecast accuracy or establish complete-window backend rainfall statistics.


Backend rainfall summaries now require all seven unique valid UTC forecast days for next_7_days_rainfall_mm, and expose completeness/count metadata. Historical counts are restricted to available valid days in the preceding30 calendar days. Boolean, negative, nonfinite and duplicate-day observations do not become rainfall or dry days. Two new boundary tests and the updated real-handler forecast/past separation check passed; backend/data suite116 checks passed. This is data-integrity work, not forecast-skill validation.


After the rainfall-integrity update, the full Chromium11-group core journey passed again with no page errors or horizontal overflow. A separate malformed-array boundary test confirms null/string daily arrays remain unavailable instead of failing the entire environmental API. The latest backend/data suite117 tests passed.
