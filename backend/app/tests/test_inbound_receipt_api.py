import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from app.authz.models import Permission, Role, RolePermission, UserRole
from app.inventory.models import InboundReceipt, Warehouse

User = get_user_model()


def _grant(user, *codes):
    role = Role.objects.create(name=f"ROLE-{user.username}")
    for code in codes:
        permission, _ = Permission.objects.get_or_create(
            code=code, defaults={"name": code}
        )
        RolePermission.objects.create(role=role, permission=permission)
    UserRole.objects.create(user=user, role=role)


@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def manager(db):
    user = User.objects.create_user(
        username="receipt-manager", password="receipt-manager-password"
    )
    _grant(user, "inventory:view", "inventory:manage")
    return user


@pytest.fixture
def manager_client(client, manager):
    client.force_authenticate(user=manager)
    return client


@pytest.fixture
def warehouse(manager):
    return Warehouse.objects.create(
        name="Central Warehouse", address="Tehran Airport", manager=manager
    )


@pytest.mark.django_db
def test_inbound_receipt_api_creates_and_lists_draft_headers(
    manager_client, warehouse
):
    list_url = reverse("inbound-receipt-list")
    assert manager_client.get(list_url).json() == []
    payload = {
        "supplier": "  Acme Air Parts  ",
        "warehouse": warehouse.pk,
        "reference_document": "  PO-1001  ",
    }
    response = manager_client.post(list_url, payload, format="json")
    assert response.status_code == status.HTTP_201_CREATED
    created = response.json()
    assert set(created) == {
        "id", "supplier", "warehouse", "reference_document", "date",
        "status", "created_at", "updated_at",
    }
    assert created["supplier"] == "Acme Air Parts"
    assert created["warehouse"] == warehouse.pk
    assert created["reference_document"] == "PO-1001"
    assert created["date"] == timezone.localdate().isoformat()
    assert created["status"] == InboundReceipt.Status.DRAFT
    assert manager_client.get(list_url).json() == [created]


@pytest.mark.django_db
def test_inbound_receipt_api_validates_header_fields(manager_client, warehouse):
    list_url = reverse("inbound-receipt-list")
    cases = [
        ({"warehouse": warehouse.pk}, "supplier"),
        ({"supplier": "   ", "warehouse": warehouse.pk}, "supplier"),
        ({"supplier": "Acme"}, "warehouse"),
        ({"supplier": "Acme", "warehouse": 999999}, "warehouse"),
        ({"supplier": "Acme", "warehouse": warehouse.pk, "date": "bad"}, "date"),
    ]
    for payload, field in cases:
        response = manager_client.post(list_url, payload, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert field in response.json()

    warehouse.is_active = False
    warehouse.save(update_fields=["is_active"])
    inactive = manager_client.post(
        list_url, {"supplier": "Acme", "warehouse": warehouse.pk}, format="json"
    )
    assert inactive.status_code == status.HTTP_400_BAD_REQUEST
    assert "warehouse" in inactive.json()
    assert InboundReceipt.objects.count() == 0


@pytest.mark.django_db
def test_inbound_receipt_api_requires_authentication_and_permissions(
    client, warehouse
):
    list_url = reverse("inbound-receipt-list")
    assert client.get(list_url).status_code == status.HTTP_401_UNAUTHORIZED

    viewer = User.objects.create_user(
        username="receipt-viewer", password="receipt-viewer-password"
    )
    _grant(viewer, "inventory:view")
    client.force_authenticate(user=viewer)
    assert client.get(list_url).status_code == status.HTTP_200_OK
    payload = {"supplier": "Acme", "warehouse": warehouse.pk}
    denied = client.post(list_url, payload, format="json")
    assert denied.status_code == status.HTTP_403_FORBIDDEN

    curator = User.objects.create_user(
        username="receipt-curator", password="receipt-curator-password"
    )
    _grant(curator, "inventory:manage")
    client.force_authenticate(user=curator)
    assert client.get(list_url).status_code == status.HTTP_403_FORBIDDEN
    created = client.post(list_url, payload, format="json")
    assert created.status_code == status.HTTP_201_CREATED
    assert client.get(list_url).status_code == status.HTTP_403_FORBIDDEN
