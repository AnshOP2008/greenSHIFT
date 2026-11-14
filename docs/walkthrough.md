# greenSHIFT: complete text walkthrough


The packaged v3 litter-adapted ResNet18 was tested unchanged on **100 original whole phone photographs**, balanced across cardboard, glass, metal, paper and plastic: **49/100 correct (49%)**, versus a **20% majority-class baseline**, and five-class macro-F1 **0.5005**. The frozen checkpoint was not retrained, selected or tuned on this test. It is a restricted single-annotated packaging/item convenience sample selected through agent visual eligibility review, not a user pilot, human physical-material audit or deployment-accuracy estimate. Original image bytes were evaluated directly; the browser JPEG sanitization/re-encoding path was not tested. Historical pixel-overlap screening checked 244 available prior images, while 6,114 referenced images were missing. Physical-item, photographer, site and time independence are unverified. See [phone-photo evaluation](phone-evaluation.md) for provenance and the frozen records.

The separate earlier TACO object-crop holdout scored **17/31 correct (54.84%)**, macro-F1 **0.45593 across five represented classes**, including **0/3 paper**, with no trash targets. Different cohorts do not establish improvement. Neither test establishes reliable autonomous sorting, disposal correctness or environmental benefit. See [TACO v3 evidence](litter-round-v3.md).

This text accompanies the source/build instructions. No public deployment or Devpost submission has been made. The local URL works only on the machine running the app. Real Chromium journey checks and screenshots are available in `artifacts/browser-qa`; see `docs/browser-qa.md` for scope and limitations.

## Start

Install Python 3.10 or newer. Open a terminal in the folder containing `server.py`, run `python server.py`, and open http://127.0.0.1:8787. Core functionality needs no third-party Python dependencies. First run creates SQLite storage. Do not include a runtime database with private evidence/coordinates in shared source.

The application does not populate invented reports or environmental readings.

## Select a location

Choose **Choose your location**. Either select **Use my current location** and grant GPS permission, or enter a name, latitude and longitude and choose **Save location**. Suggested coordinates are not detected GPS. Manual entry remains available if permission is refused. The browser stores your selected location; requested location-based information uses it in provider queries.

## Complete disposal guidance without a model

1. Open **Waste scanner**.
2. Optionally choose a permitted JPEG, PNG or WebP under 4 MB. Compatible devices support camera capture. Uploading is not itself a classification.
3. Answer **Is there food or liquid residue?**. Use unknown material where composition is uncertain.
4. Expand **Prefer to choose the material yourself?**.
5. Choose plastic, paper, cardboard, glass, metal, organic, electronic, battery, sanitary or unknown. Select **Get disposal guidance**.
6. Read preparation instructions, clarification/caution, and linked sources. This is explicitly user-selected guidance, not an AI prediction or collector-verified acceptance decision.
7. Choose **Find disposal options**. This requests mapped collection points at your selected location. The latest live Overpass check returned unavailable; the app displays this failure without inventing collection points. It does not mean no collection services exist. Confirm accepted materials and hours before travelling.
8. Only after actually disposing, choose **I completed a disposal action**. If demonstrating, label the confirmation as a demo action. It is self-reported, not measured recycling or carbon savings.
9. Select **Save decision receipt** to download the material, contamination answer, guidance sources, local-acceptance uncertainty and limitations as JSON. This receipt does not certify disposal.
10. Open **My activity**, refresh to check persistence, and select **Export my activity** to download the profile's history as JSON.

The browser session is anonymous prototype identity, not a verified person/account. **Analyze this item** without model dependencies/weights gives an explicit unavailable response and keeps manual guidance accessible; no classifier output is invented.

## Report and follow an issue

1. Open **Community**, then **Report an issue**.
2. For a walkthrough, use a clearly fictional title such as `DEMO: overflowing bin example` and explain that it is a demonstration. Avoid personal accusations.
3. Choose dumping, overflowing bins, blocked drains, pollution, flooding, or suspected unauthorized tree clearing. Deliberately enter coordinates: reports/evidence are visible to users of this prototype server.
4. Add a photo only with permission to share it. Choose **Submit community report**.
5. Find the report in the photo-led feed. Select its photo to enlarge it; reports without photos have a labeled placeholder. Initial status is reported, not verified. Search, category, most-supported, following and nearby filters help find issues. Nearby uses a 25 km filter around your selected location.
6. Use the support/vote control. Support means attention, not truth. A browser session can toggle its vote; this is not production anti-fraud identity.
7. Select **Follow**. Inspect the **Report timeline** within **Evidence & location** for the reported event and moderator status notes/timestamps. Expand **Evidence & location** to see additions and open its OpenStreetMap location.
8. Choose **Add evidence** or **Flag a concern**, enter a description, optionally add a permitted evidence image, and save. A concern does not automatically verify or resolve a report. Votes and imagery do not establish clearing's illegality.
9. Open the top notifications button to inspect followed-issue updates. It is an in-app inbox. Browser-stored radius/digest preferences do not activate background filtering, push, SMS or authority contact.

Reports are never automatically sent to authorities. The operator can open `/moderate.html`, enter the separately configured moderator credential, review evidence, select a status and explain the evidence checked. Save review to record an audit entry and notify followers in-app, then Lock desk. The credential stays in page memory, not local storage. Do not expose it in source or a recording; a review is not agency certification.

## Inspect environmental context

Open **Environment** with a selected location. Coded adapters request weather, CAMS-modeled air estimates and GloFAS river discharge. Live weather, air and river calls succeeded in the dated provider validation; current failures remain possible and no substitute readings are inserted. See `docs/live-providers.md` for the exact snapshot.

On a network-connected machine, inspect these distinctions:

- Air estimates are modeled. US AQI is not relabeled Indian AQI or a nearby ground monitor.
- **Explore mapped potential sources** requests OSM candidates. Presence or wind alignment is exploratory, not causal source attribution.
- Rainfall/river discharge provide context, not calibrated street-flood warnings. Recent rainfall/dry-day summaries do not establish drought.
- **Find recent satellite scenes** requests Sentinel-2 metadata and available thumbnails. This is discovery, not raster change analysis, deforestation detection or pollution attribution.
- Open the Water intelligence **Official alerts** tab for the national NDMA Sachet RSS/CAP preview. Selected-point context is available only when a sampled CAP message contains supported geometry; names/geocodes are not geocoded. Applicability can remain unknown, and the sample is not exhaustive. Read issue/expiry, agency instructions and status, and open the original message; missing or expired messages never mean safe conditions. greenSHIFT does not issue official emergency alerts. IMD remains an external link.

Open **Sources & limitations** or **Data & methodology** to inspect provenance and boundaries.

## Optional image recognition setup

This needs network access, a reviewed model download, and an isolated environment. The trained bundle is available at models/greenshift-selected; see actual results and domain-shift limitations in docs/model-card.md. From the project root in PowerShell:

```powershell
python -m venv .venv-ml
.\.venv-ml\Scripts\python.exe -m pip install -r requirements-inference.txt --index-url https://download.pytorch.org/whl/cpu
$env:GREENSHIFT_MODEL_PATH = 'models/greenshift-selected'
$env:GREENSHIFT_ENABLE_ML = '1'
.\.venv-ml\Scripts\python.exe server.py
```

Review `docs/model-card.md` for provenance, supported labels, reviewed revisions, PyTorch platform considerations and evaluation. With setup successful, upload an image and select **Analyze this item**. Returned suggestions and alternatives remain experimental and require confirmation. Scores are uncalibrated; do not claim accuracy without evaluation. Private GPU credentials are unnecessary for the core app.

## Reproduce available checks

```text
python -m unittest discover -s tests -v
python -m unittest discover -s ml -p "test_*.py" -v
```

See `docs/validation.md` for current software counts, `docs/browser-qa.md` for the nine real Chromium journey groups and screenshots, and `docs/live-providers.md` for dated external responses. None establishes recognition accuracy, attribution, forecast skill, or environmental impact. Final account/submission steps are in `docs/requirements.md`.


## Water intelligence

Open Water intelligence in the sidebar. River outlook presents 1/2/3 UTC calendar-day forecast windows when data is available. Rainfall deficit compares 30/90-day modeled precipitation with complete season-matched 1991–2020 ERA5 windows; verify actual analysis date and lag. Missing data must show unavailable, never Normal. Scenario lab works without a network: adjust rainfall, assumed catchment area, runoff fraction and retention, then inspect cubic-metre arithmetic. No probability or inundation depth is produced. Evidence & methods explains validation boundaries. Choose English or Hindi and Export brief to review/download a research summary; nothing is sent. Hindi text is an unreviewed draft, not certified emergency phrasing. Switch light/dark theme using the header control.

## Inspect your private participation profile

Open **My progress** in navigation or select the avatar. Inspect your current level, XP, daily challenges, action journal and earned/locked milestones. Follow a challenge’s **Get started** link to its real workflow; there is no separate completion button that grants points without an action. Daily progress counts rewarded actions and resets at midnight UTC. Reload to check persisted progress.

Open **How points work** for the live rules. Available image classifications earn 1 XP (up to three per UTC day), self-reported disposals 5 (three), reports 5 (two), and eligible evidence on another session’s report 3 (three). The first moderator-reviewed resolution rewards its owner 10 XP once per report. Support/follows and your own-report evidence earn none. Duplicate image/disposal/request guards can save activity while awarding zero extra points. Historical activity is not backfilled; activity counters and rewarded totals have different scopes. Points have no cash value and do not certify environmental benefit. See [participation rules](rewards-rules.md).

Select **Privacy & data** to export cookie-linked records or explicitly confirm clearing private activity, inbox and preferences. Contributions and ownership remain. A minimal reward ledger is retained to prevent repeated rewards; exported recognition omits raw session IDs and deduplication keys. Cookie loss loses access to this private browser profile. This is not verified identity or deletion of all public contributions.


### Withdraw your own report

From **My progress**, find **Your community contributions**, choose **Withdraw from community**, read the notice and confirm. The public report/photo/location/evidence thread disappears from the next community refresh. Your private authored record and protected review copy remain; this is not permanent deletion. Earned XP remains, duplicate safeguards still apply, and followers see a generic withdrawal update. Only the creating browser cookie can withdraw; another profile cannot take ownership. Already seen/exported content cannot be recalled. Use **Refresh feed** to obtain current records without losing your search and sort selections.
