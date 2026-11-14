# Deployment preparation

The included server is runnable locally with Python 3.10+ and SQLite; no public deployment is claimed or authorized. It defaults to loopback. A hosted URL is a useful extra, not a requirement specified on the public event page rechecked on 14 November 2026; authenticated overview/details/finalization fields were inspected read-only.

## Reproducible local demo

1. Extract the source package into a new folder.
2. Run `python server.py` and open `http://127.0.0.1:8787`.
3. Follow `docs/walkthrough.md`. Network data/model dependencies are optional and must be explicitly distinguished when unavailable.
4. For recognition, install the optional environment and cached model documented in `docs/model-card.md`.

## Public hosting gate

Choose a host with Python, persistent disk for SQLite (or migrate to an appropriate managed database), TLS and outbound HTTPS to the documented providers. Model inference requires enough memory and a host suitable for PyTorch; do not deploy these weights in a constrained edge isolate.

Before exposing it: replace the development server with an appropriate application stack, implement verified identity and production moderation operations (the local review desk is not a production identity system), set secure cookies/TLS, review upload handling/metadata/privacy, introduce network-wide abuse controls, backup/restore and retention/deletion, and confirm provider/model licensing and usage limits. Anonymous session voting is not resistant to users creating multiple profiles. Do not send genuine reports to a demo database without consent.

No vendor account, paid plan, source upload, public URL or authority-report delivery has been created. The public national Sachet RSS/CAP preview reads official information without sending reports or representing an agency partnership. `.env.example` documents current settings; do not put secrets into public source or the browser.

## Reviewable local artifacts

Run `python scripts/browser-qa.py` for disposable browser integration checks, actual screenshots and a silent local walkthrough; run `python scripts/check_providers.py` for a dated provider connectivity record. Both require their documented optional dependencies/network. Gallery exports use Devpost's recommended 3:2 ratio; upload only after authorization. Keep runtime SQLite, private source photos, account identifiers, SSH configuration, temporary credentials and local virtual environments out of the shareable archive. Review the final model card and upstream model/data licenses before bundling any checkpoint.

Current submission assets: `artifacts/greenshift-demo.webm`, with evidence and credits in `artifacts/final-demo-v3`, and v3 checkpoint/evaluation in `models/greenshift-selected`. Exclude restricted RealWaste v2 weights from an ordinary package pending rights review. Prepared local assets still require a judge-accessible delivery route.


Official alert context update: selected points can be compared with supported geometry actually published in sampled CAP messages; names/geocodes are not geocoded. Current live sample has no usable geometry, so applicability remains unknown. Cached expiry is reassessed and exact sampled update/cancellation references are displayed. This is not exhaustive location-matched delivery or an all-clear service. See alert-context.md for actual evidence and limits.


## Extracted-release verification

Install optional `requirements-qa.txt` and Chromium, then run `python scripts/verify-release.py` after packaging. It extracts the bundle’s selected weights and nested source archive into a temporary directory, serves that copy with isolated SQLite, verifies checkpoint-bound metrics, real inference, manual guidance, reports, participation rules/ledger and confirmed private-history clearing. Real Chromium renders the extracted profile/rules dialog and320px layout. It then records the bundle SHA-256 in `artifacts/release-verification.json`. The report is a sidecar to avoid a self-referential archive hash. Existing declared ML dependencies are used; this does not establish a clean dependency installation, public hosting, production identity or environmental impact.


For a reviewed HTTPS deployment, set GREENSHIFT_SECURE_COOKIE=1 to mark new session cookies Secure while preserving HttpOnly and SameSite=Strict. It defaults off for local HTTP. This switch does not implement TLS, verified identity, a reverse proxy or production hosting. Forwarded request headers do not automatically enable it. A response-header test covers both configured modes; actual public HTTPS operation remains unverified.
