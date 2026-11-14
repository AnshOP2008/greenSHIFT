# Backend operations and API

Run `python server.py` from the project directory, then open
`http://127.0.0.1:8787`. Python 3.10+ is required; the HTTP/SQLite server has no
third-party dependency. The image model is separately optional.

This is a local demonstration server, not a hardened public service. Reports
are shared between browsers connecting to the same server. Activity and
notifications are scoped to an anonymous browser cookie. Anonymous sessions
are **not verified people**; clearing cookies creates a new identity. Do not
claim Sybil-resistant voting, verified residents, or municipal delivery.

SQLite records persist in `data/greenshift.sqlite3` by default. Stop the server
before copying its database. WAL/SHM companion files can exist while running.
`GREENSHIFT_DB` overrides the path. `PORT` defaults to 8787. The bind address
defaults to loopback; `GREENSHIFT_HOST` changes it, but does not add TLS,
authentication, or production security.

## API

Requests and responses use JSON. Browser requests must be same-origin.
Mutation bodies are capped at 7 MiB; attached JPEG/PNG/WebP data URLs are
limited to 5 MiB decoded and checked for matching file signatures. The server
does not strip metadata or perform malware scanning. The browser decodes and
re-encodes uploads as JPEG, with a maximum 1600-pixel edge, removing original
embedded metadata. This does not conceal visible faces, addresses or landmarks;
direct API clients must handle their own image privacy. Do not submit sensitive images.
Render report text as text, never unsanitized HTML.

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Server health and local-prototype label |
| GET | `/api/session` | Anonymous public identity alias |
| GET | `/api/my-reports` | Own report summaries, including withdrawn records; no images/coordinates/evidence payload |
| POST | `/api/reports/{id}/withdraw` | Confirmed owner-only public withdrawal; original storage/rewards retained |
| GET/POST | `/api/reports` | List latest 100 reports / create report |
| POST | `/api/reports/{id}/vote` | Toggle one vote per browser session |
| POST | `/api/reports/{id}/follow` | Toggle follow |
| POST | `/api/reports/{id}/evidence` | Add description and optional image |
| POST | `/api/reports/{id}/status` | Moderator-only status change with review note |
| GET | `/api/moderation` | Credential-protected review queue and latest 100 decision audit records |
| GET/POST | `/api/notifications` | List own updates / mark own notification(s) read |
| GET/POST | `/api/preferences` | Persist notification radius, categories, grouping, and optional location |
| GET/POST | `/api/activity` | List own history / record scan or self-reported disposal |
| GET | `/api/progress` | Own points, level, badges and capped UTC-daily challenges |
| GET | `/api/progress/rules` | Published participation rules and levels |
| POST | `/api/classify` | Optional local image inference; explicit unavailable fallback |
| POST | `/api/guidance` | National sorting baseline by manually selected material |
| GET | `/api/environment?lat=…&lon=…` | Weather, modeled air quality, river discharge context |
| GET | `/api/disposal?lat=…&lon=…` | Community-mapped recycling points within 5 km |

Report creation fields: `title` (5–120 chars), `description` (10–2000 chars),
`category`, `lat`, `lon`, optional `image`. Categories: `dumping`,
`overflowing-bin`, `blocked-drain`, `pollution`, `flooding`, `tree-clearing`.
New reports start `reported`; votes cannot change the status.

Configure a long random `GREENSHIFT_ADMIN_TOKEN` in the server environment
to allow moderator requests. Send `Authorization: Bearer <token>` on status
changes, together with `status` and `note` (10–1000 chars). Never expose the
token in the source, URL, screenshots, or normal visitor configuration. Statuses:
`reported`, `under-review`, `corroborated`, `resolved`, `disputed`, `duplicate`.

Open `/moderate.html` for the dedicated review desk. Enter the server operator's
credential there; it is kept only in page memory, cleared from the input after
login, and discarded on Lock desk or reload. No credential is written to browser
storage or URLs. The desk filters the latest 100 reports, displays submitted
evidence, requires a public review reason, and saves status changes with an
append-only decision history in SQLite. Followers receive the existing in-app
updates. A shared credential does not identify individual reviewers. Reviews
do not certify facts, establish legality, or imply municipal action. The audit
log is application-level history, not a tamper-proof external ledger.

The server sends anti-framing and camera/geolocation/microphone permission
headers for static pages. These are incremental browser protections, not a
substitute for HTTPS and production access controls.

Evidence and status changes notify followers and the report owner, subject to
their selected categories. Vote milestones (5, 10, 25, 50, 100) also notify
nearby users who explicitly saved a notification location and whose radius
includes the report. Without explicit notification coordinates there is no
nearby subscription. Radius does not limit followed report updates.

Preferences persist per browser-session identity. `radius_km` accepts 5, 25,
or 100; `digest` is a boolean; `categories` is a list of supported category
slugs (empty means mute all); optional `lat`/`lon` opt in to nearby attention
updates. Setting both coordinates to null disables nearby updates. A grouped
digest updates the existing unread attention notification for a report rather
than adding an entry for every milestone. Ungrouped mode retains one entry
per milestone. It is event grouping, not scheduled email. A milestone ledger
prevents repeated alerts when votes toggle across a threshold.

Notifications are in-app only, produced during server actions; no push service
or scheduled alert worker is connected. Report creation auto-follows the report
for its author.

Mutation rate limits: 30 actions per browser session per minute; report creation
additionally caps at 10/hour. These are prototype limits, not protection against
users creating multiple identities. Network-wide abuse controls, verified
identities, data-retention/deletion workflows, staffed moderation operations,
TLS/reverse proxy, backup/restore testing, and a legal privacy review are still
needed before public operation.

## Provider semantics and availability

Open-Meteo provider calls execute server-side in parallel with bounded timeouts
and a 10-minute cache. Source documentation:

- https://open-meteo.com/en/docs
- https://open-meteo.com/en/docs/air-quality-api
- https://open-meteo.com/en/docs/flood-api

The AQI scale is **US AQI**, and pollutant values are CAMS model estimates,
not local CPCB ground-sensor measurements. Current data times come from the
provider; `retrieved_at` is when greenSHIFT fetched the response, not when
a satellite passed overhead.

River data uses GloFAS simulated discharge, approximately 5 km grid. The
nearest grid cell can select the wrong river. Discharge is not inundation depth
or an official warning. Daily forecast/past rainfall totals are descriptive
context; dry days mean modeled rainfall below 1 mm. They do not establish
drought without an appropriate baseline. No causal pollution attribution model,
local satellite raster analysis, or official alert subscription is implemented.
The platform links to India's official Sachet portal rather than impersonating it.

Additional endpoints `/api/sources?lat=...&lon=...` and
`/api/satellite?lat=...&lon=...` return mapped activities and Sentinel-2
catalogue scene metadata respectively. The former queries industrial,
landfill, and power-plant map tags, which cannot establish emission activity
or causation. The latter queries Element 84 Earth Search's `sentinel-2-l2a`
collection for recent intersecting scenes and returns observation time,
tile cloud cover, thumbnail, visual raster, and source-metadata URLs.
Previews cover a full tile, not a cropped report location. No image-change
or deforestation inference is performed. Satellite catalogue documentation:
https://element84.com/earth-search/ and
https://earth-search.aws.element84.com/v1/collections/sentinel-2-l2a.
Both endpoints are cached for 30 minutes and return explicit failures.

Recycling-point lookup queries OpenStreetMap via Overpass and caches for 30
minutes. Locations are community-mapped, **not verified greenSHIFT partners**.
Missing accepted-material or opening-hour tags mean unknown. Confirm service
availability with the operator. OpenStreetMap data attribution:
https://www.openstreetmap.org/copyright. Query language reference:
https://wiki.openstreetmap.org/wiki/Overpass_API/Overpass_QL.

Provider failures return `available:false` and a helpful message. No fabricated
measurements, warnings, locations, community reports, or impact estimates fill
missing data. Empty results and failed lookups are distinct states.

## Verification

The additional `/api/water?lat=...&lon=...` endpoint summarizes one-, two-,
and three-day UTC calendar windows and calculates empirical season-matched
30-/90-day rainfall percentiles from ERA5 archive records when complete
recent and historical windows are available. Delayed reanalysis uses an
explicit older `as_of` only within a ten-day lag limit. This is not SPI,
an operational warning, or a locally validated predictor. See
[water-methodology.md](water-methodology.md) for exact formulas, sample
requirements, provenance, gaps, and temporal boundaries.

Run `python -m unittest discover -s tests -p test_api.py -v`.
The API regression tests pass through the actual HTTP parser and request
handler over in-memory byte streams, and exercise real temporary SQLite
storage. They cover session isolation, persistence, vote toggles, notification
privacy, moderator authorization, invalid images/coordinates, cross-origin
mutations, limits, unavailable providers, and past-versus-forecast totals.

The earlier executor socket-denial record is historical. Real Chromium socket-based journeys and live provider retrieval were subsequently verified; see docs/browser-qa.md and docs/live-providers.md. In-memory tests alone still do not prove provider availability. Current Overpass failures remain explicit.


## Private live backups

`scripts/backup-database.py --source data/greenshift.sqlite3 --output data/backups/greenshift-snapshot.sqlite3` uses SQLite’s online backup API, verifies integrity, closes connections and refuses to overwrite an existing destination. Choose a fresh neutral destination each time. A disposable WAL-mode test verified independent reopening and that later source writes do not alter the snapshot. Backups contain private images, locations and session ownership; keep them under excluded private storage and never publish them. Restore into a separate isolated environment first; this helper does not replace a production retention, encryption or disaster-recovery policy.
