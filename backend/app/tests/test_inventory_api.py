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
def test_part_api_create_list_retrieve_and_update(
    manager_client,
    category,
):
    list_url = reverse("part-list")

    response = manager_client.get(list_url)
    assert response.status_code == status.HTTP_200_OK
    assert response.json() == []

    response = manager_client.post(
        list_url,
        {
            "name": "  VHF Radio  ",
            "sku": "  RAD-001  ",
            "barcode": "  8901234567890  ",
            "category": category.pk,
        },
        format="json",
    )
    assert response.status_code == status.HTTP_201_CREATED
    created = response.json()
    assert created["name"] == "VHF Radio"
    assert created["sku"] == "RAD-001"
    assert created["barcode"] == "8901234567890"
    assert created["primary_uom"] == UnitOfMeasure.PIECES
    assert created["primary_uom_display"] == "Pieces"
    assert created["category"] == category.pk
    assert created["category_name"] == "Avionics"
    assert created["is_active"] is True
    assert created["created_at"]
    assert created["updated_at"]
    part_id = created["id"]

    list_response = manager_client.get(list_url)
    assert list_response.status_code == status.HTTP_200_OK
    assert [item["id"] for item in list_response.json()] == [part_id]

    detail_url = reverse("part-detail", args=[part_id])
    detail_response = manager_client.get(detail_url)
    assert detail_response.status_code == status.HTTP_200_OK
    assert detail_response.json() == created

    patch_response = manager_client.patch(
        detail_url,
        {"name": "  HF Radio  ", "primary_uom": "meters"},
        format="json",
    )
    assert patch_response.status_code == status.HTTP_200_OK
    patched = patch_response.json()
    assert patched["name"] == "HF Radio"
    assert patched["sku"] == "RAD-001"
    assert patched["barcode"] == "8901234567890"
    assert patched["primary_uom"] == UnitOfMeasure.METERS
    assert patched["primary_uom_display"] == "Meters"
    assert patched["category"] == category.pk

    put_response = manager_client.put(
        detail_url,
        {
            "name": "Ground Radio",
            "sku": "RAD-002",
            "barcode": "8901234567891",
            "primary_uom": "kg",
            "category": None,
        },
        format="json",
    )
    assert put_response.status_code == status.HTTP_200_OK
    replaced = put_response.json()
    assert replaced["name"] == "Ground Radio"
    assert replaced["sku"] == "RAD-002"
    assert replaced["barcode"] == "8901234567891"
    assert replaced["primary_uom"] == UnitOfMeasure.KILOGRAMS
    assert replaced["primary_uom_display"] == "Kilograms"
    assert replaced["category"] is None
    assert replaced["category_name"] is None

    stored = Part.objects.get(pk=part_id)
    assert stored.name == "Ground Radio"
    assert stored.sku == "RAD-002"
    assert stored.barcode == "8901234567891"
    assert stored.primary_uom == UnitOfMeasure.KILOGRAMS
    assert stored.category is None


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


@pytest.mark.django_db
def test_part_api_update_rejects_invalid_and_duplicate_values(manager_client):
    first = Part.objects.create(
        name="First",
        sku="FIRST-1",
        barcode="BAR-1",
    )
    Part.objects.create(
        name="Second",
        sku="SECOND-1",
        barcode="BAR-2",
    )
    detail_url = reverse("part-detail", args=[first.pk])

    duplicate_sku = manager_client.patch(
        detail_url,
        {"sku": "second-1"},
        format="json",
    )
    assert duplicate_sku.status_code == status.HTTP_400_BAD_REQUEST
    assert "sku" in duplicate_sku.json()

    invalid_uom = manager_client.patch(
        detail_url,
        {"primary_uom": "lbs"},
        format="json",
    )
    assert invalid_uom.status_code == status.HTTP_400_BAD_REQUEST
    assert "primary_uom" in invalid_uom.json()

    first.refresh_from_db()
    assert first.sku == "FIRST-1"
    assert first.primary_uom == UnitOfMeasure.PIECES

    missing = manager_client.patch(
        reverse("part-detail", args=[999999]),
        {"name": "Updated"},
        format="json",
    )
    assert missing.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.django_db
def test_part_api_lists_all_or_active_only_parts(manager_client):
    beta = Part.objects.create(name="Beta", sku="BETA-1", barcode="BAR-B")
    alpha = Part.objects.create(name="Alpha", sku="ALPHA-1", barcode="BAR-A")
    Part.objects.filter(pk=alpha.pk).update(is_active=False)
    list_url = reverse("part-list")

    all_response = manager_client.get(list_url)
    assert all_response.status_code == status.HTTP_200_OK
    assert [item["id"] for item in all_response.json()] == [alpha.pk, beta.pk]

    active_response = manager_client.get(list_url, {"active_only": "true"})
    assert active_response.status_code == status.HTTP_200_OK
    assert [item["id"] for item in active_response.json()] == [beta.pk]

    invalid_response = manager_client.get(list_url, {"active_only": "maybe"})
    assert invalid_response.status_code == status.HTTP_400_BAD_REQUEST
    assert "active_only" in invalid_response.json()


@pytest.mark.django_db
def test_part_api_requires_authentication_and_permissions(client):
    list_url = reverse("part-list")

    unauthenticated = client.get(list_url)
    assert unauthenticated.status_code == status.HTTP_401_UNAUTHORIZED

    reader = User.objects.create_user(
        username="part-reader",
        password="part-reader-password",
    )
    _grant(reader, "parts:read")
    client.force_authenticate(user=reader)

    assert client.get(list_url).status_code == status.HTTP_200_OK
    denied_create = client.post(
        list_url,
        {"name": "Radio", "sku": "RAD-001", "barcode": "BAR-001"},
        format="json",
    )
    assert denied_create.status_code == status.HTTP_403_FORBIDDEN

    part = Part.objects.create(name="Radio", sku="RAD-002", barcode="BAR-002")
    denied_update = client.patch(
        reverse("part-detail", args=[part.pk]),
        {"name": "Updated"},
        format="json",
    )
    assert denied_update.status_code == status.HTTP_403_FORBIDDEN

    creator = User.objects.create_user(
        username="part-creator",
        password="part-creator-password",
    )
    _grant(creator, "parts:create")
    client.force_authenticate(user=creator)
    assert client.get(list_url).status_code == status.HTTP_403_FORBIDDEN
    created = client.post(
        list_url,
        {"name": "Antenna", "sku": "ANT-001", "barcode": "BAR-ANT"},
        format="json",
    )
    assert created.status_code == status.HTTP_201_CREATED

    updater = User.objects.create_user(
        username="part-updater",
        password="part-updater-password",
    )
    _grant(updater, "parts:update")
    client.force_authenticate(user=updater)
    updated = client.patch(
        reverse("part-detail", args=[created.json()["id"]]),
        {"name": "Updated Antenna"},
        format="json",
    )
    assert updated.status_code == status.HTTP_200_OK
    denied_by_updater = client.post(
        list_url,
        {"name": "Other", "sku": "OTH-001", "barcode": "BAR-OTH"},
        format="json",
    )
    assert denied_by_updater.status_code == status.HTTP_403_FORBIDDEN
