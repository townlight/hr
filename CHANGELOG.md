# Changelog

All notable changes to CivicHR are documented here. This project follows Keep a Changelog style and uses semantic versioning.

License note: versions already released keep the license they shipped with (AGPL-3.0-only); new versions are Apache-2.0 for code and CC BY 4.0 for documents.

## [Unreleased]

### Added

- ForkCommons Agent-Ready Standard v1.0 surface on unreleased `main`: discovery endpoints (`/robots.txt`, `/llms.txt`, `/api/v1/public/openapi.json`), operator policy and rate-limit controls (`/api/v1/agent/policy`, `/api/v1/agent/tokens`, `/api/v1/agent/audit`), scoped delegated `tl_agent_...` Bearer tokens and the `POST /api/v1/agent/mcp` JSON-RPC endpoint with the `hr_health` tool, and an `install-manifest.json` (released `0.1.1` Level 0, unreleased `main` Level 3).
- Staff-key protection (`CIVICHR_STAFF_API_KEY`, `X-CivicHR-Staff-Key`, `X-CivicHR-Role: staff`) for the persisted job-description and onboarding-packet workpaper routes when `CIVICHR_WORKPAPER_DB_URL` is configured; without the database variable the POST routes remain stateless and public and the GET routes return `503` persistence guidance.
- Agent API guide (`docs/AGENT-API.md`) and generated `docs/llms.txt`.
- Optional SQLAlchemy-backed job-description and onboarding-packet workpaper records via `CIVICHR_WORKPAPER_DB_URL`.
- Job-description and onboarding-packet retrieval endpoints for persisted records.

### Changed

- Bumped the Townlight Core pin to `townlight-core==1.3.0.dev6` and raised the FastAPI lower bound to `fastapi>=0.135.0,<1.0.0`.
- Hardened Agent-Ready middleware to strip odd `root_path` values literally and enforce the public OFF switch and rate limit on every public agent route, including newline-suffixed `root_path` values.
- Treated an empty `CIVICHR_WORKPAPER_DB_URL` as unset, returned actionable `503` responses for unreachable persistence (including malformed database URLs such as an invalid port), and rejected invalid UTF-8 text with `422` or `400` on POST routes.
- Rejected NUL characters in POST text fields and path IDs with `422`, and limited `title`, `department`, and `role_title` to 255 characters (also when no database is configured).
- Added `hide_parameters=True` to the workpaper SQLAlchemy engine so bound HR text is not written to database error logs; removed the app-wide `UnicodeDecodeError` exception handler and mapped database-layer decode errors to `503` on the four persisted workpaper routes.
- Clarified README and landing-page wording that persisted workpapers are unreleased `main` only, added the staff-key requirement to the landing-page IT card, and noted that released `v0.1.1` used `civiccore==0.3.0` while unreleased `main` uses `townlight-core==1.3.0.dev6`.
- Documented the source install with the pinned Townlight Core git commit first, and clarified that persisted workpaper records and staff-key protection are on unreleased `main` only (released `0.1.1` has no persisted workpaper records).
- Updated README, user manual, landing page, public UI, and CI for the Agent-Ready surface, pinned GitHub Actions, and the current Windows 1.13.0.3 suite boundary.

### Fixed

- Logged only the exception type (not driver error text) when workpaper persistence or repository initialization fails, so damaged rows cannot leak HR text into logs.
- Mapped damaged stored JSON (`ValueError`/`TypeError`) on GET workpaper routes to actionable `503` responses instead of plain `500`.

## [0.1.1] - 2026-04-28

### Changed

- Dependency-alignment release: moved CivicHR to `civiccore==0.3.0` while preserving the existing v0.1.0 runtime foundation behavior.
- Updated CI, verification gates, package metadata, docs, runtime tests, landing page, and public UI labels for the v0.1.1 release.

## [0.1.0] - 2026-04-27

### Added

- CivicHR package and FastAPI runtime foundation.
- Personnel-policy lookup outlines.
- Handbook summary drafts.
- Job-description draft scaffolds.
- Classification and salary schedule reference lookup.
- Onboarding and training checklist support.
- Grievance/complaint intake templates only.
- HR source-readiness review and sensitive-topic preflight.
- Browser-verified public UI and docs landing page.
- Release gates for docs, tests, Ruff, build artifacts, package metadata, and placeholder imports.

### Not Shipped

- HRIS, payroll, benefits administration, or personnel records management.
- Employment-law advice or autonomous HR determinations.
- Personnel-file ingestion or PHI storage.
- Live LLM calls or external HR/payroll connector runtime.
