import pytest
from  app.authz.models import Permission, Role, RolePermission, UserRole

from .conftest import PASSWORD, login


def test_login_returns_access_and_refresh(api_client, alice):
    response = login(api_client, "alice")

    assert response.status_code == 200
    assert "access" in response.data
    assert "refresh" in response.data


def test_login_with_wrong_password_is_rejected(api_client, alice):
    response = login(api_client, "alice", password="wrong-password")

    assert response.status_code == 401
    assert "access" not in response.data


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



def test_refresh_returns_new_access_token(api_client, alice):
    refresh = login(api_client, "alice").data["refresh"]

    response = api_client.post("/api/auth/refresh", {"refresh": refresh}, format="json")

    assert response.status_code == 200
    assert "access" in response.data

def test_refresh_rotates_and_blacklists_previous_token(api_client, alice):
    initial_refresh = login(api_client, "alice").data["refresh"]

    response = api_client.post(
        "/api/auth/refresh", {"refresh": initial_refresh}, format="json"
    )
    assert response.status_code == 200
    assert "access" in response.data
    assert "refresh" in response.data
    assert response.data["refresh"] != initial_refresh

    replay_response = api_client.post(
        "/api/auth/refresh", {"refresh": initial_refresh}, format="json"
    )
    assert replay_response.status_code == 401


def test_login_rate_limiting_enforces_five_requests_per_minute(api_client, alice):
    for _ in range(5):
        resp = login(api_client, "alice", password="wrong-password")
        assert resp.status_code == 401

    throttled_resp = login(api_client, "alice", password="wrong-password")
    assert throttled_resp.status_code == 429