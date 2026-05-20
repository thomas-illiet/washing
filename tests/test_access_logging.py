"""Tests for Uvicorn access log filtering helpers."""

import logging

import pytest
from fastapi.testclient import TestClient

from app.api.main import create_app
from internal.infra.auth import clear_oidc_caches
from internal.infra.config.settings import get_settings
from internal.infra.observability.access_logging import SuppressAccessPathsFilter


def _access_record(path: str) -> logging.LogRecord:
    """Build one synthetic Uvicorn access log record for testing."""
    return logging.LogRecord(
        name="uvicorn.access",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg='%s - "%s %s HTTP/%s" %d',
        args=("127.0.0.1:12345", "GET", path, "1.1", 200),
        exc_info=None,
    )


def test_access_filter_hides_probe_paths() -> None:
    """Health and metrics requests should be filtered out from access logs."""
    access_filter = SuppressAccessPathsFilter({"/health", "/metrics"})

    assert access_filter.filter(_access_record("/health")) is False
    assert access_filter.filter(_access_record("/metrics?name[]=up")) is False


def test_access_filter_keeps_business_routes() -> None:
    """Normal API routes should still be logged."""
    access_filter = SuppressAccessPathsFilter({"/health", "/metrics"})

    assert access_filter.filter(_access_record("/v1/platforms")) is True


def test_api_request_lifecycle_log_omits_token_and_body(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """API request logs should expose safe lifecycle fields only."""
    monkeypatch.setenv("API_LOG_LEVEL", "INFO")
    monkeypatch.setenv("OIDC_ENABLED", "false")
    get_settings.cache_clear()
    clear_oidc_caches()
    caplog.set_level(logging.INFO, logger="app.api.main")

    client = TestClient(create_app(validate_database_on_startup=False))
    response = client.request(
        "GET",
        "/health",
        headers={"Authorization": "Bearer secret-token"},
        content="secret-body",
    )

    assert response.status_code == 200
    messages = "\n".join(record.getMessage() for record in caplog.records if record.name == "app.api.main")
    assert "api_request_finished" in messages
    assert "method=GET" in messages
    assert "route=/health" in messages
    assert "status=200" in messages
    assert "auth_required=False" in messages
    assert "secret-token" not in messages
    assert "secret-body" not in messages
    get_settings.cache_clear()
    clear_oidc_caches()


def test_api_authorization_denial_logs_safe_warning(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """OIDC denials should be logged without leaking authorization details."""
    monkeypatch.setenv("API_LOG_LEVEL", "INFO")
    monkeypatch.setenv("OIDC_ENABLED", "true")
    monkeypatch.setenv("OIDC_ISSUER_URL", "https://issuer.example/realms/demo")
    get_settings.cache_clear()
    clear_oidc_caches()
    caplog.set_level(logging.WARNING, logger="app.api.main")

    client = TestClient(create_app(validate_database_on_startup=False))
    response = client.get("/v1/platforms")

    assert response.status_code == 401
    messages = "\n".join(record.getMessage() for record in caplog.records if record.name == "app.api.main")
    assert "api_request_authorization_denied" in messages
    assert "method=GET" in messages
    assert "status=401" in messages
    assert "required_role=user" in messages
    assert "missing bearer token" not in messages
    get_settings.cache_clear()
    clear_oidc_caches()
