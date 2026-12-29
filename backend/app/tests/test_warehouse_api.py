import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from app.authz.models import Permission, Role, RolePermission, UserRole
from app.inventory.models import Warehouse

User = get_user_model()


def _grant(user, *codes):
    role = Role.objects.create(name=f"ROLE-{user.username}")
    for code in codes:
        permission, _ = Permission.objects.get_or_create(
            code=code,
            defaults={"name": code},
        )
        RolePermission.objects.create(role=role, permission=permission)
    UserRole.objects.create(user=user, role=role)


@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def manager(db):
    return User.objects.create_user(
        username="warehouse-manager",
        password="warehouse-manager-password",
    )


@pytest.fixture
def manager_client(client, manager):
    _grant(manager, "inventory:view", "inventory:manage")
    client.force_authenticate(user=manager)
    return client


@pytest.mark.django_db
def test_warehouse_api_lifecycle_and_history(manager_client, manager):
    list_url = reverse("warehouse-list")
    assert manager_client.get(list_url).json() == []

    create_response = manager_client.post(
        list_url,
        {
            "name": "  Main Warehouse  ",
            "address": "  Hangar 1  ",
            "manager": manager.pk,
        },
        format="json",
    )
    assert create_response.status_code == status.HTTP_201_CREATED
    created = create_response.json()
    assert set(created) == {
        "id",
        "name",
        "address",
        "manager",
        "is_active",
        "created_at",
        "updated_at",
    }
    assert created["name"] == "Main Warehouse"
    assert created["address"] == "Hangar 1"
    assert created["manager"] == manager.pk
    assert created["is_active"] is True
    assert created["created_at"]
    assert created["updated_at"]
    warehouse_id = created["id"]

    detail_url = reverse("warehouse-detail", args=[warehouse_id])
    assert manager_client.get(detail_url).json() == created
    assert manager_client.get(list_url).json() == [created]

    updated = manager_client.patch(
        detail_url,
        {"name": "Updated Warehouse"},
        format="json",
    )
    assert updated.status_code == status.HTTP_200_OK
    assert updated.json()["name"] == "Updated Warehouse"
    assert updated.json()["address"] == "Hangar 1"

    replacement = manager_client.put(
        detail_url,
        {"name": "Replaced", "address": "Hangar 2", "manager": manager.pk},
        format="json",
    )
    assert replacement.status_code == status.HTTP_200_OK
    assert replacement.json()["name"] == "Replaced"
    assert replacement.json()["address"] == "Hangar 2"

    second = Warehouse.objects.create(
        name="Second",
        address="Depot",
        manager=manager,
    )
    deactivate_url = reverse("warehouse-deactivate", args=[warehouse_id])
    deactivate_response = manager_client.post(deactivate_url)
    assert deactivate_response.status_code == status.HTTP_200_OK
    inactive = deactivate_response.json()
    assert inactive["is_active"] is False
    assert inactive["manager"] == manager.pk
    assert inactive["created_at"] == created["created_at"]

    stored = Warehouse.objects.get(pk=warehouse_id)
    assert stored.is_active is False
    assert stored.manager_id == manager.pk
    assert manager_client.get(detail_url).json()["is_active"] is False
    assert [item["id"] for item in manager_client.get(list_url).json()] == [
        warehouse_id,
        second.pk,
    ]
    active_response = manager_client.get(list_url, {"active_only": "true"})
    assert [item["id"] for item in active_response.json()] == [second.pk]
    invalid_filter = manager_client.get(list_url, {"active_only": "maybe"})
    assert invalid_filter.status_code == status.HTTP_400_BAD_REQUEST
    assert "active_only" in invalid_filter.json()

    blocked_update = manager_client.patch(
        detail_url,
        {"name": "Deactivated"},
        format="json",
    )
    assert blocked_update.status_code == status.HTTP_400_BAD_REQUEST
    assert "warehouse" in blocked_update.json()


@pytest.mark.django_db
def test_warehouse_api_validation_and_inactive_manager(manager_client, manager):
    inactive = User.objects.create_user(
        username="inactive-manager",
        password="inactive-manager-password",
        is_active=False,
    )
    warehouse = Warehouse.objects.create(
        name="Main",
        address="Depot",
        manager=manager,
    )
    list_url = reverse("warehouse-list")
    detail_url = reverse("warehouse-detail", args=[warehouse.pk])

    invalid = manager_client.post(
        list_url,
        {"name": "  ", "address": "", "manager": manager.pk},
        format="json",
    )
    assert invalid.status_code == status.HTTP_400_BAD_REQUEST
    assert "name" in invalid.json()
    assert "address" in invalid.json()

    missing_manager = manager_client.post(
        list_url,
        {"name": "New", "address": "Depot"},
        format="json",
    )
    assert missing_manager.status_code == status.HTTP_400_BAD_REQUEST
    assert "manager" in missing_manager.json()

    inactive_create = manager_client.post(
        list_url,
        {"name": "New", "address": "Depot", "manager": inactive.pk},
        format="json",
    )
    assert inactive_create.status_code == status.HTTP_400_BAD_REQUEST
    assert "manager" in inactive_create.json()
    assert Warehouse.objects.count() == 1

    inactive_update = manager_client.patch(
        detail_url,
        {"manager": inactive.pk},
        format="json",
    )
    assert inactive_update.status_code == status.HTTP_400_BAD_REQUEST
    assert "manager" in inactive_update.json()
    warehouse.refresh_from_db()
    assert warehouse.manager_id == manager.pk

    missing_put = manager_client.put(
        detail_url,
        {"name": "Only"},
        format="json",
    )
    assert missing_put.status_code == status.HTTP_400_BAD_REQUEST
    assert {"address", "manager"} <= set(missing_put.json())

    invalid_address = manager_client.patch(
        detail_url,
        {"address": "   "},
        format="json",
    )
    assert invalid_address.status_code == status.HTTP_400_BAD_REQUEST
    assert "address" in invalid_address.json()

    missing_url = reverse("warehouse-detail", args=[999999])
    assert manager_client.get(missing_url).status_code == status.HTTP_404_NOT_FOUND
    missing_update = manager_client.patch(
        missing_url,
        {"name": "Missing"},
        format="json",
    )
    assert missing_update.status_code == status.HTTP_404_NOT_FOUND
    missing_deactivate = manager_client.post(
        reverse("warehouse-deactivate", args=[999999])
    )
    assert missing_deactivate.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.django_db
def test_warehouse_api_requires_authentication_and_permissions(client, manager):
    list_url = reverse("warehouse-list")
    assert client.get(list_url).status_code == status.HTTP_401_UNAUTHORIZED

    warehouse = Warehouse.objects.create(
        name="Main",
        address="Depot",
        manager=manager,
    )
    detail_url = reverse("warehouse-detail", args=[warehouse.pk])
    deactivate_url = reverse("warehouse-deactivate", args=[warehouse.pk])

    viewer = User.objects.create_user(
        username="warehouse-viewer",
        password="warehouse-viewer-password",
    )
    _grant(viewer, "inventory:view")
    client.force_authenticate(user=viewer)
    assert client.get(list_url).status_code == status.HTTP_200_OK
    assert client.get(detail_url).status_code == status.HTTP_200_OK
    denied_create = client.post(
        list_url,
        {"name": "New", "address": "Depot", "manager": manager.pk},
        format="json",
    )
    assert denied_create.status_code == status.HTTP_403_FORBIDDEN
    denied_update = client.patch(
        detail_url,
        {"name": "Updated"},
        format="json",
    )
    assert denied_update.status_code == status.HTTP_403_FORBIDDEN
    assert client.post(deactivate_url).status_code == status.HTTP_403_FORBIDDEN

    curator = User.objects.create_user(
        username="warehouse-curator",
        password="warehouse-curator-password",
    )
    _grant(curator, "inventory:manage")
    client.force_authenticate(user=curator)
    assert client.get(list_url).status_code == status.HTTP_403_FORBIDDEN
    assert client.get(detail_url).status_code == status.HTTP_403_FORBIDDEN
    created = client.post(
        list_url,
        {"name": "Managed", "address": "Depot", "manager": manager.pk},
        format="json",
    )
    assert created.status_code == status.HTTP_201_CREATED
    created_id = created.json()["id"]
    updated = client.patch(
        reverse("warehouse-detail", args=[created_id]),
        {"name": "Managed Updated"},
        format="json",
    )
    assert updated.status_code == status.HTTP_200_OK
    deactivated = client.post(
        reverse("warehouse-deactivate", args=[created_id])
    )
    assert deactivated.status_code == status.HTTP_200_OK
