# Report withdrawal

Owners can withdraw a public report using the browser session that created it. The profile reads `GET /api/my-reports`, which returns only that session’s report summaries, including withdrawn reports. It omits images, coordinates, descriptions and evidence to avoid repeatedly transferring full image threads. The ownership-filtered privacy export retains the original authored report. Losing the ownership cookie means this anonymous prototype cannot establish ownership; it does not offer identity recovery.

`POST /api/reports/{id}/withdraw` requires the exact JSON confirmation `{"confirmation":"WITHDRAW THIS REPORT"}`. A different session receives 404. Repeating an owner withdrawal is idempotent: the original timestamp stays fixed and no extra notification or reward is created.

Withdrawal removes a report from `GET /api/reports` and blocks votes, follows, new evidence, and moderator status changes. The private owner list retains report metadata, with `withdrawn: true` and `withdrawn_at` set. Configured moderators can retain the original content in the protected review queue, flagged as withdrawn. Unauthenticated review access remains prohibited.

All stored notifications linked to the report are replaced with generic withdrawal text, removing the report title and old status notes. Existing followers receive one generic withdrawal update. No nearby notification, email, agency contact, or external message is triggered. Content already seen, copied, exported, or captured outside this server cannot be recalled.

This is withdrawal from public display, not permanent deletion. Reports, images, coordinates, contributed evidence, support/follow records, moderation history, and the minimal reward ledger remain stored. Existing earned recognition is preserved; withdrawal creates no XP event. The ownership-filtered privacy export includes report withdrawal timestamps and continues to export only the session's own contributions. Clearing private history is separate and does not delete these retained records.

The nullable `reports.withdrawn_at` column is added automatically when opening an existing database. Existing rows remain active with a null timestamp. Availability checks and report mutations share a SQLite write transaction, so a concurrent mutation cannot add evidence or recognition after withdrawal commits.

Validation: `python -m unittest discover -s tests -p test_withdrawal.py` exercises real HTTP parsing through in-memory byte streams, isolated SQLite databases, session ownership, confirmation, idempotence, filtering, private/protected retention, blocked actions, notification redaction, preserved rewards, and repeated migration.
