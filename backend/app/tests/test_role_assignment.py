"""Integration tests for runtime role assignment and its audit trail."""

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from app.accounts.models import AuthAuditLog
from app.authz.models import Permission, Role, RolePermission, UserRole

User = get_user_model()

PASSWORD = "test-pass-12345"
ROLE_NAME = "WAREHOUSE_MANAGER"


@pytest.fixture
def assignment_setup(db):
    admin_role = Role.objects.create(name="ADMIN")
    assign_permission = Permission.objects.create(
        code="roles:assign",
        name="Assign Roles",
    )
    RolePermission.objects.create(role=admin_role, permission=assign_permission)

    admin = User.objects.create_user(
        username="admin_user",
        password=PASSWORD,
        role=User.Role.ADMIN,
        domain="branch_tehran",
    )
    UserRole.objects.create(user=admin, role=admin_role)

    target = User.objects.create_user(
        username="target_user",
        password=PASSWORD,
        role=User.Role.SALES,
        domain="branch_tehran",
    )
    caller = User.objects.create_user(
        username="plain_user",
        password=PASSWORD,
        role=User.Role.SALES,
        domain="branch_tehran",
    )
    role = Role.objects.create(name=ROLE_NAME)

    return {
        "admin": admin,
        "target": target,
        "caller": caller,
        "role": role,
    }


def _client_for(user) -> APIClient:
    client = APIClient()
    token = RefreshToken.for_user(user).access_token
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return client


def _url(user) -> str:
    return f"/api/authz/users/{user.pk}/roles/"


def _role_events():
    return AuthAuditLog.objects.filter(
        event_type=AuthAuditLog.EventType.ROLE_ASSIGNED
    )


def test_assignment_creates_user_role_and_exactly_one_audit_event(assignment_setup):
    admin = assignment_setup["admin"]
    target = assignment_setup["target"]
    role = assignment_setup["role"]

    response = _client_for(admin).post(
        _url(target), {"role_name": role.name}, format="json"
    )

    assert response.status_code == 201
    assert UserRole.objects.filter(user=target, role=role).count() == 1
    assert _role_events().count() == 1

    event = _role_events().get()
    assert event.user == target
    assert event.metadata["role"] == role.name
    assert event.metadata["assigned_by"] == admin.username
    assert event.ip_address == "127.0.0.1"


def test_audit_metadata_keeps_role_name_after_role_is_deleted(assignment_setup):
    admin = assignment_setup["admin"]
    target = assignment_setup["target"]
    role = assignment_setup["role"]

    _client_for(admin).post(_url(target), {"role_name": role.name}, format="json")
    role.delete()

    event = _role_events().get()
    assert event.metadata["role"] == ROLE_NAME


def test_duplicate_assignment_does_not_create_a_second_row(assignment_setup):
    admin = assignment_setup["admin"]
    target = assignment_setup["target"]
    role = assignment_setup["role"]
    client = _client_for(admin)

    first = client.post(_url(target), {"role_name": role.name}, format="json")
    second = client.post(_url(target), {"role_name": role.name}, format="json")

    assert first.status_code == 201
    assert second.status_code == 201
    assert UserRole.objects.filter(user=target, role=role).count() == 1
    assert _role_events().count() == 1


def test_caller_without_roles_assign_permission_is_forbidden(assignment_setup):
    caller = assignment_setup["caller"]
    target = assignment_setup["target"]
    role = assignment_setup["role"]

    response = _client_for(caller).post(
        _url(target), {"role_name": role.name}, format="json"
    )

    assert response.status_code == 403
    assert not UserRole.objects.filter(user=target, role=role).exists()
    assert _role_events().count() == 0


def test_unauthenticated_request_is_rejected(assignment_setup):
    target = assignment_setup["target"]
    role = assignment_setup["role"]

    response = APIClient().post(_url(target), {"role_name": role.name}, format="json")

    assert response.status_code == 401
    assert not UserRole.objects.filter(user=target, role=role).exists()
    assert _role_events().count() == 0


def test_unknown_role_returns_400(assignment_setup):
    admin = assignment_setup["admin"]
    target = assignment_setup["target"]

    response = _client_for(admin).post(
        _url(target), {"role_name": "DOES_NOT_EXIST"}, format="json"
    )

    assert response.status_code == 400
    assert not UserRole.objects.filter(user=target).exists()
    assert _role_events().count() == 0


def test_unknown_target_user_returns_400(assignment_setup):
    admin = assignment_setup["admin"]
    role = assignment_setup["role"]

    response = _client_for(admin).post(
        "/api/authz/users/999999/roles/", {"role_name": role.name}, format="json"
    )

    assert response.status_code == 400
    assert _role_events().count() == 0
