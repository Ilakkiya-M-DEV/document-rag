import json
import logging

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.config import DEFAULT_CORS_ORIGINS, get_settings
from app.core.logging_config import JsonFormatter
from app.main import app, handle_unexpected_exception


def test_health_endpoint_returns_expected_body_and_status() -> None:
    response = TestClient(app).get("/api/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "message": "Document RAG backend is running",
    }


def test_local_frontend_origin_is_allowed_by_cors() -> None:
    response = TestClient(app).options(
        "/api/health",
        headers={
            "Origin": DEFAULT_CORS_ORIGINS[0],
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == DEFAULT_CORS_ORIGINS[0]


def test_unexpected_errors_return_a_safe_generic_response() -> None:
    test_app = FastAPI()
    test_app.add_exception_handler(Exception, handle_unexpected_exception)

    @test_app.get("/test-error")
    def fail() -> None:
        raise RuntimeError("private internal detail")

    response = TestClient(test_app, raise_server_exceptions=False).get("/test-error")

    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error"}
    assert "private internal detail" not in response.text


def test_settings_read_cors_origins_from_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(
        "CORS_ALLOWED_ORIGINS",
        "http://localhost:7000, http://127.0.0.1:7000",
    )
    get_settings.cache_clear()
    try:
        settings = get_settings()
    finally:
        get_settings.cache_clear()

    assert settings.cors_allowed_origins == (
        "http://localhost:7000",
        "http://127.0.0.1:7000",
    )


def test_application_logs_are_structured_json() -> None:
    record = logging.LogRecord(
        name="app.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="health check",
        args=(),
        exc_info=None,
    )
    record.event = "api.health"

    payload = json.loads(JsonFormatter().format(record))

    assert payload["level"] == "INFO"
    assert payload["message"] == "health check"
    assert payload["event"] == "api.health"
