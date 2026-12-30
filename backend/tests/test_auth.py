"""Tests for centralized authentication in app.core.auth and media token access."""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient

from app.main import app
from app.core.auth import get_supabase_client

client = TestClient(app)


def test_missing_token_rejected():
    resp = client.get("/api/v1/wardrobe/items")
    assert resp.status_code in (401, 403)


def test_dev_tokens_resolve_expected_users():
    # Test dev-token via media endpoint (404 means auth passed and user_id matched)
    resp = client.get(
        "/api/v1/wardrobe/capture/images/d6dd3895-95c9-414b-8f08-863ba3985492/originals/nonexistent.jpg",
        headers={"Authorization": "Bearer dev-token"},
    )
    assert resp.status_code == 404

    resp_other = client.get(
        "/api/v1/wardrobe/capture/images/user-dev_custom/originals/nonexistent.jpg",
        headers={"Authorization": "Bearer dev_custom"},
    )
    assert resp_other.status_code == 404


def test_media_access_query_token_and_ownership():
    uid = "d6dd3895-95c9-414b-8f08-863ba3985492"
    # Missing token -> 401
    r_missing = client.get(f"/api/v1/wardrobe/capture/images/{uid}/originals/test.jpg")
    assert r_missing.status_code == 401

    # Wrong user -> 403
    r_forbidden = client.get(
        f"/api/v1/wardrobe/capture/images/{uid}/originals/test.jpg?token=dev-other"
    )
    assert r_forbidden.status_code == 403

    # Matching ?token= -> passes auth (404 for nonexistent file)
    r_ok = client.get(
        f"/api/v1/wardrobe/capture/images/{uid}/originals/test.jpg?token=dev-token"
    )
    assert r_ok.status_code == 404


def test_valid_jwt_via_supabase_client():
    mock_supabase = MagicMock()
    mock_supabase.auth.get_user.return_value = SimpleNamespace(
        user=SimpleNamespace(id="jwt-user-123", email="jwt@example.com")
    )

    with patch("app.core.auth.get_supabase_client", return_value=mock_supabase):
        app.dependency_overrides[get_supabase_client] = lambda: mock_supabase
        try:
            resp = client.get(
                "/api/v1/wardrobe/capture/images/jwt-user-123/originals/test.jpg",
                headers={"Authorization": "Bearer valid.jwt.token"},
            )
            assert resp.status_code == 404  # Auth succeeded & user_id matched
        finally:
            app.dependency_overrides.pop(get_supabase_client, None)


def test_invalid_jwt_rejected():
    mock_supabase = MagicMock()
    mock_supabase.auth.get_user.side_effect = Exception("Invalid JWT signature")

    app.dependency_overrides[get_supabase_client] = lambda: mock_supabase
    try:
        resp = client.get(
            "/api/v1/wardrobe/items",
            headers={"Authorization": "Bearer invalid.jwt.token"},
        )
        assert resp.status_code == 401
    finally:
        app.dependency_overrides.pop(get_supabase_client, None)

    with patch("app.core.auth.get_supabase_client", return_value=mock_supabase):
        resp_media = client.get(
            "/api/v1/wardrobe/capture/images/jwt-user-123/originals/test.jpg?token=invalid.jwt.token"
        )
        assert resp_media.status_code == 401



def test_dev_tokens_disabled_without_explicit_opt_in(monkeypatch):
    from app.core.auth import _resolve_dev_user, get_optional_user_id
    monkeypatch.delenv("TESS_ALLOW_DEV_TOKENS", raising=False)
    assert _resolve_dev_user("dev-token") is None
    assert _resolve_dev_user("dev-other") is None
    mock_supabase = MagicMock()
    mock_supabase.auth.get_user.side_effect = Exception("Invalid JWT")
    with patch("app.core.auth.get_supabase_client", return_value=mock_supabase):
        assert get_optional_user_id(token="dev-token") is None
    app.dependency_overrides[get_supabase_client] = lambda: mock_supabase
    try:
        response = client.get("/api/v1/wardrobe/items", headers={"Authorization": "Bearer dev-token"})
        assert response.status_code == 401
    finally:
        app.dependency_overrides.pop(get_supabase_client, None)
