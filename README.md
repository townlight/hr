> **Parked foundation — outside the released Windows suite.** This repository contains exploratory/support code, not a completed Townlight product. It is not installed or supported by Windows 1.13.0.3. Historical examples, package names and dependency pins below describe this foundation and must not be used as current suite installation instructions. Use the [released Windows suite, current modules and acceptance limits](https://townlight.org/).

<a id="civichr"></a>

# Townlight HR

Townlight HR is a parked prototype, not part of the released suite, for personnel-policy lookups and handbook summaries by city staff. [A Fork Commons project](https://forkcommons.org/townlight.html#parked-prototypes-not-in-the-windows-release).

Townlight HR is the Townlight internal HR policy support module. Version 0.1.1 provides a local package, FastAPI runtime, deterministic helpers, tests, release gates, public documentation, and browser-verified sample UI for HR policy support without becoming an HRIS. Unreleased `main` adds optional database-backed HR workpapers and the Agent-Ready surface.

## Available in v0.1.1

- Personnel-policy lookup outlines against HR-approved source titles.
- Employee handbook plain-language summary drafts.
- Job-description draft scaffolds from role context.
- Unreleased `main` only: optional SQLAlchemy-backed job-description and onboarding-packet workpaper records through `CIVICHR_WORKPAPER_DB_URL`; when the database is configured, all four persisted workpaper routes require the staff key (`CIVICHR_STAFF_API_KEY`, `X-CivicHR-Staff-Key`, `X-CivicHR-Role: staff`). Released `0.1.1` has no persisted workpaper records.
- Salary schedule and position-classification reference lookup.
- Onboarding packet and training requirement checklists.
- Grievance/complaint intake templates only.
- HR source-readiness review and sensitive-topic preflight.
- ForkCommons Agent-Ready Standard v1.0 discovery and policy surface on unreleased `main` (`/robots.txt`, `/llms.txt`, `/api/v1/public/openapi.json`, `/api/v1/agent/*`); the released `0.1.1` package is Level 0 and unreleased `main` is Level 3. See [docs/AGENT-API.md](docs/AGENT-API.md) and [docs/llms.txt](docs/llms.txt).

## Not shipped yet

- HRIS, payroll, benefits administration, or personnel records management.
- Employment-law advice, eligibility decisions, discipline recommendations, or autonomous HR determinations.
- Grievance/complaint case tracking.
- Personnel-file ingestion, PHI storage, background-check storage, or compensation-sensitive record storage.
- Live LLM calls, cloud AI, or external HR/payroll connector runtime.
- Staff SSO, HR approval queues, and external HR source connectors. Released `0.1.1` has no persisted workpaper records; unreleased `main` adds persistence and staff-key protection for all four persisted routes when the database is configured; later releases will expand workflow auth.

## Install and run locally

Unreleased `main` is pinned to `townlight-core==1.3.0.dev7` (released `0.1.1` used `civiccore==0.3.0`). Townlight Core is not on PyPI; install it from the pinned git commit first.

```bash
python -m venv .venv
. .venv/Scripts/activate
python -m pip install "git+https://github.com/townlight/core.git@f55f4f5db382265e22aeda0d3dc0672a2af0e509"
python -m pip install -e ".[dev]"
python -m uvicorn civichr.main:app --host 127.0.0.1 --port 8138
```

Open `http://127.0.0.1:8138/civichr` for the browser sample and `http://127.0.0.1:8138/docs` for FastAPI docs.

Set `CIVICHR_WORKPAPER_DB_URL` to persist job-description drafts and onboarding packets. Without it, Townlight HR remains deterministic and stateless. On unreleased `main`, when the database is configured, all four persisted workpaper routes require the staff key (`X-CivicHR-Staff-Key` matching `CIVICHR_STAFF_API_KEY`) with `X-CivicHR-Role: staff`; an unconfigured staff key returns `503`, and a missing/wrong role or key returns `403`. Released `0.1.1` has no persisted workpaper records.

## Agent-Ready Standard v1.0

Unreleased `main` implements the [ForkCommons Agent-Ready Standard v1.0](https://github.com/forkcommons/.github/blob/main/docs/AGENT-READY-STANDARD.md) at Level 3 (released `0.1.1` packages are Level 0). Discovery endpoints are `/robots.txt`, `/llms.txt`, and `/api/v1/public/openapi.json`. Operator policy is controlled by `CIVICHR_PUBLIC_AGENTS_ENABLED` (default on), `CIVICHR_AI_TRAINING_ALLOWED` (default off), `CIVICHR_DELEGATED_AGENTS_ENABLED` (default off), `CIVICHR_AGENT_RATE_LIMIT_PER_MINUTE` (default 60), and the `CIVICHR_AGENT_ACCESS_PATH` sidecar (default `%LOCALAPPDATA%\CivicSuite\agent-access\civichr.json` on Windows or `~/.local/state/townlight/agent-access/civichr.json` elsewhere). Operator controls are API-only on unreleased `main` and require the staff key (`CIVICHR_STAFF_API_KEY`, `X-CivicHR-Staff-Key`, `X-CivicHR-Role: staff`). Agent Bearer tokens are blocked on the persisted workpaper routes, operator controls, and API docs. See [docs/AGENT-API.md](docs/AGENT-API.md) for the full route, policy, and MCP reference.

## Verification

```bash
python -m pytest -q
bash scripts/verify-docs.sh
python scripts/check-civiccore-placeholder-imports.py
python -m ruff check .
bash scripts/verify-release.sh
```

## Licensing

Code: Apache-2.0. See [LICENSE](LICENSE) and [LICENSE-CODE](LICENSE-CODE). Documentation is CC BY 4.0 unless otherwise noted. Townlight HR is designed for local municipal operation and does not require outbound runtime calls in the default profile.
