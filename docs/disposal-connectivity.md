# Disposal provider connectivity — 14 November 2026

A bounded check of additional publicly documented Overpass endpoints did not establish a usable fallback. Private.coffee timed out after20.484seconds; VK Maps failed certificate verification after0.469seconds. Certificate validation stayed enabled, and neither endpoint was retried. No facilities or acceptance claims were fabricated. Private.coffee is the renamed Kumi service, not an independent backend.

Sources: [OSM public instance list](https://wiki.openstreetmap.org/wiki/Overpass_API#Public_Overpass_API_instances), [Private.coffee operator terms](https://overpass.private.coffee/), [Overpass usage guidance](https://dev.overpass-api.de/overpass-doc/en/preface/commons.html). Public instances are not a guaranteed production backend. The app retains its explicit unavailable state and selected-area map link; local acceptance still requires confirmation.

Reproduce only when justified by changed conditions: scripts/check_disposal_endpoints.py makes one bounded query per documented candidate. Actual evidence: artifacts/disposal-endpoint-check.json. No operator was contacted, and no data was sent to authorities. This is a connectivity record, not proof that the mapped locations themselves are absent.


Follow-up connectivity check: a bounded GET to the primary endpoint returned HTTP502 in0.58seconds. No endpoint retry or certificate bypass was used. Response handling now rejects Overpass remark/partial-execution responses and missing/non-list elements for both collection discovery and source exploration, rather than presenting a successful empty search. A completed elements=[] response remains distinct. Three focused software tests cover these cases; this does not restore live provider availability.
