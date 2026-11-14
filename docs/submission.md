# greenSHIFT

**Tagline:** Sort waste. Surface local problems. Understand environmental change.

Draft for review, not published. Provider, moderation and Chromium journey checks were verified on 14 November; model results below were checked against actual local evaluation JSON; confirm all final artifacts before publication. Authenticated form fields were inspected read-only; see `docs/requirements.md`.

## Inspiration

Environmental decisions are disconnected. Recognizing a discarded item does not tell someone how to prepare it for collection. A resident can photograph dumping without a useful way to follow what happens next. Environmental maps can add information while leaving its age and local meaning unclear. greenSHIFT connects observation, understandable guidance, and a recorded next action.

## What it does

greenSHIFT is a local environmental-action prototype connecting disposal, community reporting, and environmental context.

The waste workflow accepts a photograph, asks about contamination, and offers sourced disposal guidance plus manual material selection. A local ResNet18 provides experimental material suggestions. The unchanged, frozen v3 model scored **49/100 (49%)** on a new balanced five-material whole-phone-photo sample, versus a **20% majority-class baseline**, with five-class macro-F1 **0.5005**. This restricted packaging convenience sample used agent visual eligibility review, not a user pilot or physical-material audit. A separate earlier TACO crop holdout scored **17/31 (54.84%)**, macro-F1 **0.45593**, with paper **0/3**. Different cohorts do not establish improvement or reliable autonomous sorting. Model-based disposal confirmation requires explicit material/content/local-acceptance verification. A decision receipt preserves the guidance and sources; a separate activity record remains self-reported, not measured diversion.

The community opens as a photo-led feed of actual submitted observations, with honest empty states rather than invented residents or impact totals. Residents can report dumping, overflowing bins, blocked drains, pollution, flooding, or suspected unauthorized tree clearing. They can support and follow issues, enlarge permitted report photos, add evidence or concerns, filter nearby/followed issues, and inspect a report timeline showing its original observation and reasoned moderator updates. Support indicates attention, not truth. Reports stay in the prototype and are not sent to authorities. A credential-protected review desk lets a moderator inspect evidence, save a reasoned status change and audit its history. Followers receive in-app updates. A review does not certify an agency finding. The profile privacy panel exports only cookie-linked records and offers explicitly confirmed clearing of private activity, inbox and preferences, while preserving contributions and ownership. It is not a verified account or deletion of all public data. Authors can separately withdraw an owned report from public display with explicit confirmation; private/protected records and earned recognition remain, and linked notification text becomes generic.

A private browser profile turns participation into a clear next step: UTC-daily challenges link to useful actions, earned badges show actual milestones, and levels derive from a persisted points ledger. Points recognize available image classifications, self-reported disposals, reports, evidence on another session’s report, and a report’s first moderator-reviewed resolution. Daily caps and duplicate guards limit repeat rewards; support and follows earn none. Points have no cash value and do not measure environmental outcomes. The profile is cookie-linked prototype identity, not a verified resident account. Clearing private history retains a minimal reward ledger to prevent repeat awards; full rules and retention are documented in `docs/rewards-rules.md`.

Location-based adapters are coded for OpenStreetMap disposal points and potential pollution-source exploration, Open-Meteo weather and CAMS-modeled air quality, GloFAS modeled river discharge, and recent Sentinel-2 scene discovery. Live weather, CAMS air quality, GloFAS, ERA5 and Sentinel-2 catalogue requests succeeded in a dated Delhi validation run. OpenStreetMap collection/source lookup was unavailable in that run; unavailable states replace missing results rather than fabricated facilities. Scene metadata and available thumbnails support exploration, not raster change detection. A bounded national NDMA Sachet RSS/CAP preview preserves agency instructions, issue/expiry, area and severity, distinguishing expired/cancelled/unknown-validity messages. It is not location matched or an all-clear service; users must check the official portal.

The dedicated water workspace separates near-term calendar-day outlooks from seasonal 30/90-day precipitation comparisons against a 1991–2020 ERA5 baseline. It requires complete records and at least 20 seasonal baseline years, displays reporting lag, and declines to invent missing percentiles. A hypothetical water-balance calculator, English/Hindi research briefs, and an evidence/methods view make assumptions inspectable. These are original statistics and interface work, not a reproduced trained flood model or certified warning.

## How we built it

The app uses Python's standard-library HTTP server, SQLite, and a responsive HTML/CSS/JavaScript client. Browser sessions identify local activity. Provider requests go through the backend; sources, timestamps, availability and limitations are visible.

We began with generic ImageNet transfer learning, compared ResNet18 with EfficientNet-B0 on validation, and evaluated the frozen winner once. Its 90.89% score on 505 same-source TrashNet images did not transfer: only 45% on 40 source-distinct crops. A separately preserved RealWaste research round also failed to establish robust cross-source performance and has an unresolved upstream license conflict.

The current model initializes from the original model, not RealWaste weights. It trains on 89 newly licensed TACO source crops plus 1,515 original training images, with balanced expected source sampling. The 149-photo cohort excludes both consumed external sets by source ID/hash; 29 validation photos select epoch 4 before a 31-photo final test. Validation macro-F1 improved from 0.345 for the unmodified baseline to 0.674 for adaptation. The final 54.84% test result and its limits are displayed honestly; test scores did not choose the checkpoint. These test cohorts differ from earlier external sets, so percentages are not a controlled improvement comparison. The new phone-photo test was held out from training, checkpoint selection and threshold tuning; nothing was retuned after scoring. It evaluated original whole-image bytes, not the browser JPEG re-encoding path. Historical pixel-overlap screening covered 244 available prior images; 6,114 referenced images were missing, and physical-item, photographer, site and time independence are unverified. See `docs/phone-evaluation.md` for the frozen plan, review decisions, hashes and Bower / Sugi Group AB dataset attribution. Individual CC BY attribution, split hashes, configs, histories and confusion matrices accompany the build. All suggestions still require confirmation. Models do not infer hazardous contents, local acceptance or environmental savings.

## Environmental benefit

We aim to improve disposal decisions and documentation of shared local problems. Usage and outcomes are separate: scans measure engagement, disposal confirmations are self-reported, and verified collection or material weights would provide stronger outcome evidence. Clicks and votes are not converted into carbon savings.

A proposed counterbalanced pilot will compare disposal-choice correctness and task time with and without assistance; the reproducible protocol is in `docs/pilot-protocol.md`. No user pilot, measured landfill diversion, or emissions reduction has been completed.

## Challenges

Disposal depends on composition, contamination and local acceptance. Community popularity can be mistaken for verification. Satellite scenes, modeled grids and ground measurements are different evidence. The current build makes missing providers explicit, preserves the national scope and validity of official messages, and keeps manual guidance functional. Actual Chromium tests exercised the main journeys, moderation, downloads and responsive screens at 1440, 390 and 320 pixels. Camera/GPS permissions and physical mobile devices remain untested.

## Accomplishments

We implemented manual guidance, action history/export, persistent reports, evidence, concerns, support, following and an in-app inbox. Automated API, hydrology, model-pipeline and frontend checks are recorded in `docs/validation.md`. A separate real Chromium run exercised image fallback, decision receipts, session isolation, community/moderation and water workflows with no uncaught page errors or horizontal overflow at tested widths; actual screenshots are saved in `artifacts/browser-qa`. These establish local behavior and pipeline safeguards, not recognition accuracy, forecast skill, production readiness, or measured environmental outcomes.

## What we learned

An observed vegetation change does not establish illegality. A modeled AQI estimate is not a nearby sensor. River discharge is not street-level flooding. Recorded actions are not measured landfill diversion. Making these distinctions visible is part of trustworthy environmental software.

## What's next

Improve field-photo recognition using new development data and a new untouched evaluation set; verify local collection acceptance; expand provider and physical-device/accessibility coverage; add production identity and moderation operations; and pilot one campus/city. Satellite change analysis, causal source attribution, calibrated flood/drought forecasting and location-matched comprehensive alert delivery require separate data and evaluation.

## Built with

Python, SQLite, HTML, CSS, JavaScript. Coded provider adapters: OpenStreetMap/Overpass, Open-Meteo, CAMS, GloFAS, Sentinel-2 STAC. Model pipeline: PyTorch, torchvision, Pillow and NumPy; selected ResNet18 with full checkpoint/config/history/evaluation records. A separate legacy Hugging Face adapter is optional and is not the demonstrated model. NDMA Sachet provides a bounded national RSS/CAP preview; IMD is an external official-information link.

## Walkthrough and source

The existing captioned local demo, recorded before the latest community/profile refresh, is `artifacts/greenshift-demo.webm`, with actual response, receipt, screenshots and credits in `artifacts/final-demo-v3`. It shows a real plastic suggestion and explicit verification; one example is not a benchmark. No media have been uploaded.

The source README supplies local setup. `docs/walkthrough.md` supplies the complete text walkthrough. `docs/model-card.md` and `docs/research.md` document provenance and research. Team members and authenticated Devpost declarations must be entered in the submission form.


Official alert context: selected points can be compared with supported geometry actually published in sampled CAP messages; names/geocodes are not geocoded. Current live sample has no usable geometry, so applicability remains unknown. Cached expiry is reassessed and exact sampled update/cancellation references are displayed. This is not exhaustive location-matched delivery or an all-clear service. See alert-context.md for actual evidence and limits.

## Credits and submission readiness

Dataset, pretrained-model, provider and code-license credits are in `docs/credits.md`, `docs/model-card.md` and the accompanying TACO attribution manifests. The recording photo has its own CC BY 2.0 credit in `artifacts/final-demo-v3/MEDIA-CREDITS.md`; preserve it when sharing. Restricted RealWaste research weights are excluded from the intended release. The community/profile refresh uses original code and assets.

The [official overview](https://green-shift-hacks.devpost.com/), [rules](https://green-shift-hacks.devpost.com/rules) and [schedule](https://green-shift-hacks.devpost.com/details/dates) were publicly rechecked on 14 November 2026. They require a complete story, team, demo or walkthrough, and source or clear build instructions by **17 November 2026, 5 PM EST (18 November, 3:30 AM IST)**. Eligibility and team declarations still require user confirmation. The previously inspected authenticated form fields are recorded in `docs/requirements.md`; this refresh did not reopen or change that form. No publishing or submission occurred.


Further robustness check: a frozen SigLIP-feature candidate improved development validation but failed to improve a new25-photo paired comparison. Both models scored15/25; the existing model had higher macro-F1. We retained the existing model and manual verification. The25-photo and100-photo cohorts differ; neither is an Indian user pilot or reliable autonomous sorting evidence.
