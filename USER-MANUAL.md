<a id="civichr-user-manual"></a>

# Townlight HR User Manual

## Non-technical staff guide

Townlight HR helps HR staff prepare policy lookup outlines, handbook summaries, job-description drafts, onboarding packets, training checklists, intake templates, and, on unreleased `main`, optionally retrieve saved job/onboarding workpapers. It is not an HRIS and does not make HR decisions.

### What staff can do today

1. Check whether HR-approved source materials are ready for drafting.
2. Draft a personnel-policy lookup outline that must be reviewed by HR.
3. Draft plain-language handbook summaries.
4. Draft job-description sections from role duties.
5. Look up classification and salary schedule references without making compensation decisions.
6. Create onboarding and training checklists.
7. Prepare grievance or complaint intake templates without tracking cases or recommending outcomes.

### Required human review

HR and counsel review remain mandatory for HIPAA, FMLA, ADA, union agreement, discipline, discrimination, harassment, compensation, and personnel-file topics.

## IT and technical guide

Install with `python -m pip install "git+https://github.com/townlight/core.git@f55f4f5db382265e22aeda0d3dc0672a2af0e509"` then `python -m pip install -e ".[dev]"` and run with `python -m uvicorn civichr.main:app --host 127.0.0.1 --port 8138`. Townlight Core is not on PyPI, so install it from the pinned git commit first.

Set `CIVICHR_WORKPAPER_DB_URL` to enable SQLAlchemy-backed job-description and onboarding-packet records. Leave it unset for deterministic stateless operation. On unreleased `main`, when the database is configured, all four persisted workpaper routes require the staff key (`X-CivicHR-Staff-Key` matching `CIVICHR_STAFF_API_KEY`) with `X-CivicHR-Role: staff`; an unconfigured staff key returns `503`, and a missing/wrong role or key returns `403`. Released `0.1.1` has no persisted workpaper records.

```mermaid
flowchart LR
  A[HR-approved sources] --> B[CivicHR source review]
  B --> C[Policy lookup outline]
  B --> D[Job description draft]
  B --> E[Onboarding/training checklist]
  B --> F[Sensitive-topic preflight]
  C --> G[HR/counsel approval]
  D --> G
  E --> G
  F --> G
```

Townlight HR depends on `townlight-core==1.3.0.dev7`. It makes no default outbound calls.

## Agent-Ready Access (Unreleased `main`)

### Non-Technical Overview

Unreleased `main` adds a published discovery surface for automated assistants and search crawlers: `/robots.txt`, `/llms.txt`, and `/api/v1/public/openapi.json`. Public agent access is on by default and can be turned off by an operator; AI training crawlers and delegated operator agents are off by default. Operator controls are currently API-only on unreleased `main`; a dedicated Agent Access panel is pending.

### Technical

- Policy environment variables: `CIVICHR_PUBLIC_AGENTS_ENABLED` (default `true`), `CIVICHR_AI_TRAINING_ALLOWED` (default `false`), `CIVICHR_DELEGATED_AGENTS_ENABLED` (default `false`), `CIVICHR_AGENT_RATE_LIMIT_PER_MINUTE` (default `60`), and `CIVICHR_AGENT_ACCESS_PATH`.
- Operator controls: `/api/v1/agent/policy`, `/api/v1/agent/tokens`, `/api/v1/agent/audit` require the `X-CivicHR-Staff-Key` staff key (`CIVICHR_STAFF_API_KEY`) with `X-CivicHR-Role: staff`.
- Delegated agents: when enabled, scoped `tl_agent_...` Bearer tokens call `POST /api/v1/agent/mcp` (JSON-RPC 2.0) with the `hr_health` tool.
- Human-only gates: agent Bearer tokens are blocked on the persisted workpaper routes, operator controls, and API docs.
- Full reference: [docs/AGENT-API.md](docs/AGENT-API.md) and [docs/llms.txt](docs/llms.txt).

### Architecture

```mermaid
flowchart LR
  Client["Human visitor or agent client"] --> Discovery["Discovery: /robots.txt, /llms.txt, /api/v1/public/openapi.json"]
  Client --> Public["Public routes: /, /civichr, public HR helper POST routes"]
  Client --> AgentAPI["Operator controls: /api/v1/agent/policy, tokens, audit"]
  Client --> MCP["MCP: /api/v1/agent/mcp (agent Bearer token)"]
  Discovery --> Policy["AgentAccessStore sidecar policy + rate limit"]
  Public --> Policy
  AgentAPI --> StaffKey["Staff key: CIVICHR_STAFF_API_KEY"]
  MCP --> Policy
  Public --> HR["Townlight HR API"]
  HR --> Core["Townlight Core 1.3.0.dev7"]
  HR --> DB["Optional workpaper DB"]
```
