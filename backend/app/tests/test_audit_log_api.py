"""Tests for the read-only authentication audit log API."""

from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from app.accounts.models import AuthAuditLog
from app.authz.models import Permission, Role, RolePermission, UserRole

User = get_user_model()

URL = "/api/auth/audit-logs"
PASSWORD = "test-pass-12345"


@pytest.fixture
def staff_user(db):
    return User.objects.create_user(
        username="audit_admin",
        password=PASSWORD,
        is_staff=True,
    )


@pytest.fixture
def audit_logs(db):
    alice = User.objects.create_user(username="alice", password=PASSWORD)
    bob = User.objects.create_user(username="bob", password=PASSWORD)
    now = timezone.now()

    first = AuthAuditLog.objects.create(
        event_type=AuthAuditLog.EventType.LOGIN_FAILED,
        user=alice,
        metadata={"reason": "invalid_credentials"},
    )
    second = AuthAuditLog.objects.create(
        event_type=AuthAuditLog.EventType.LOGIN_SUCCESS,
        user=bob,
        metadata={"method": "jwt"},
    )
    third = AuthAuditLog.objects.create(
        event_type=AuthAuditLog.EventType.PASSWORD_CHANGED,
        user=alice,
        metadata={"source": "api"},
    )

    AuthAuditLog.objects.filter(pk=first.pk).update(
        timestamp=now - timedelta(days=5)
    )
    AuthAuditLog.objects.filter(pk=second.pk).update(
        timestamp=now - timedelta(days=2)
    )
    AuthAuditLog.objects.filter(pk=third.pk).update(
        timestamp=now - timedelta(days=40)
    )

    return {"alice": alice, "bob": bob, "first": first, "second": second, "third": third}


def _client_for(user) -> APIClient:
    client = APIClient()
    token = RefreshToken.for_user(user).access_token
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return client


def test_anonymous_cannot_list_audit_logs(db):
    response = APIClient().get(URL)

    assert response.status_code == 401


def test_regular_user_receives_403(audit_logs):
    response = _client_for(audit_logs["alice"]).get(URL)

    assert response.status_code == 403


def test_staff_user_can_list_audit_logs(audit_logs, staff_user):
    response = _client_for(staff_user).get(URL)

    assert response.status_code == 200
    assert response.data["count"] == 3
    assert len(response.data["results"]) == 3


def test_user_with_audit_view_permission_can_list(
    audit_logs, django_user_model
):
    role = Role.objects.create(name="AUDITOR")
    permission = Permission.objects.create(code="audit:view", name="View Audit Log")
    RolePermission.objects.create(role=role, permission=permission)
    auditor = django_user_model.objects.create_user(
        username="auditor",
        password=PASSWORD,
    )
    UserRole.objects.create(user=auditor, role=role)

    response = _client_for(auditor).get(URL)

    assert response.status_code == 200
    assert response.data["count"] == 3


def test_response_is_paginated(audit_logs, staff_user):
    for _ in range(22):
        AuthAuditLog.objects.create(event_type=AuthAuditLog.EventType.LOGIN_SUCCESS)

    client = _client_for(staff_user)
    first_page = client.get(URL)
    second_page = client.get(URL, {"page": 2})

    assert first_page.status_code == 200
    assert set(first_page.data) == {"count", "next", "previous", "results"}
    assert first_page.data["count"] == 25
    assert len(first_page.data["results"]) == 20
    assert first_page.data["next"] is not None
    assert first_page.data["previous"] is None

    assert len(second_page.data["results"]) == 5
    assert second_page.data["next"] is None


def test_page_size_is_capped(audit_logs, staff_user):
    response = _client_for(staff_user).get(URL, {"page_size": 1})

    assert response.status_code == 200
    assert len(response.data["results"]) == 1


def test_filters_by_event_type(audit_logs, staff_user):
    response = _client_for(staff_user).get(URL, {"event_type": "login_failed"})

    assert response.status_code == 200
    assert response.data["count"] == 1
    assert response.data["results"][0]["event_type"] == "login_failed"


def test_invalid_event_type_returns_400(audit_logs, staff_user):
    response = _client_for(staff_user).get(URL, {"event_type": "not_real"})

    assert response.status_code == 400


def test_filters_by_user_id_and_username(audit_logs, staff_user):
    alice = audit_logs["alice"]
    client = _client_for(staff_user)

    by_id = client.get(URL, {"user": alice.pk})
    by_username = client.get(URL, {"user": alice.username})

    assert by_id.status_code == 200
    assert by_username.status_code == 200
    assert by_id.data["count"] == 2
    assert by_username.data["count"] == 2
    assert all(row["username"] == "alice" for row in by_id.data["results"])


def test_filters_by_date_range(audit_logs, staff_user):
    now = timezone.now()
    date_from = (now - timedelta(days=10)).date().isoformat()
    date_to = (now - timedelta(days=10)).date().isoformat()
    client = _client_for(staff_user)

    recent = client.get(URL, {"date_from": date_from})
    older = client.get(URL, {"date_to": date_to})

    assert recent.status_code == 200
    assert recent.data["count"] == 2
    assert older.status_code == 200
    assert older.data["count"] == 1
    assert older.data["results"][0]["event_type"] == "password_changed"


def test_invalid_date_returns_400(audit_logs, staff_user):
    response = _client_for(staff_user).get(URL, {"date_from": "not-a-date"})

    assert response.status_code == 400


def test_endpoint_is_read_only(audit_logs, staff_user):
    client = _client_for(staff_user)
    before = AuthAuditLog.objects.count()

    assert client.post(URL, {}, format="json").status_code == 405
    assert client.put(URL, {}, format="json").status_code == 405
    assert client.patch(URL, {}, format="json").status_code == 405
    assert client.delete(URL).status_code == 405
    assert AuthAuditLog.objects.count() == before
