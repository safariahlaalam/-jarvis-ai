"""Authentication middleware regression tests for LOGOS."""

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("SERVICE_TOKEN", "test-only-service-token")
    get_settings.cache_clear()

    from app.main import create_app

    with TestClient(create_app()) as test_client:
        yield test_client

    get_settings.cache_clear()


def test_missing_token_returns_401(client):
    response = client.get("/api/sectors")
    assert response.status_code == 401


def test_invalid_token_returns_401(client):
    response = client.get(
        "/api/sectors",
        headers={"X-Service-Token": "wrong-token"},
    )
    assert response.status_code == 401


def test_valid_token_returns_200(client):
    response = client.get(
        "/api/sectors",
        headers={"X-Service-Token": "test-only-service-token"},
    )
    assert response.status_code == 200


def test_health_is_public(client):
    response = client.get("/api/health")
    assert response.status_code == 200


def test_login_bypasses_legacy_middleware(client):
    response = client.post("/api/auth/login")
    assert response.status_code == 422


def test_logout_bypasses_legacy_middleware(client):
    response = client.post("/api/auth/logout")
    assert response.status_code == 200


def test_me_bypasses_legacy_middleware_but_requires_session(client):
    response = client.get("/api/auth/me")
    assert response.status_code == 401


def test_auth_login_rejects_invalid_email(client):
    response = client.post(
        "/api/auth/login",
        json={"email": "not-an-email", "password": "test-password"},
    )
    assert response.status_code == 422


def test_missing_service_token_fails_closed(monkeypatch):
    monkeypatch.setenv("SERVICE_TOKEN", "")
    get_settings.cache_clear()

    from app.main import create_app

    with TestClient(create_app()) as test_client:
        response = test_client.get("/api/sectors")

    assert response.status_code == 503
    get_settings.cache_clear()
