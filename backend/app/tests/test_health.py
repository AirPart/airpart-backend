from datetime import datetime

import pytest
from django.db import OperationalError

from app.accounts.views import HealthCheckView


@pytest.mark.django_db
def test_health_endpoint_reports_healthy_database(api_client):
    response = api_client.get("/api/health/")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "healthy"
    assert payload["database"] == "connected"
    parsed = datetime.fromisoformat(payload["timestamp"].replace("Z", "+00:00"))
    assert parsed.tzinfo is not None


@pytest.mark.django_db
def test_health_endpoint_returns_503_when_database_is_unavailable(
    api_client, monkeypatch
):
    def raise_connection_error():
        raise OperationalError("database unavailable")

    monkeypatch.setattr(
        "django.db.connection.ensure_connection",
        raise_connection_error,
    )

    response = api_client.get("/api/health/")

    assert response.status_code == 503
    payload = response.json()
    assert payload["status"] == "unhealthy"
    assert payload["database"] == "disconnected"
    assert payload["timestamp"].endswith("Z")


@pytest.mark.django_db
def test_health_endpoint_returns_503_when_migrations_are_pending(
    api_client, monkeypatch
):
    monkeypatch.setattr(
        HealthCheckView,
        "_check_migrations",
        staticmethod(lambda: False),
    )

    response = api_client.get("/api/health/")

    assert response.status_code == 503
    payload = response.json()
    assert payload["status"] == "unhealthy"
    assert payload["database"] == "connected"
