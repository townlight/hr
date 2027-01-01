"""Shared test environment isolation for Townlight HR."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any

import pytest

_TMP_ACCESS_DIR = Path(tempfile.gettempdir()) / "townlight-agent-access-tests"
_TMP_ACCESS_DIR.mkdir(parents=True, exist_ok=True)

for _name in (
    "CIVICHR_AGENT_ACCESS_PATH",
    "TOWNLIGHT_PROFILE_ROOT",
    "CIVICHR_WORKPAPER_DB_URL",
    "CIVICHR_STAFF_API_KEY",
    "CIVICHR_PUBLIC_AGENTS_ENABLED",
    "CIVICHR_AI_TRAINING_ALLOWED",
    "CIVICHR_DELEGATED_AGENTS_ENABLED",
    "CIVICHR_AGENT_RATE_LIMIT_PER_MINUTE",
):
    os.environ.pop(_name, None)

os.environ["CIVICHR_AGENT_ACCESS_PATH"] = str(
    _TMP_ACCESS_DIR / f"civichr-{os.getpid()}.json"
)
os.environ["CIVICHR_TESTING"] = "1"


@pytest.fixture(autouse=True)
def _reset_agent_runtime_state() -> Any:
    from civichr import main as hr_main

    store = getattr(hr_main.app.state, "agent_access_store", None)
    limiter = getattr(hr_main.app.state, "public_rate_limiter", None)
    if store is not None:
        store.update_policy(
            public_agents_enabled=True,
            ai_training_allowed=False,
            delegated_agents_enabled=False,
            rate_limit_per_minute=60,
        )
    if limiter is not None:
        limiter.reset()
    hr_main._dispose_workpaper_repository()
    yield
    if store is not None:
        store.update_policy(
            public_agents_enabled=True,
            ai_training_allowed=False,
            delegated_agents_enabled=False,
            rate_limit_per_minute=60,
        )
    if limiter is not None:
        limiter.reset()
    hr_main._dispose_workpaper_repository()
