from app.accounts import views
from app.authz.models import Permission, Role, RolePermission, UserRole

from .conftest import PASSWORD, login


def _cookie_is_true(cookie, name: str) -> bool:
    value = cookie[name]
    return value is True or str(value).lower() == "true"


def test_login_returns_access_and_sets_http_only_refresh_cookie(
    api_client, alice, monkeypatch
):
    monkeypatch.setenv("REFRESH_COOKIE_SECURE", "true")

    response = login(api_client, "alice")

    assert response.status_code == 200
    assert "access" in response.data
    assert "refresh" not in response.data
    cookie = response.cookies[views.REFRESH_COOKIE_NAME]
    assert _cookie_is_true(cookie, "httponly")
    assert _cookie_is_true(cookie, "secure")
    assert cookie["samesite"].lower() == "lax"
    assert cookie["path"] == "/api/auth/"


def test_login_with_wrong_password_is_rejected(api_client, alice):
    response = login(api_client, "alice", password="wrong-password")

    assert response.status_code == 401
    assert "access" not in response.data
    assert views.REFRESH_COOKIE_NAME not in response.cookies


def test_me_requires_authentication(api_client):
    response = api_client.get("/api/me")

    assert response.status_code == 401


def test_me_returns_current_user(api_client, alice):
    role = Role.objects.create(name="TEST_PARTS_READER")
    permission = Permission.objects.create(
        code="parts:read",
        name="Read Parts",
    )
    RolePermission.objects.create(role=role, permission=permission)
    UserRole.objects.create(user=alice, role=role)

    token = login(api_client, "alice").data["access"]
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    response = api_client.get("/api/me")

    assert response.status_code == 200
    assert response.data["username"] == "alice"
    assert response.data["role"] == "sales"
    assert response.data["domain"] == "branch_tehran"
    assert "permissions" in response.data
    assert isinstance(response.data["permissions"], list)
    assert response.data["permissions"] == ["parts:read"]


def test_refresh_returns_new_access_token_from_cookie(api_client, alice):
    login_response = login(api_client, "alice")
    initial_refresh = login_response.cookies[views.REFRESH_COOKIE_NAME].value

    response = api_client.post("/api/auth/refresh")

    assert response.status_code == 200
    assert set(response.data) == {"access"}
    rotated = response.cookies[views.REFRESH_COOKIE_NAME]
    assert rotated.value != initial_refresh


def test_refresh_rotates_and_blacklists_previous_token(api_client, alice):
    login_response = login(api_client, "alice")
    initial_refresh = login_response.cookies[views.REFRESH_COOKIE_NAME].value

    response = api_client.post("/api/auth/refresh")
    assert response.status_code == 200
    assert set(response.data) == {"access"}
    rotated_refresh = response.cookies[views.REFRESH_COOKIE_NAME].value
    assert rotated_refresh != initial_refresh

    api_client.cookies[views.REFRESH_COOKIE_NAME] = initial_refresh
    replay_response = api_client.post("/api/auth/refresh")
    assert replay_response.status_code == 401


def test_refresh_accepts_json_body_fallback(api_client, alice):
    login_response = login(api_client, "alice")
    refresh = login_response.cookies[views.REFRESH_COOKIE_NAME].value
    api_client.cookies.clear()

    response = api_client.post(
        "/api/auth/refresh", {"refresh": refresh}, format="json"
    )

    assert response.status_code == 200
    assert set(response.data) == {"access"}
    assert views.REFRESH_COOKIE_NAME in response.cookies


def test_logout_clears_cookie_and_blacklists_token(api_client, alice):
    login_response = login(api_client, "alice")
    refresh = login_response.cookies[views.REFRESH_COOKIE_NAME].value

    response = api_client.delete("/api/auth/refresh")

    assert response.status_code == 204
    cleared = response.cookies[views.REFRESH_COOKIE_NAME]
    assert cleared.value == ""
    assert cleared["max-age"] == 0
    assert cleared["path"] == "/api/auth/"

    api_client.cookies.clear()
    replay_response = api_client.post(
        "/api/auth/refresh", {"refresh": refresh}, format="json"
    )
    assert replay_response.status_code == 401


def test_login_rate_limiting_enforces_five_requests_per_minute(api_client, alice):
    for _ in range(5):
        resp = login(api_client, "alice", password="wrong-password")
        assert resp.status_code == 401

    throttled_resp = login(api_client, "alice", password="wrong-password")
    assert throttled_resp.status_code == 429
