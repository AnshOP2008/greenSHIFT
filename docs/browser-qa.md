# Actual Chromium journey and visual review — 14 November 2026

Run `python scripts/browser-qa.py` after installing `playwright` and its Chromium browser (`python -m playwright install chromium`). The script starts its own loopback server with a temporary SQLite database and random in-memory moderator credential; it does not modify the user's application database or expose that credential. The server is terminated after the checks.

The run saves `artifacts/browser-qa/results.json`, actual full-page screenshots and 3:2 viewport gallery PNGs. `artifacts/greenshift-walkthrough.webm` is a silent, automated browser walkthrough, not a narrated three-minute demo. Its sequence is described in `docs/demo-script.md`.

## Historical v1 checkpoint follow-up

`scripts/browser-ml-qa.py` exercised the frozen checkpoint on desktop and mobile; final evidence is in `artifacts/browser-ml-confirmed`. The real model/API loaded successfully. The fixed TACO plastic crop was wrongly predicted as paper, followed by explicit user material correction and a corrected receipt before a simulated disposal. Both original model and corrected manual receipts were preserved. There were no uncaught page errors or horizontal overflow. This proves inference integration and the correction journey, not model correctness.

The earlier recording of this failure/correction is historical. The current `artifacts/greenshift-demo.webm`, produced by `scripts/record-demo.py`, shows the selected v3 checkpoint on the same fixed example, explicit manual verification, the refreshed community/private-profile experience, moderation and water journeys. The original short ML-disabled software walkthrough remains separate. Include image attribution from `artifacts/final-demo/MEDIA-CREDITS.md` when sharing the trained-model media.

## Verified journeys

- Image input preview and explicit recognition-unavailable fallback, using an intentionally synthetic one-pixel image fixture. ML is disabled in this test; this does not evaluate recognition.
- Manual plastic selection, contamination answer, sourced disposal guidance and a downloadable JSON decision receipt preserving uncertainty.
- Self-reported disposal confirmation, private activity persistence, JSON download and isolation from a separate browser context.
- Fictional report creation at 0,0; support/follow toggles; evidence addition and reload persistence.
- Moderator login, reasoned under-review status change, decision audit, lock/credential clearing, public status update and follower in-app notification.
- Water scenario arithmetic, methods tab, downloadable non-official brief, and official national alert preview with current response/failure labeling.
- Responsive navigation/screens at 390×844 and 320×844, including manual guidance and scenario controls; desktop viewport 1440×960 and dark-theme screenshot.

Screenshots were visually inspected. Review found and corrected the waste-upload label's missing block layout, missing numeric-font fallbacks, and cramped small-phone hero/action cards. Added a keyboard skip link and an accessible dialog heading. The final run records uncaught JavaScript errors and document-level horizontal overflow, both required to be empty. It is a scoped review, not a complete WCAG audit.

## Gallery

Use the `gallery-desktop-*.png` files as 3:2 Devpost images. Screenshots containing a report explicitly label it DEMO/fictional. Empty overview counters are genuine empty temporary storage, not zero measured environmental impact. The review-desk screenshot contains no credential. Full mobile screenshots illustrate responsive layout; they are not altered into simulated phone photographs.

`python scripts/render-brand.py` renders the existing original SVG branding into `artifacts/gallery/greenshift-icon.png` (512×512) and `greenshift-thumbnail.png` (1200×800). The thumbnail is a clearly promotional brand card, not a screenshot or evidence of measured environmental outcomes. Both were visually checked and fit the inspected Devpost PNG/5 MB constraints.

## Limits

These are Chromium desktop and responsive emulation checks, not physical devices or Safari/Firefox coverage. Camera/GPS permission hardware paths, recognition accuracy, production identity, multi-process concurrency, sustained abuse resistance, real resident verification and environmental outcomes remain separate work. No participant pilot was conducted. The test does not populate simulated provider readings, submit any external form, contact authorities or publish anything.


## Refreshed social feed and participation profile

Install optional browser tooling with `python -m pip install -r requirements-qa.txt`, then `python -m playwright install chromium`. Run `python scripts/browser-engagement-qa.py` for eleven scoped journey groups and actual desktop/dark/390px/320px screenshots, including two 3:2 gallery captures. Source photos are explicitly synthetic demonstration illustrations, not evidence of a real incident. Results include zero uncaught page errors and horizontal overflow. Native dialog close/Escape was checked; full accessibility conformance was not established.

The script verifies private points, UTC caps and duplicate protection through real stored actions, report timelines, evidence, support/follow without XP, exports and the disclosed retained minimal reward ledger after clearing private history. It also verifies browser JPEG re-encoding removes original EXIF Artist metadata and resizes a large fixture to1600×960. Direct API uploads and visible private details require separate privacy handling.

`artifacts/browser-engagement-ml-sanitized/results.json` records actual selected-model inference after browser photo preparation at two viewports. The current demo's `artifacts/final-demo-v3/recording.json` records captions and real API output; its 11-XP profile chapter comes from one scan, one simulated disposal and one explicitly fictional report. No environmental outcome or human pilot is inferred.

Owner withdrawal now has actual confirmed-dialog screenshots and a protected moderator read-only retention check. The private contribution list carries summaries only; original authored data remains in the ownership-filtered export. The refreshed eleven-group participation run also checks that feed refresh preserves search and sort selections.
