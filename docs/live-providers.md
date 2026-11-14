# Live provider validation — 14 November 2026 IST

Reproduce from the project root with `python scripts/check_providers.py`. This makes a bounded set of real outbound requests and saves the full response evidence to `artifacts/provider-check.json`. Default coordinates are Delhi city centre (28.6139, 77.2090), not a user's position. This artifact has no personal account or authentication data. Provider responses are a dated snapshot, not evergreen demo readings.

Run retrieved at 2026-11-13T20:17:41Z (14 November, 01:47 IST):

| Provider | Observed result |
| --- | --- |
| Open-Meteo weather | Available; current temperature/wind and daily precipitation; UTC; precipitation mm |
| Open-Meteo CAMS air quality | Available; modeled US AQI and pollutant concentrations, not CPCB observations |
| Open-Meteo GloFAS | Available; daily modeled river discharge; not inundation depth |
| ERA5 recent + historical archive | Available; analysis ends 7 November, explicitly delayed 5 days relative to desired 12 November UTC |
| Seasonal 30-day precipitation | 34.0 mm; 30 complete baseline years; empirical percentile 93.33 |
| Seasonal 90-day precipitation | 149.2 mm; 30 complete baseline years; empirical percentile 23.33 |
| Element 84 Sentinel-2 STAC | Available; three real catalogue scenes, most recent 11 November |
| OpenStreetMap via primary Overpass | Both collection points and mapped activities unavailable in this run; honest error states returned |
| Official NDMA Sachet RSS/CAP | Available; eight latest feed items sampled; eleven language-specific CAP information records; zero detail failures |

These values establish connectivity and demonstrate calculation behavior at one location and time. They do not establish forecast accuracy, model calibration, observed drought/flooding, source attribution, collector availability, or environmental benefit. Provider response caching means retrieval time can differ from the time a user opens the view.

## Official alerts

The [NDMA RSS subscription page](https://sachet.ndma.gov.in/CapFeed) documents subscriptions. The [WMO alerting authority registry](https://alertingauthority.wmo.int/authorities.php?recId=331) also identifies the [all-India RSS feed](https://sachet.ndma.gov.in/cap_public_website/rss/rss_india.xml). The retrieved feed declares `public domain`. greenSHIFT reads that feed and only its official same-host CAP message links, without authenticating or contacting any agency.

`alerts.py` preserves sender, language, issue/effective/onset/expiry timestamps, event, severity, urgency, certainty, agency instruction, area description, update/cancellation type, references and source. It displays only Actual/Public CAP messages. Expired, cancelled, not-yet-effective and unknown-validity messages are explicitly distinguished. It does not infer expiry from headline prose. XML size limits, entity/DTD rejection and link allowlisting bound ingestion.

`GET /api/alerts` caches a national eight-item preview for five minutes. This is **not location matched**, exhaustive, push delivery, or a continuously monitored emergency warning service. The water workspace has an Official alerts tab with original agency instructions and source links. Multiple language records can refer to the same alert. Update references remain available in the API; automatic supersession resolution is not claimed. Users should consult the official portal for the current complete situation. Feed failures, no messages, expiry and cancellation never indicate an all-clear.

Parser tests use synthetic fixtures solely to check metadata, test/private exclusion, validity states, hostile links/entities and partial failures. Hydrology contract tests reject explicit non-mm rainfall, incompatible discharge units and non-UTC daily windows, and preserve selected model-cell coordinates for audit. No operational flood/drought classifier has been trained or evaluated.

The reader honors official ETag conditional retrieval (`If-None-Match`). HTTP 304 reuses the previous XML body and original content retrieval timestamp; it never turns a not-modified response into an empty feed. Server request checks and original feed-content retrieval are separately exposed. A regression test exercises the 200→304 path. Both primary Overpass and the alternative kumi endpoint were independently tested once with an 18-second timeout; both timed out, so adding retries was not justified.

Latest reproducible evidence artifact regenerated at 2026-11-13T20:20:40.170052+00:00 with the same provider availability outcomes and rainfall statistics as the initial run above.

A subsequent single bounded primary Overpass GET (same Delhi recycling query encoded as `?data=`) returned HTTP 502 Bad Gateway in 0.66 seconds. POST-to-GET substitution therefore did not establish working facilities and was not adopted.
