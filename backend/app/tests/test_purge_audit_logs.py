"""Tests for the auth audit log purge management command."""

from datetime import timedelta
from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import override_settings
from django.utils import timezone

from app.accounts.models import AuthAuditLog


def _create_log(days_ago: int) -> AuthAuditLog:
    log = AuthAuditLog.objects.create(
        event_type=AuthAuditLog.EventType.LOGIN_SUCCESS
    )
    AuthAuditLog.objects.filter(pk=log.pk).update(
        timestamp=timezone.now() - timedelta(days=days_ago)
    )
    return log


@pytest.mark.django_db
def test_purge_deletes_records_older_than_90_days_by_default():
    old = _create_log(days_ago=91)
    recent = _create_log(days_ago=89)

    call_command("purge_auth_audit_logs")

    assert not AuthAuditLog.objects.filter(pk=old.pk).exists()
    assert AuthAuditLog.objects.filter(pk=recent.pk).exists()


@pytest.mark.django_db
def test_purge_honours_configurable_day_count():
    old = _create_log(days_ago=31)
    recent = _create_log(days_ago=29)

    call_command("purge_auth_audit_logs", "--days", "30")

    assert not AuthAuditLog.objects.filter(pk=old.pk).exists()
    assert AuthAuditLog.objects.filter(pk=recent.pk).exists()


@pytest.mark.django_db
@override_settings(AUDIT_LOG_RETENTION_DAYS=30)
def test_purge_uses_configured_setting_as_default():
    old = _create_log(days_ago=31)
    recent = _create_log(days_ago=29)

    call_command("purge_auth_audit_logs")

    assert not AuthAuditLog.objects.filter(pk=old.pk).exists()
    assert AuthAuditLog.objects.filter(pk=recent.pk).exists()


@pytest.mark.django_db
def test_purge_dry_run_keeps_records():
    old = _create_log(days_ago=91)
    output = StringIO()

    call_command("purge_auth_audit_logs", "--dry-run", stdout=output)

    assert AuthAuditLog.objects.filter(pk=old.pk).exists()
    assert "1" in output.getvalue()


@pytest.mark.django_db
def test_purge_rejects_non_positive_day_count():
    with pytest.raises(CommandError):
        call_command("purge_auth_audit_logs", "--days", "0")
