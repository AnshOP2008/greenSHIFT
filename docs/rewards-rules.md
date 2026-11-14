# Participation points

Points recognize recorded participation in this local prototype, not verified environmental impact. They have no cash value. Anonymous browser sessions are not verified people or accounts. Existing historical activity is not backfilled into rewards.

| Recorded action | Points | Maximum rewarded per UTC day |
| --- | ---: | ---: |
| Available image classification | 1 | 3 |
| Self-reported disposal log | 5 | 3 |
| New community report | 5 | 2 |
| Evidence on another session's report | 3 | 3 |
| Moderator marks your report resolved | 10 | Once per report, lifetime |

Support votes and follows earn no points. Evidence on your own report earns no points. Repeating identical evidence on the same report earns no extra points. Reposting an identical report (same title, description, category, coordinates and photo) within a UTC day earns no extra points; records can still be saved. A resolution reward cannot repeat after reopening or status toggles; moderator review is not agency certification.

A scan earns points only from an available image classification response; posting a scan activity log earns no points. The SHA-256 digest of the actual decoded image bytes prevents repeated rewards for that image in the same UTC day, without storing the image in the reward ledger. Identical disposal activity type, title and details within the same UTC day earns points once. Clients may supply an `event_key` of 8â€“100 ASCII letters, digits, underscores or hyphens: repeating that request key in the session never earns again, even with changed content. Activity records can still be saved when points are capped or already recorded. Daily challenges count rewarded actions, and reset at midnight UTC.

Levels start at 0 (Seed), 25 (Sprout), 75 (Grower), 150 (Caretaker), 300 (Community steward), and 600 (Green champion). The final level remains open ended. Badges reflect actual rewarded event counts: first scan, first disposal, first report, first evidence on another report, first reviewed resolution, and ten disposal logs. No invented users, activity, diversion amounts, or carbon savings are used.

Progress is private to the current browser ownership cookie. Clearing private activity history retains a minimal reward ledger containing session ownership, opaque action keys, action kinds, awarded points, and UTC timestamps. This prevents earning the same rewards again after clearing history. Titles, descriptions, images and coordinates are not stored in the ledger; content deduplication uses SHA-256 digests. Browser uploads are consistently JPEG re-encoded; the image digest applies to the bytes received by the API, not a semantic identification of the same physical object. Different encodings, edits and new browser identities can evade exact deduplication; daily caps only bound this within each session. The privacy export includes owned recognition kinds, points and timestamps without raw session identifiers or deduplication keys. Clearing cookies loses access to this session; it does not merge recognition into a new session.

The live rule definitions are available from `GET /api/progress/rules`; scoped progress is available from `GET /api/progress`. Public report status timelines contain review status, note and timestamp, without moderator or session identifiers.

Withdrawing an authored report from public Community earns no new points and does not remove existing rewards or reset duplicate safeguards. The private authored record and protected review copy remain. Withdrawal is a visibility/privacy action, not permanent erasure or proof of an environmental outcome.
