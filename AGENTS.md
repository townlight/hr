<a id="civichr-agent-instructions"></a>

# Townlight HR Agent Instructions

Townlight HR supports municipal HR policy work without becoming an HRIS. Keep v0.1.1 honest: it drafts outlines and checklists from HR-approved source titles, but it does not make employment-law decisions, track cases, ingest personnel files, or connect to HR/payroll systems.

Run before push or release:

```bash
python -m pytest -q
bash scripts/verify-docs.sh
python scripts/check-civiccore-placeholder-imports.py
python -m ruff check .
bash scripts/verify-release.sh
```

Townlight HR may depend on `townlight-core==1.3.0.dev7`. Townlight Core must never import Townlight HR. Do not import from Townlight Core placeholder packages.

Agent-Ready wiring lives in `civichr/agent_ready.py` (mounted at the end of `civichr/main.py`). Keep `install-manifest.json`, `docs/AGENT-API.md`, and the generated `docs/llms.txt` in sync with the runtime routes, policy environment variables (`CIVICHR_*`), and staff-key gates. Persisted job-description and onboarding-packet workpaper routes use the conditional staff-key dependency (`CIVICHR_STAFF_API_KEY`, `X-CivicHR-Staff-Key`, `X-CivicHR-Role: staff`) when `CIVICHR_WORKPAPER_DB_URL` is configured; without the database variable the POST routes remain stateless and public and the GET routes return `503`. Agent Bearer tokens must stay blocked on the persisted workpaper routes, operator controls, and API docs.

## CHECK TESTS TWICE RULE (Scott, Dec 10 2026) - every project, every agent, every time

Check every test twice before you run it, dispatch it, or build on it. Every time. No exceptions.
- Check 1: re-read the test against the code it tests. At each step: what process is running, what state exists, what happened just before (stops, restarts, in-memory vs saved state, timing, machine load).
- Check 2: confirm it another way before spending CI time, a long run, or money: a local run, a fixture test, or a written step-by-step trace.
- Only then run it. In your report, say what each check covered.
- Why: bad tests cost Scott time, usage, effort and money (Dec 10 2026: two rounds of hour-long CI exit runs failed only because of test mistakes a careful trace would have caught).
- Put this rule in every brief, handoff and prompt that you give to another agent.
