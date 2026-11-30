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
    class FakeCursor:
    def __init__(self, user):
        self.user = user

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, *args, **kwargs):
        pass

    def fetchone(self):
        return self.user


class FakeConnection:
    def __init__(self, user):
        self.user = user

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def cursor(self):
        return FakeCursor(self.user)


def test_login_creates_secure_session(client, monkeypatch):
    from app.routes import auth as auth_routes

    user = (
        "00000000-0000-0000-0000-000000000001",
        "owner@example.com",
        "LOGOS Owner",
        "fake-password-hash",
        True,
    )

    monkeypatch.setattr(
        auth_routes,
        "get_db_connection",
        lambda: FakeConnection(user),
    )
    monkeypatch.setattr(
        auth_routes,
        "verify_password",
        lambda password, stored_hash: True,
    )
    monkeypatch.setattr(
        auth_routes,
        "create_session",
        lambda **kwargs: {
            "token": "test-session-token",
            "expires_at": "2027-01-01T00:00:00+00:00",
        },
    )

    response = client.post(
        "/api/auth/login",
        json={
            "email": "OWNER@example.com",
            "password": "correct-password",
        },
    )

    assert response.status_code == 200
    assert response.json()["authenticated"] is True
    assert response.cookies.get("logos_session") == "test-session-token"

    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "secure" in cookie
    assert "samesite=lax" in cookie


def test_login_rejects_wrong_password(client, monkeypatch):
    from app.routes import auth as auth_routes

    user = (
        "00000000-0000-0000-0000-000000000001",
        "owner@example.com",
        "LOGOS Owner",
        "fake-password-hash",
        True,
    )

    monkeypatch.setattr(
        auth_routes,
        "get_db_connection",
        lambda: FakeConnection(user),
    )
    monkeypatch.setattr(
        auth_routes,
        "verify_password",
        lambda password, stored_hash: False,
    )

    response = client.post(
        "/api/auth/login",
        json={
            "email": "owner@example.com",
            "password": "wrong-password",
        },
    )

    assert response.status_code == 401


def test_login_rejects_inactive_user(client, monkeypatch):
    from app.routes import auth as auth_routes

    user = (
        "00000000-0000-0000-0000-000000000001",
        "owner@example.com",
        "LOGOS Owner",
        "fake-password-hash",
        False,
    )

    monkeypatch.setattr(
        auth_routes,
        "get_db_connection",
        lambda: FakeConnection(user),
    )

    response = client.post(
        "/api/auth/login",
        json={
            "email": "owner@example.com",
            "password": "correct-password",
        },
    )

    assert response.status_code == 401


def test_me_returns_authenticated_user(client, monkeypatch):
    from app.auth import dependencies

    monkeypatch.setattr(
        dependencies,
        "validate_session",
        lambda token: {
            "user_id": "user-123",
            "email": "owner@example.com",
            "display_name": "LOGOS Owner",
            "roles": ["owner"],
            "permissions": ["users.read"],
        },
    )

    client.cookies.set("logos_session", "valid-test-token")
    response = client.get("/api/auth/me")

    assert response.status_code == 200
    assert response.json()["authenticated"] is True
    assert response.json()["user"]["roles"] == ["owner"]


def test_logout_revokes_session(client, monkeypatch):
    from app.routes import auth as auth_routes

    revoked = []

    monkeypatch.setattr(
        auth_routes,
        "revoke_session",
        lambda token: revoked.append(token) or True,
    )

    client.cookies.set("logos_session", "valid-test-token")
    response = client.post("/api/auth/logout")

    assert response.status_code == 200
    assert revoked == ["valid-test-token"]
    assert "logos_session" in response.headers.get("set-cookie", "")
