from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from app.authz.models import Permission, Role, RolePermission, UserRole
from app.inventory.models import InboundReceipt, InboundReceiptItem, Part, Warehouse

User = get_user_model()


def _grant(user, *codes):
    role = Role.objects.create(name=f"ROLE-{user.username}")
    for code in codes:
        permission, _ = Permission.objects.get_or_create(
            code=code, defaults={"name": code}
        )
        RolePermission.objects.create(role=role, permission=permission)
    UserRole.objects.create(user=user, role=role)


def _items(part, *rows):
    return [
        {"part": part.pk, "quantity": quantity, "unit_price": unit_price}
        for quantity, unit_price in rows
    ]


def _valid_items(part):
    return _items(part, ("1.000", "10.00"))


def _error_keys(value):
    if isinstance(value, dict):
        for key, child in value.items():
            yield key
            yield from _error_keys(child)
    elif isinstance(value, list):
        for child in value:
            yield from _error_keys(child)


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


@pytest.fixture
def part(db):
    return Part.objects.create(name="Brake Pad", sku="BP-01", barcode="BP-0001")


@pytest.mark.django_db
def test_inbound_receipt_api_creates_and_lists_draft_headers(
    manager_client, warehouse, part
):
    list_url = reverse("inbound-receipt-list")
    assert manager_client.get(list_url).json() == []
    payload = {
        "supplier": "  Acme Air Parts  ",
        "warehouse": warehouse.pk,
        "reference_document": "  PO-1001  ",
        "items": _items(part, ("2.500", "10.25"), ("1.000", "3.00")),
    }
    response = manager_client.post(list_url, payload, format="json")
    assert response.status_code == status.HTTP_201_CREATED
    created = response.json()
    assert set(created) == {
        "id",
        "supplier",
        "warehouse",
        "reference_document",
        "date",
        "status",
        "items",
        "total",
        "created_at",
        "updated_at",
    }
    assert set(created["items"][0]) == {
        "id",
        "part",
        "part_name",
        "part_sku",
        "quantity",
        "unit_price",
        "line_total",
    }
    assert created["supplier"] == "Acme Air Parts"
    assert created["warehouse"] == warehouse.pk
    assert created["reference_document"] == "PO-1001"
    assert created["date"] == timezone.localdate().isoformat()
    assert created["status"] == InboundReceipt.Status.DRAFT
    assert len(created["items"]) == 2
    assert created["items"][0]["part"] == part.pk
    assert created["items"][0]["part_name"] == part.name
    assert created["items"][0]["part_sku"] == part.sku
    assert [Decimal(item["line_total"]) for item in created["items"]] == [
        Decimal("25.63"),
        Decimal("3.00"),
    ]
    assert Decimal(created["total"]) == Decimal("28.63")
    assert manager_client.get(list_url).json() == [created]


@pytest.mark.django_db
def test_inbound_receipt_api_validates_header_fields(
    manager_client, warehouse, part
):
    list_url = reverse("inbound-receipt-list")
    valid_items = _valid_items(part)
    base = {
        "supplier": "Acme",
        "warehouse": warehouse.pk,
        "items": valid_items,
    }
    cases = [
        ({**base, "supplier": ""}, "supplier"),
        ({**base, "supplier": "   "}, "supplier"),
        ({"supplier": "Acme", "items": valid_items}, "warehouse"),
        ({**base, "warehouse": 999999}, "warehouse"),
        ({**base, "date": "bad"}, "date"),
    ]
    for payload, field in cases:
        response = manager_client.post(list_url, payload, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert field in response.json()

    warehouse.is_active = False
    warehouse.save(update_fields=["is_active"])
    inactive = manager_client.post(list_url, base, format="json")
    assert inactive.status_code == status.HTTP_400_BAD_REQUEST
    assert "warehouse" in inactive.json()
    assert InboundReceipt.objects.count() == 0
    assert InboundReceiptItem.objects.count() == 0


@pytest.mark.django_db
def test_inbound_receipt_api_requires_item_rows(manager_client, warehouse, part):
    list_url = reverse("inbound-receipt-list")
    base = {"supplier": "Acme", "warehouse": warehouse.pk}
    for payload in (
        base,
        {**base, "items": []},
        {**base, "items": None},
    ):
        response = manager_client.post(list_url, payload, format="json")
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "items" in _error_keys(response.json())
    assert InboundReceipt.objects.count() == 0


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("row", "field"),
    [
        ({"quantity": "1.000", "unit_price": "10.00"}, "part"),
        ({"part": 999999, "quantity": "1.000", "unit_price": "10.00"}, "part"),
        ({"part": "__PART__", "quantity": "0", "unit_price": "10.00"}, "quantity"),
        ({"part": "__PART__", "quantity": "-1", "unit_price": "10.00"}, "quantity"),
        ({"part": "__PART__", "quantity": "1.2345", "unit_price": "10.00"}, "quantity"),
        ({"part": "__PART__", "quantity": "1", "unit_price": "-0.01"}, "unit_price"),
        ({"part": "__PART__", "quantity": "1", "unit_price": "1.234"}, "unit_price"),
        ({"part": "__PART__", "quantity": "1", "unit_price": "abc"}, "unit_price"),
    ],
)
def test_inbound_receipt_api_validates_item_rows(
    manager_client, warehouse, part, row, field
):
    row = {key: part.pk if value == "__PART__" else value for key, value in row.items()}
    payload = {"supplier": "Acme", "warehouse": warehouse.pk, "items": [row]}
    response = manager_client.post(
        reverse("inbound-receipt-list"), payload, format="json"
    )
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert field in _error_keys(response.json())
    assert InboundReceipt.objects.count() == 0
    assert InboundReceiptItem.objects.count() == 0


@pytest.mark.django_db
def test_inbound_receipt_api_rejects_inactive_part(manager_client, warehouse, part):
    part.is_active = False
    part.save(update_fields=["is_active"])
    payload = {
        "supplier": "Acme",
        "warehouse": warehouse.pk,
        "items": _valid_items(part),
    }
    response = manager_client.post(
        reverse("inbound-receipt-list"), payload, format="json"
    )
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "part" in response.json()
    assert InboundReceipt.objects.count() == 0


@pytest.mark.django_db
def test_inbound_receipt_api_requires_authentication_and_permissions(
    client, warehouse, part
):
    list_url = reverse("inbound-receipt-list")
    assert client.get(list_url).status_code == status.HTTP_401_UNAUTHORIZED

    viewer = User.objects.create_user(
        username="receipt-viewer", password="receipt-viewer-password"
    )
    _grant(viewer, "inventory:view")
    client.force_authenticate(user=viewer)
    assert client.get(list_url).status_code == status.HTTP_200_OK
    payload = {
        "supplier": "Acme",
        "warehouse": warehouse.pk,
        "items": _valid_items(part),
    }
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
