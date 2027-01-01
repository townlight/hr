from __future__ import annotations

import logging
from pathlib import Path

import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError

import civichr.main as hr_main
from civichr.main import app, _dispose_workpaper_repository
from civichr.persistence import HRWorkpaperRepository


client = TestClient(app)


def _staff_headers() -> dict[str, str]:
    return {"X-CivicHR-Staff-Key": "staff-token", "X-CivicHR-Role": "staff"}


def test_repository_persists_job_description_and_onboarding(tmp_path: Path) -> None:
    db_path = tmp_path / "civichr.db"
    db_url = f"sqlite+pysqlite:///{db_path.as_posix()}"

    repository = HRWorkpaperRepository(db_url=db_url)
    job = repository.create_job_description(
        title="Planner I", department="Planning", duties=["Review permits"]
    )
    packet = repository.create_onboarding_packet(
        role_title="Clerk", department="Admin", required_forms=["I-9"]
    )
    repository.engine.dispose()

    reloaded = HRWorkpaperRepository(db_url=db_url)
    stored_job = reloaded.get_job_description(job.draft_id)
    stored_packet = reloaded.get_onboarding_packet(packet.packet_id)
    reloaded.engine.dispose()

    assert stored_job is not None
    assert stored_job.not_a_classification_decision is True
    assert stored_packet is not None
    assert stored_packet.approvals == ("HR", "hiring manager")
    db_path.unlink()


def test_hr_persistence_api_round_trip(monkeypatch, tmp_path: Path) -> None:
    db_path = tmp_path / "civichr-api.db"
    monkeypatch.setenv("CIVICHR_WORKPAPER_DB_URL", f"sqlite+pysqlite:///{db_path.as_posix()}")
    monkeypatch.setenv("CIVICHR_STAFF_API_KEY", "staff-token")
    _dispose_workpaper_repository()

    created_job = client.post(
        "/api/v1/civichr/job-description",
        headers=_staff_headers(),
        json={"title": "Planner I", "department": "Planning", "duties": ["Review permits"]},
    )
    draft_id = created_job.json()["draft_id"]
    fetched_job = client.get(
        f"/api/v1/civichr/job-description/{draft_id}", headers=_staff_headers()
    )
    created_packet = client.post(
        "/api/v1/civichr/onboarding-packet",
        headers=_staff_headers(),
        json={"role_title": "Clerk", "department": "Admin", "required_forms": ["I-9"]},
    )
    packet_id = created_packet.json()["packet_id"]
    fetched_packet = client.get(
        f"/api/v1/civichr/onboarding-packet/{packet_id}", headers=_staff_headers()
    )

    _dispose_workpaper_repository()
    monkeypatch.delenv("CIVICHR_WORKPAPER_DB_URL")
    monkeypatch.delenv("CIVICHR_STAFF_API_KEY")

    assert created_job.status_code == 200
    assert draft_id
    assert fetched_job.status_code == 200
    assert fetched_job.json()["not_a_classification_decision"] is True
    assert created_packet.status_code == 200
    assert packet_id
    assert fetched_packet.status_code == 200
    assert "I-9" in fetched_packet.json()["checklist"]
    db_path.unlink()


def test_get_job_without_persistence_returns_actionable_503(monkeypatch) -> None:
    monkeypatch.delenv("CIVICHR_WORKPAPER_DB_URL", raising=False)
    _dispose_workpaper_repository()

    response = client.get("/api/v1/civichr/job-description/example")

    assert response.status_code == 503
    detail = response.json()["detail"]
    assert detail["message"] == "Townlight HR workpaper persistence is not configured."
    assert "Set CIVICHR_WORKPAPER_DB_URL" in detail["fix"]


def test_get_onboarding_missing_id_returns_actionable_404(monkeypatch, tmp_path: Path) -> None:
    db_path = tmp_path / "civichr-missing.db"
    monkeypatch.setenv("CIVICHR_WORKPAPER_DB_URL", f"sqlite+pysqlite:///{db_path.as_posix()}")
    monkeypatch.setenv("CIVICHR_STAFF_API_KEY", "staff-token")
    _dispose_workpaper_repository()

    response = client.get("/api/v1/civichr/onboarding-packet/missing", headers=_staff_headers())

    _dispose_workpaper_repository()
    monkeypatch.delenv("CIVICHR_WORKPAPER_DB_URL")
    monkeypatch.delenv("CIVICHR_STAFF_API_KEY")

    assert response.status_code == 404
    detail = response.json()["detail"]
    assert detail["message"] == "Onboarding packet record not found."
    assert "POST /api/v1/civichr/onboarding-packet" in detail["fix"]
    db_path.unlink()


def test_empty_workpaper_db_url_is_treated_as_unset(monkeypatch) -> None:
    monkeypatch.setenv("CIVICHR_WORKPAPER_DB_URL", "")
    monkeypatch.setenv("CIVICHR_STAFF_API_KEY", "staff-token")
    _dispose_workpaper_repository()

    stateless = client.post(
        "/api/v1/civichr/job-description",
        json={"title": "Planner I", "department": "Planning", "duties": ["Review permits"]},
    )
    job_get = client.get("/api/v1/civichr/job-description/example", headers=_staff_headers())
    packet_get = client.get("/api/v1/civichr/onboarding-packet/example", headers=_staff_headers())

    _dispose_workpaper_repository()
    monkeypatch.delenv("CIVICHR_WORKPAPER_DB_URL")
    monkeypatch.delenv("CIVICHR_STAFF_API_KEY")

    assert stateless.status_code == 200
    assert stateless.json()["draft_id"] is None
    for response in (job_get, packet_get):
        assert response.status_code == 503
        detail = response.json()["detail"]
        assert detail["message"] == "Townlight HR workpaper persistence is not configured."
        assert "Set CIVICHR_WORKPAPER_DB_URL" in detail["fix"]


def test_bad_workpaper_db_url_returns_actionable_503(monkeypatch) -> None:
    monkeypatch.setenv("CIVICHR_WORKPAPER_DB_URL", "not-a-valid-database-url")
    monkeypatch.setenv("CIVICHR_STAFF_API_KEY", "staff-token")
    _dispose_workpaper_repository()

    try:
        post_response = client.post(
            "/api/v1/civichr/job-description",
            headers=_staff_headers(),
            json={"title": "Planner I", "department": "Planning", "duties": ["Review permits"]},
        )
        get_response = client.get(
            "/api/v1/civichr/onboarding-packet/example",
            headers=_staff_headers(),
        )
    finally:
        _dispose_workpaper_repository()
        monkeypatch.delenv("CIVICHR_WORKPAPER_DB_URL")
        monkeypatch.delenv("CIVICHR_STAFF_API_KEY")

    for response in (post_response, get_response):
        assert response.status_code == 503
        detail = response.json()["detail"]
        assert detail["message"] == "Townlight HR workpaper persistence is unavailable."
        assert "CIVICHR_WORKPAPER_DB_URL" in detail["fix"]


def test_repository_rejects_empty_db_url() -> None:
    for empty in ("", "   "):
        with pytest.raises(ValueError, match="must not be empty"):
            HRWorkpaperRepository(db_url=empty)


def test_dropped_table_returns_actionable_503(monkeypatch, tmp_path: Path) -> None:
    db_path = tmp_path / "civichr-dropped.db"
    db_url = f"sqlite+pysqlite:///{db_path.as_posix()}"
    monkeypatch.setenv("CIVICHR_WORKPAPER_DB_URL", db_url)
    monkeypatch.setenv("CIVICHR_STAFF_API_KEY", "staff-token")
    _dispose_workpaper_repository()

    try:
        created_job = client.post(
            "/api/v1/civichr/job-description",
            headers=_staff_headers(),
            json={"title": "Planner I", "department": "Planning", "duties": ["Review permits"]},
        )
        assert created_job.status_code == 200, created_job.text
        created_packet = client.post(
            "/api/v1/civichr/onboarding-packet",
            headers=_staff_headers(),
            json={"role_title": "Clerk", "department": "Admin", "required_forms": ["I-9"]},
        )
        assert created_packet.status_code == 200, created_packet.text

        engine = sa.create_engine(db_url)
        try:
            with engine.begin() as connection:
                connection.execute(sa.text("DROP TABLE job_description_records"))
                connection.execute(sa.text("DROP TABLE onboarding_packet_records"))
        finally:
            engine.dispose()

        responses = (
            client.post(
                "/api/v1/civichr/job-description",
                headers=_staff_headers(),
                json={"title": "Planner I", "department": "Planning", "duties": ["Review permits"]},
            ),
            client.get("/api/v1/civichr/job-description/example", headers=_staff_headers()),
            client.post(
                "/api/v1/civichr/onboarding-packet",
                headers=_staff_headers(),
                json={"role_title": "Clerk", "department": "Admin", "required_forms": ["I-9"]},
            ),
            client.get("/api/v1/civichr/onboarding-packet/example", headers=_staff_headers()),
        )
        for response in responses:
            assert response.status_code == 503, response.text
            detail = response.json()["detail"]
            assert detail["message"] == "Townlight HR workpaper persistence is unavailable."
            assert "CIVICHR_WORKPAPER_DB_URL" in detail["fix"]
    finally:
        _dispose_workpaper_repository()
        monkeypatch.delenv("CIVICHR_WORKPAPER_DB_URL")
        monkeypatch.delenv("CIVICHR_STAFF_API_KEY")
        if db_path.exists():
            db_path.unlink()


class _FailingRepository:
    def __init__(self, exc: Exception) -> None:
        self._exc = exc

    def create_job_description(self, **kwargs):
        raise self._exc

    def get_job_description(self, draft_id: str):
        raise self._exc

    def create_onboarding_packet(self, **kwargs):
        raise self._exc

    def get_onboarding_packet(self, packet_id: str):
        raise self._exc


def test_repository_engine_hides_parameters(tmp_path: Path) -> None:
    db_path = tmp_path / "civichr-hide.db"
    repository = HRWorkpaperRepository(db_url=f"sqlite+pysqlite:///{db_path.as_posix()}")
    try:
        assert repository.engine.hide_parameters is True
    finally:
        repository.engine.dispose()
        if db_path.exists():
            db_path.unlink()


def test_dropped_table_503_does_not_log_bound_parameters(
    monkeypatch, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    db_path = tmp_path / "civichr-log.db"
    db_url = f"sqlite+pysqlite:///{db_path.as_posix()}"
    monkeypatch.setenv("CIVICHR_WORKPAPER_DB_URL", db_url)
    monkeypatch.setenv("CIVICHR_STAFF_API_KEY", "staff-token")
    _dispose_workpaper_repository()

    try:
        created_job = client.post(
            "/api/v1/civichr/job-description",
            headers=_staff_headers(),
            json={"title": "Planner I", "department": "Planning", "duties": ["Review permits"]},
        )
        assert created_job.status_code == 200, created_job.text
        job_id = created_job.json()["draft_id"]
        created_packet = client.post(
            "/api/v1/civichr/onboarding-packet",
            headers=_staff_headers(),
            json={"role_title": "Clerk", "department": "Admin", "required_forms": ["I-9"]},
        )
        assert created_packet.status_code == 200, created_packet.text
        packet_id = created_packet.json()["packet_id"]
        engine = sa.create_engine(db_url)
        try:
            with engine.begin() as connection:
                connection.execute(sa.text("DROP TABLE job_description_records"))
                connection.execute(sa.text("DROP TABLE onboarding_packet_records"))
        finally:
            engine.dispose()

        with caplog.at_level(logging.ERROR):
            responses = (
                client.post(
                    "/api/v1/civichr/job-description",
                    headers=_staff_headers(),
                    json={
                        "title": "SECRET_TITLE_ABC",
                        "department": "SECRET_DEPT_DEF",
                        "duties": ["SECRET_DUTY_GHI"],
                    },
                ),
                client.get(f"/api/v1/civichr/job-description/{job_id}", headers=_staff_headers()),
                client.post(
                    "/api/v1/civichr/onboarding-packet",
                    headers=_staff_headers(),
                    json={
                        "role_title": "SECRET_ROLE_JKL",
                        "department": "SECRET_ORG_MNO",
                        "required_forms": ["SECRET_FORM_PQR"],
                    },
                ),
                client.get(f"/api/v1/civichr/onboarding-packet/{packet_id}", headers=_staff_headers()),
            )
        for response in responses:
            assert response.status_code == 503, response.text
        messages = [record.getMessage() for record in caplog.records]
        assert sum("HR workpaper persistence operation failed" in message for message in messages) == 4
        for secret in (
            "SECRET_TITLE_ABC",
            "SECRET_DEPT_DEF",
            "SECRET_DUTY_GHI",
            "SECRET_ROLE_JKL",
            "SECRET_ORG_MNO",
            "SECRET_FORM_PQR",
        ):
            assert secret not in caplog.text
    finally:
        _dispose_workpaper_repository()
        monkeypatch.delenv("CIVICHR_WORKPAPER_DB_URL")
        monkeypatch.delenv("CIVICHR_STAFF_API_KEY")
        if db_path.exists():
            db_path.unlink()


def test_persistence_failure_logs_only_exception_type(
    monkeypatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setenv("CIVICHR_WORKPAPER_DB_URL", "sqlite+pysqlite:///:memory:")
    monkeypatch.setenv("CIVICHR_STAFF_API_KEY", "staff-token")
    _dispose_workpaper_repository()
    monkeypatch.setattr(
        hr_main,
        "_get_workpaper_repository",
        lambda: _FailingRepository(SQLAlchemyError("damaged row contains SECRET_ROW_TEXT")),
    )

    try:
        with caplog.at_level(logging.ERROR):
            response = client.get(
                "/api/v1/civichr/job-description/example", headers=_staff_headers()
            )
    finally:
        _dispose_workpaper_repository()
        monkeypatch.delenv("CIVICHR_WORKPAPER_DB_URL")
        monkeypatch.delenv("CIVICHR_STAFF_API_KEY")

    assert response.status_code == 503, response.text
    assert "SECRET_ROW_TEXT" not in caplog.text
    messages = [record.getMessage() for record in caplog.records]
    assert any(
        "HR workpaper persistence operation failed (SQLAlchemyError)" in message
        for message in messages
    )


def test_damaged_stored_json_returns_503(
    monkeypatch, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    db_path = tmp_path / "civichr-damaged-json.db"
    db_url = f"sqlite+pysqlite:///{db_path.as_posix()}"
    monkeypatch.setenv("CIVICHR_WORKPAPER_DB_URL", db_url)
    monkeypatch.setenv("CIVICHR_STAFF_API_KEY", "staff-token")
    _dispose_workpaper_repository()

    try:
        created_job = client.post(
            "/api/v1/civichr/job-description",
            headers=_staff_headers(),
            json={"title": "Planner I", "department": "Planning", "duties": ["Review permits"]},
        )
        assert created_job.status_code == 200, created_job.text
        job_id = created_job.json()["draft_id"]
        created_packet = client.post(
            "/api/v1/civichr/onboarding-packet",
            headers=_staff_headers(),
            json={"role_title": "Clerk", "department": "Admin", "required_forms": ["I-9"]},
        )
        assert created_packet.status_code == 200, created_packet.text
        packet_id = created_packet.json()["packet_id"]
        engine = sa.create_engine(db_url)
        try:
            with engine.begin() as connection:
                connection.execute(
                    sa.text(
                        "UPDATE job_description_records SET sections = :bad WHERE draft_id = :id"
                    ),
                    {"bad": "{SECRET_BAD_JSON", "id": job_id},
                )
                connection.execute(
                    sa.text(
                        "UPDATE onboarding_packet_records SET checklist = :bad WHERE packet_id = :id"
                    ),
                    {"bad": "null", "id": packet_id},
                )
        finally:
            engine.dispose()

        with caplog.at_level(logging.ERROR):
            job_response = client.get(
                f"/api/v1/civichr/job-description/{job_id}", headers=_staff_headers()
            )
            packet_response = client.get(
                f"/api/v1/civichr/onboarding-packet/{packet_id}", headers=_staff_headers()
            )
        for response in (job_response, packet_response):
            assert response.status_code == 503, response.text
            detail = response.json()["detail"]
            assert detail["message"] == "Townlight HR workpaper persistence is unavailable."
            assert "CIVICHR_WORKPAPER_DB_URL" in detail["fix"]
        messages = [record.getMessage() for record in caplog.records]
        assert sum("HR workpaper persistence operation failed" in message for message in messages) == 2
        assert "SECRET_BAD_JSON" not in caplog.text
    finally:
        _dispose_workpaper_repository()
        monkeypatch.delenv("CIVICHR_WORKPAPER_DB_URL")
        monkeypatch.delenv("CIVICHR_STAFF_API_KEY")
        if db_path.exists():
            db_path.unlink()


def test_bad_workpaper_db_url_port_returns_actionable_503(
    monkeypatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setenv("CIVICHR_WORKPAPER_DB_URL", "postgresql://u:p@localhost:abc/db")
    monkeypatch.setenv("CIVICHR_STAFF_API_KEY", "staff-token")
    _dispose_workpaper_repository()

    try:
        with caplog.at_level(logging.ERROR):
            post_response = client.post(
                "/api/v1/civichr/job-description",
                headers=_staff_headers(),
                json={"title": "Planner I", "department": "Planning", "duties": ["Review permits"]},
            )
            get_response = client.get(
                "/api/v1/civichr/job-description/example",
                headers=_staff_headers(),
            )
    finally:
        _dispose_workpaper_repository()
        monkeypatch.delenv("CIVICHR_WORKPAPER_DB_URL")
        monkeypatch.delenv("CIVICHR_STAFF_API_KEY")

    for response in (post_response, get_response):
        assert response.status_code == 503, response.text
        detail = response.json()["detail"]
        assert detail["message"] == "Townlight HR workpaper persistence is unavailable."
        assert "CIVICHR_WORKPAPER_DB_URL" in detail["fix"]
    messages = [record.getMessage() for record in caplog.records]
    assert any(
        "HR workpaper repository initialization failed" in message for message in messages
    )
    assert "u:p" not in caplog.text
    assert "postgresql://" not in caplog.text


@pytest.mark.parametrize(
    "exc",
    [
        SQLAlchemyError("boom"),
        OSError("boom"),
        UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid start byte"),
    ],
)
def test_all_persisted_routes_return_503_when_repository_raises(monkeypatch, exc: Exception) -> None:
    monkeypatch.setenv("CIVICHR_WORKPAPER_DB_URL", "sqlite+pysqlite:///:memory:")
    monkeypatch.setenv("CIVICHR_STAFF_API_KEY", "staff-token")
    _dispose_workpaper_repository()
    monkeypatch.setattr(hr_main, "_get_workpaper_repository", lambda: _FailingRepository(exc))

    try:
        responses = (
            client.post(
                "/api/v1/civichr/job-description",
                headers=_staff_headers(),
                json={"title": "Planner I", "department": "Planning", "duties": ["Review permits"]},
            ),
            client.get("/api/v1/civichr/job-description/example", headers=_staff_headers()),
            client.post(
                "/api/v1/civichr/onboarding-packet",
                headers=_staff_headers(),
                json={"role_title": "Clerk", "department": "Admin", "required_forms": ["I-9"]},
            ),
            client.get("/api/v1/civichr/onboarding-packet/example", headers=_staff_headers()),
        )
    finally:
        _dispose_workpaper_repository()
        monkeypatch.delenv("CIVICHR_WORKPAPER_DB_URL")
        monkeypatch.delenv("CIVICHR_STAFF_API_KEY")

    for response in responses:
        assert response.status_code == 503, response.text
        detail = response.json()["detail"]
        assert detail["message"] == "Townlight HR workpaper persistence is unavailable."
        assert "CIVICHR_WORKPAPER_DB_URL" in detail["fix"]


def test_repository_constructor_import_error_returns_503(monkeypatch) -> None:
    monkeypatch.setenv("CIVICHR_WORKPAPER_DB_URL", "sqlite+pysqlite:///:memory:")
    monkeypatch.setenv("CIVICHR_STAFF_API_KEY", "staff-token")
    _dispose_workpaper_repository()

    def _raise_import_error(*args, **kwargs):
        raise ImportError("database driver is unavailable")

    monkeypatch.setattr(hr_main, "HRWorkpaperRepository", _raise_import_error)
    try:
        response = client.post(
            "/api/v1/civichr/job-description",
            headers=_staff_headers(),
            json={"title": "Planner I", "department": "Planning", "duties": ["Review permits"]},
        )
    finally:
        _dispose_workpaper_repository()
        monkeypatch.delenv("CIVICHR_WORKPAPER_DB_URL")
        monkeypatch.delenv("CIVICHR_STAFF_API_KEY")

    assert response.status_code == 503, response.text
    detail = response.json()["detail"]
    assert detail["message"] == "Townlight HR workpaper persistence is unavailable."
    assert "CIVICHR_WORKPAPER_DB_URL" in detail["fix"]
