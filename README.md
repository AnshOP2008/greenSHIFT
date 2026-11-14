# greenSHIFT


**Sort waste. Surface local problems. Understand environmental change.**

A local, responsive environmental action prototype prepared for Green Shift Hacks. No public deployment or hackathon submission has been made.

The packaged model is the v3 litter-adapted ResNet18: **17/31 correct (54.84%)**, macro-F1 **0.45593 across five represented classes**, including **0/3 paper**. The test has no trash targets. This small same-source object-crop holdout does not establish user-photo accuracy. See [v3 evidence](docs/litter-round-v3.md).

## Run

Requires Python 3.10+; core application has **no third-party dependencies**.

```powershell
python server.py
```

Open **http://127.0.0.1:8787**. If that port is occupied, set `$env:PORT="8788"` first. Stop with Ctrl+C. Data persists in `data/greenshift.sqlite3`; do not share that directory with the submission source.

## What works / what remains

| Component | Implemented behavior | Verification / limitation |
|---|---|---|
| Waste guidance | Manual material and contamination selection; sourced sorting routes; decision-receipt export; disposal confirmation | Core works without an ML model; local collector acceptance is not verified |
| Image recognition | Upload/camera input; optional six-class local classifier; explicit unavailable fallback | Current v3: 54.84% (17/31), five-class macro-F1 0.45593, paper 0/3 on a small crop holdout; suggestions require explicit verification |
| Community | Reports, evidence, concerns, support votes, follows, in-app updates, credential-protected review desk and audit history | Persistent SQLite and HTTP-handler tests; anonymous browser identity, not verified residents |
| Activity | Private browser-session history, counters and JSON export | Disposal actions are self-reported, not measured diversion |
| Disposal options | Overpass lookup of mapped recycling points with source and retrieval time | Latest live Overpass call unavailable; no invented collection points |
| Environment | Open-Meteo weather, CAMS modeled US AQI, rainfall history/forecast, GloFAS discharge | Live weather/CAMS/GloFAS/ERA5 verified in a dated Delhi run; see docs/live-providers.md |
| Potential sources | Mapped industrial/landfill/power activities | Investigation leads, not proven emissions or causal attribution |
| Satellites | Recent Sentinel-2 catalogue scene discovery and source links | No raster change detection, illegal-clearing determination, or validated predictive model |
| Warnings | Descriptive rainfall/discharge context and links to authoritative India alerts | National NDMA Sachet RSS/CAP preview ingested; no local matching, push or validated predictive model |
| Water intelligence | Separate outlook, seasonal 30/90-day precipitation percentile, scenario, methods views and English/Hindi brief export | Original statistics, ≥20 complete seasonal baseline years, explicit lag; no validated hazard classifier or certified warning |
| User interface | Responsive local web app, empty/error/low-confidence states | Real Chromium desktop/390px/320px journeys and screenshots; camera/GPS and physical devices untested |

## Main walkthrough

See [docs/walkthrough.md](docs/walkthrough.md) for the judge-facing walkthrough. A practical first path is:

1. Choose a location manually (suggested starting coordinates are explicitly labeled, not GPS).
2. Open **Waste scanner**, choose **Prefer to choose the material yourself?**, select a material, and request guidance.
3. Check material/contamination instructions, then record a disposal action only if completed.
4. Open **Community** and create a report with a non-sensitive description and chosen coordinates.
5. Support/follow the report and add evidence. A second browser profile creates a separate anonymous session for notification testing.
6. Open **Environment** and **Disposal nearby**. Live results require outbound network access; failures never generate substitute readings or locations.

## Optional image model

For reproducible GPU training and the Colab alternative, see [training access](docs/training-access.md). The current checkpoint and evaluation are in `models/greenshift-selected`; `models/final-evaluation` records the historical v1 architecture comparison. A prepared script is not a measured model result. Your existing GPU login remains outside all source files.

Read [docs/model-card.md](docs/model-card.md) before enabling the model. Internet access and disk space are needed for optional dependencies/weights. No credentials are required for the public model.

```powershell
python -m venv .venv-ml
.\.venv-ml\Scripts\python.exe -m pip install -r requirements-inference.txt --index-url https://download.pytorch.org/whl/cpu
$env:GREENSHIFT_MODEL_PATH="models/greenshift-selected"
$env:GREENSHIFT_ENABLE_ML="1"
.\.venv-ml\Scripts\python.exe server.py
```

The selected trained bundle is already present in models/greenshift-selected; no upstream waste checkpoint download is needed for this route. Use the separate model-card instructions only for the optional Hugging Face adapter. Runtime inference reads a reviewed local bundle: transfer-learning state dictionaries use weights_only=True; the optional Hugging Face adapter reads safetensors. The model has six closed-set classes and cannot establish contamination, recyclability, hazardous contents, or correctness probabilities. Training/evaluation scripts and actual run records are included. Current performance is limited: **54.84% on 31 held-out TACO crops**, including no correct paper predictions. Historical v1 reached 90.89% on 505 TrashNet images and 45% on 40 source-distinct crops; these are different checkpoints and tests, not a controlled improvement comparison. V2 RealWaste weights remain restricted research pending rights review. No local-user accuracy or contamination/hazard recognition is established.

## Verify

```powershell
python -m unittest discover -s tests -v
python -m unittest discover -s ml -p 'test_*.py' -v
node --check public/app.js
node --test tests/frontend.test.cjs tests/water-ui.test.cjs tests/privacy-ui.test.cjs
```

Real browser QA: `python scripts/browser-qa.py` (requires optional Playwright/Chromium). It uses disposable storage and produces screenshots plus a silent walkthrough. See [browser QA](docs/browser-qa.md) and [live providers](docs/live-providers.md).

Node is needed only for frontend checks, not to run the app. API tests use actual HTTP parsing over in-memory streams and real temporary SQLite databases. They do not prove a public deployment or live-provider connectivity. See [docs/validation.md](docs/validation.md) for exact results and remaining checks.

## Submission materials

Actual captioned demo: `artifacts/greenshift-demo.webm` (about two minutes, silent). It shows actual v3 inference, explicit material verification, community/moderation and water workflows. Current recording evidence and media attribution: `artifacts/final-demo-v3` and `artifacts/final-demo-v3/MEDIA-CREDITS.md`. Earlier model journeys are retained in `artifacts/browser-ml-confirmed`. Read the media attribution before sharing; no assets have been uploaded.

- [Requirement checklist](docs/requirements.md) — mandatory vs recommended items; account-specific questions still unverified.
- [Devpost project story](docs/submission.md) — truthful copy reflecting the implementation.
- [Walkthrough](docs/walkthrough.md) and [three-minute demo script](docs/demo-script.md).
- [Research and differentiation](docs/research.md), [model card](docs/model-card.md), [source credits](docs/credits.md).
- [Design research](docs/design-research.md), [water methodology](docs/water-methodology.md), [water evaluation](docs/water-methods.md), [compute constraints](docs/compute.md).
- [Backend operations](docs/backend.md), [project progress](docs/progress.md), [deployment notes](docs/deployment.md).

## Privacy and deployment

This server is intended for local use. Anonymous cookies identify browsers; clearing them creates a new identity. Precise report coordinates and submitted images are visible to other users of the same server. Avoid personal/sensitive data and only share images you have permission to use. No reports are sent to authorities. The national alert preview preserves official agency messages; greenSHIFT does not issue emergency warnings.

Do not expose the standard-library HTTP server directly to the public internet. Production needs identity, HTTPS, abuse controls, moderation operations, retention/deletion policies and an appropriate hosting/data architecture. Environment settings are listed in `.env.example` (the server does not automatically load that file). No charges or external publishing are authorized by this build.



Official alert context update: selected points can be compared with supported geometry actually published in sampled CAP messages; names/geocodes are not geocoded. Current live sample has no usable geometry, so applicability remains unknown. Cached expiry is reassessed and exact sampled update/cancellation references are displayed. This is not exhaustive location-matched delivery or an all-clear service. See docs/alert-context.md for actual evidence and limits.


Latest verification (14 November, after alert-context and frozen-feature work):120 software checks passed (72 Python API/data/alerts,31 ML/data/probe guards,17 JavaScript). Actual official-alert browser checks also passed desktop/390px, with11 live messages whose location applicability correctly remained unknown. Frozen DINOv2 probe result is development-only and did not beat v3; see docs/frozen-feature-probe.md from project root. It was not promoted.


Current privacy/release verification:123 software checks pass (74 Python,31 ML guards,18 JavaScript). The avatar privacy panel exports only cookie-linked data and offers explicitly confirmed private-history clearing; contributions and ownership remain. The actual packaged source/weights pass scripts/verify-release.py with temporary storage. See docs/privacy-controls.md and artifacts/release-verification.json; this is not a clean dependency install or public deployment.
