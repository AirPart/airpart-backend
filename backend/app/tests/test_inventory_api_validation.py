import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from app.authz.models import Permission, Role, RolePermission, UserRole
from app.inventory.models import Part, ProductCategory, UnitOfMeasure

User = get_user_model()


def _grant(user, *permission_codes):
    role = Role.objects.create(name=f"ROLE-{user.username}")
    for code in permission_codes:
        permission = Permission.objects.create(code=code, name=code)
        RolePermission.objects.create(role=role, permission=permission)
    UserRole.objects.create(user=user, role=role)


@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def manager(db):
    user = User.objects.create_user(
        username="part-manager",
        password="part-manager-password",
    )
    _grant(user, "parts:read", "parts:create", "parts:update")
    return user


@pytest.fixture
def manager_client(client, manager):
    client.force_authenticate(user=manager)
    return client


@pytest.fixture
def category(db):
    return ProductCategory.objects.create(name="Avionics")


@pytest.mark.django_db
def test_part_api_put_requires_full_update_fields(manager_client):
    part = Part.objects.create(
        name="VHF Radio",
        sku="RAD-001",
        barcode="8901234567890",
    )
    response = manager_client.put(
        reverse("part-detail", args=[part.pk]),
        {"name": "HF Radio"},
        format="json",
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert set(response.json()) == {"sku", "barcode", "primary_uom"}
    part.refresh_from_db()
    assert part.name == "VHF Radio"


@pytest.mark.django_db
def test_part_api_exposes_supported_units(manager_client):
    response = manager_client.get(reverse("part-unit-of-measures"))

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == [
        {"value": value, "label": label}
        for value, label in UnitOfMeasure.choices
    ]


@pytest.mark.django_db
def test_part_api_reports_duplicate_and_invalid_values(
    manager_client,
    category,
):
    list_url = reverse("part-list")
    created = manager_client.post(
        list_url,
        {
            "name": "VHF Radio",
            "sku": "RAD-001",
            "barcode": "8901234567890",
            "category": category.pk,
        },
        format="json",
    )
    assert created.status_code == status.HTTP_201_CREATED

    duplicate_sku = manager_client.post(
        list_url,
        {
            "name": "Second Radio",
            "sku": "rad-001",
            "barcode": "8901234567891",
        },
        format="json",
    )
    assert duplicate_sku.status_code == status.HTTP_400_BAD_REQUEST
    assert duplicate_sku.json()["sku"] == ["A part with this SKU already exists."]

    duplicate_barcode = manager_client.post(
        list_url,
        {
            "name": "Second Radio",
            "sku": "RAD-002",
            "barcode": "8901234567890",
        },
        format="json",
    )
    assert duplicate_barcode.status_code == status.HTTP_400_BAD_REQUEST
    assert duplicate_barcode.json()["barcode"] == [
        "A part with this barcode already exists."
    ]

    invalid_uom = manager_client.post(
        list_url,
        {
            "name": "Cable",
            "sku": "CAB-001",
            "barcode": "BAR-001",
            "primary_uom": "lbs",
        },
        format="json",
    )
    assert invalid_uom.status_code == status.HTTP_400_BAD_REQUEST
    assert "primary_uom" in invalid_uom.json()

    missing_fields = manager_client.post(list_url, {}, format="json")
    assert missing_fields.status_code == status.HTTP_400_BAD_REQUEST
    assert {"name", "sku", "barcode"} <= set(missing_fields.json())

    invalid_category = manager_client.post(
        list_url,
        {
            "name": "Cable",
            "sku": "CAB-001",
            "barcode": "BAR-001",
            "category": 999999,
        },
        format="json",
    )
    assert invalid_category.status_code == status.HTTP_400_BAD_REQUEST
    assert invalid_category.json()["category"] == [
        "The selected category does not exist."
    ]
    assert Part.objects.count() == 1
