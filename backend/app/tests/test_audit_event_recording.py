"""Acceptance tests for auth audit event recording and redaction (Issue #110)."""

import json

import pytest
from django.contrib.auth import get_user_model
from django.test import RequestFactory
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from app.accounts.models import AuthAuditLog
from app.accounts.services import record_auth_event
from app.accounts.services.redaction import REDACTED
from app.authz.models import Permission, Role, RolePermission, UserRole

User = get_user_model()

PASSWORD = "test-pass-12345"
NEW_PASSWORD = "N3w!Audit-Pass-9f3a"
USER_AGENT = "audit-agent/1.0"

SENSITIVE_VALUES = {
    "password": "Plain-Password-Leak-001",
    "password_hash": "pbkdf2_sha256$600000$salt$hash-leak-002",
    "access_token": "eyJ.access-token-leak-003.signature",
    "refresh_token": "eyJ.refresh-token-leak-004.signature",
}


def _client_for(user) -> APIClient:
    client = APIClient()
    token = RefreshToken.for_user(user).access_token
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return client


def _event(event_type: str) -> AuthAuditLog:
    return AuthAuditLog.objects.get(event_type=event_type)


def _assert_timestamp_between(timestamp, before, after) -> None:
    assert before <= timestamp <= after


@pytest.fixture
def role_assignment_context(db):
    admin_role = Role.objects.create(name="AUDIT_ADMIN_ROLE")
    permission = Permission.objects.create(code="roles:assign", name="Assign Roles")
    RolePermission.objects.create(role=admin_role, permission=permission)

    admin = User.objects.create_user(
        username="role_admin",
        password=PASSWORD,
        is_staff=True,
    )
    UserRole.objects.create(user=admin, role=admin_role)

    target = User.objects.create_user(
        username="role_target",
        password=PASSWORD,
    )
    role = Role.objects.create(name="AUDITED_ROLE")
    return admin, target, role


@pytest.mark.django_db
def test_login_success_records_all_fields(
    api_client, alice, django_capture_on_commit_callbacks
):
    before = timezone.now()
    with django_capture_on_commit_callbacks(execute=True):
        response = api_client.post(
            "/api/auth/login",
            {"username": "alice", "password": PASSWORD},
            format="json",
            HTTP_USER_AGENT=USER_AGENT,
        )
    after = timezone.now()

    assert response.status_code == 200
    event = _event(AuthAuditLog.EventType.LOGIN_SUCCESS)
    assert event.user == alice
    _assert_timestamp_between(event.timestamp, before, after)
    assert event.ip_address == "127.0.0.1"
    assert event.user_agent == USER_AGENT


@pytest.mark.django_db
def test_login_failed_records_all_fields(api_client, alice):
    before = timezone.now()
    response = api_client.post(
        "/api/auth/login",
        {"username": "alice", "password": "wrong-password"},
        format="json",
        HTTP_USER_AGENT=USER_AGENT,
    )
    after = timezone.now()

    assert response.status_code == 401
    event = _event(AuthAuditLog.EventType.LOGIN_FAILED)
    assert event.user is None
    _assert_timestamp_between(event.timestamp, before, after)
    assert event.ip_address == "127.0.0.1"
    assert event.user_agent == USER_AGENT


@pytest.mark.django_db
def test_password_changed_records_all_fields(
    alice, django_capture_on_commit_callbacks
):
    client = _client_for(alice)
    before = timezone.now()
    with django_capture_on_commit_callbacks(execute=True):
        response = client.post(
            "/api/auth/change-password",
            {"old_password": PASSWORD, "new_password": NEW_PASSWORD},
            format="json",
            HTTP_USER_AGENT=USER_AGENT,
        )
    after = timezone.now()

    assert response.status_code == 204
    event = _event(AuthAuditLog.EventType.PASSWORD_CHANGED)
    assert event.user == alice
    _assert_timestamp_between(event.timestamp, before, after)
    assert event.ip_address == "127.0.0.1"
    assert event.user_agent == USER_AGENT


@pytest.mark.django_db
def test_role_assigned_records_all_fields(role_assignment_context):
    admin, target, role = role_assignment_context
    before = timezone.now()
    response = _client_for(admin).post(
        f"/api/authz/users/{target.pk}/roles/",
        {"role_name": role.name},
        format="json",
        HTTP_USER_AGENT=USER_AGENT,
    )
    after = timezone.now()

    assert response.status_code == 201
    event = _event(AuthAuditLog.EventType.ROLE_ASSIGNED)
    assert event.user == target
    _assert_timestamp_between(event.timestamp, before, after)
    assert event.ip_address == "127.0.0.1"
    assert event.user_agent == USER_AGENT
    assert event.metadata["role"] == role.name
    assert event.metadata["assigned_by"] == admin.username


@pytest.mark.django_db
@pytest.mark.parametrize("key,secret", sorted(SENSITIVE_VALUES.items()))
def test_sensitive_metadata_is_redacted_before_storage(key, secret):
    log = record_auth_event(
        AuthAuditLog.EventType.LOGIN_FAILED,
        metadata={"nested": {key: secret}, "safe": "keep"},
        **{key: secret},
    )

    assert log is not None
    log.refresh_from_db()
    assert log.metadata[key] == REDACTED
    assert log.metadata["nested"][key] == REDACTED
    assert log.metadata["safe"] == "keep"

    dumped = json.dumps(list(AuthAuditLog.objects.values()), default=str)
    assert secret not in dumped


@pytest.mark.django_db
def test_full_record_json_dump_contains_no_sensitive_values():
    request = RequestFactory().post(
        "/api/auth/login",
        REMOTE_ADDR="203.0.113.7",
        HTTP_USER_AGENT=USER_AGENT,
    )

    for event_type in AuthAuditLog.EventType.values:
        log = record_auth_event(
            event_type,
            request=request,
            metadata={"nested": dict(SENSITIVE_VALUES)},
            **SENSITIVE_VALUES,
        )
        assert log is not None

    assert AuthAuditLog.objects.count() == 4
    dumped = json.dumps(list(AuthAuditLog.objects.values()), default=str)

    for secret in SENSITIVE_VALUES.values():
        assert secret not in dumped

    assert "203.0.113.7" in dumped
    assert USER_AGENT in dumped

    for row in AuthAuditLog.objects.values():
        for key in SENSITIVE_VALUES:
            assert row["metadata"][key] == REDACTED
            assert row["metadata"]["nested"][key] == REDACTED
