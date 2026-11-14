# Official alert context — 14 November 2026

The app reads a bounded sample from the official NDMA Sachet RSS/CAP feed. It preserves agency, area description, severity, language, instructions, issue/effective/expiry times, references and original source links. It never issues an emergency warning or sends reports to an agency.

When a user selects a location, the API compares that point only with supported geometry actually supplied in the CAP message. Regional closed, nondegenerate, simple polygons use a planar latitude/longitude containment check with boundaries included; circles use great-circle distance and the published radius in kilometres. Missing, invalid, overly complex (>512 polygon vertices) and dateline-spanning geometry is unknown. Area names and geocodes are not geocoded, and no municipal boundary is invented. An inside result is a comparison with published geometry, not a validated assessment of the user's hazard exposure. Outside/unknown/no messages are never an all-clear. All sampled messages remain visible.

Validity is reassessed at response time, even when the official payload is cached. Original retrieval timestamps remain visible. A sampled Update/Cancel can identify an older message only through an exact sender/identifier/sent reference and a non-earlier issue time; the old message stays visible with a link to the newer agency source. Missing updates outside the sample cannot be resolved. The prototype is not exhaustive, continuously monitored, push delivery or a certified emergency service.

Technical references: [OASIS CAP 1.2 specification](https://docs.oasis-open.org/emergency/cap/v1.2/CAP-v1.2-os.html), [NDMA RSS subscription information](https://sachet.ndma.gov.in/CapFeed). This is an original, bounded implementation; standards research does not certify conformance or operational warning accuracy.

## Actual evidence

`python scripts/check-alert-context.py` fetched 11 real language-specific messages. None supplied usable polygon/circle geometry in this sample, so every Delhi city-centre comparison correctly remained unknown. This demonstrates live parsing and the unknown state; it does not validate a positive local alert match. Evidence: `artifacts/alert-context-live.json`.

`python scripts/browser-alerts-qa.py` exercised the actual local HTTP server and official feed at desktop/390px widths using temporary storage and public city-centre coordinates, not user GPS. Both showed 11 unknown-applicability messages, supported refresh, produced no page errors and had no horizontal overflow. Screenshots/results are in `artifacts/alert-context-browser`.

Synthetic tests separately exercise polygon/circle boundaries, coordinate ordering, invalid/missing/self-intersecting/dateline geometry, mixed valid/invalid areas, expiry after caching, exact update references and API coordinate validation. These are software tests, not real warning precision/recall measurements. No synthetic alert is presented as a live agency message.
