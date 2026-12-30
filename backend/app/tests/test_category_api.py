import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from app.authz.models import Permission, Role, RolePermission, UserRole
from app.inventory.models import ProductCategory
from app.inventory.services import CategoryHierarchyService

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


def _create(client, name, parent=None):
    payload = {"name": name}
    if parent is not None:
        payload["parent"] = parent
    response = client.post(reverse("category-list"), payload, format="json")
    assert response.status_code == status.HTTP_201_CREATED
    return response.json()


@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def manager(db):
    return User.objects.create_user(
        username="category-manager",
        password="category-manager-password",
    )


@pytest.fixture
def manager_client(client, manager):
    _grant(manager, "inventory:view", "inventory:manage")
    client.force_authenticate(user=manager)
    return client


@pytest.mark.django_db
def test_category_api_tree_lifecycle_reparent_and_deactivate(manager_client):
    list_url = reverse("category-list")
    assert manager_client.get(list_url).json() == []

    root = _create(manager_client, "  Avionics  ")
    assert set(root) == {
        "id",
        "name",
        "parent",
        "is_active",
        "created_at",
        "updated_at",
        "children",
    }
    assert root["name"] == "Avionics"
    assert root["parent"] is None
    assert root["is_active"] is True
    assert root["children"] == []
    assert root["created_at"]
    assert root["updated_at"]

    radios = _create(manager_client, "Radios", root["id"])
    vhf = _create(manager_client, "VHF", radios["id"])
    gps = _create(manager_client, "GPS", root["id"])
    mechanical = _create(manager_client, "Mechanical")

    tree = manager_client.get(list_url).json()
    assert [node["id"] for node in tree] == [root["id"], mechanical["id"]]
    assert [node["id"] for node in tree[0]["children"]] == [
        gps["id"],
        radios["id"],
    ]
    assert [node["id"] for node in tree[0]["children"][1]["children"]] == [
        vhf["id"]
    ]
    assert tree[0]["children"][1]["parent"] == root["id"]
    assert tree[0]["children"][1]["children"][0]["parent"] == radios["id"]

    detail_url = reverse("category-detail", args=[radios["id"]])
    detail = manager_client.get(detail_url).json()
    assert detail["name"] == "Radios"
    assert detail["parent"] == root["id"]
    assert [node["id"] for node in detail["children"]] == [vhf["id"]]

    updated = manager_client.patch(
        detail_url,
        {"name": "Communications", "parent": mechanical["id"]},
        format="json",
    )
    assert updated.status_code == status.HTTP_200_OK
    assert updated.json()["name"] == "Communications"
    assert updated.json()["parent"] == mechanical["id"]
    assert [node["id"] for node in updated.json()["children"]] == [vhf["id"]]

    tree = manager_client.get(list_url).json()
    assert [node["id"] for node in tree[0]["children"]] == [gps["id"]]
    assert [node["id"] for node in tree[1]["children"]] == [radios["id"]]
    assert [node["id"] for node in tree[1]["children"][0]["children"]] == [
        vhf["id"]
    ]

    cycle = manager_client.patch(
        reverse("category-detail", args=[mechanical["id"]]),
        {"parent": vhf["id"]},
        format="json",
    )
    assert cycle.status_code == status.HTTP_400_BAD_REQUEST
    assert "parent" in cycle.json()
    mechanical_row = ProductCategory.objects.get(pk=mechanical["id"])
    assert mechanical_row.parent_id is None

    duplicate = manager_client.post(
        list_url,
        {"name": "GPS", "parent": root["id"]},
        format="json",
    )
    assert duplicate.status_code == status.HTTP_400_BAD_REQUEST
    assert "name" in duplicate.json()

    deactivate_url = reverse("category-deactivate", args=[radios["id"]])
    deactivated = manager_client.post(deactivate_url)
    assert deactivated.status_code == status.HTTP_200_OK
    assert deactivated.json()["is_active"] is False
    assert [node["id"] for node in deactivated.json()["children"]] == [
        vhf["id"]
    ]
    assert ProductCategory.objects.count() == 5

    detail = manager_client.get(detail_url).json()
    assert detail["is_active"] is False
    assert [node["id"] for node in detail["children"]] == [vhf["id"]]
    tree = manager_client.get(list_url).json()
    moved_node = tree[1]["children"][0]
    assert moved_node["id"] == radios["id"]
    assert moved_node["is_active"] is False
    assert moved_node["children"][0]["is_active"] is True

    active_tree = manager_client.get(list_url, {"active_only": "true"}).json()
    assert [node["id"] for node in active_tree] == [
        root["id"],
        mechanical["id"],
    ]
    assert [node["id"] for node in active_tree[0]["children"]] == [gps["id"]]
    assert active_tree[1]["children"] == []
    invalid_filter = manager_client.get(list_url, {"active_only": "maybe"})
    assert invalid_filter.status_code == status.HTTP_400_BAD_REQUEST
    assert "active_only" in invalid_filter.json()


@pytest.mark.django_db
def test_category_api_validation_and_missing_resources(manager_client):
    list_url = reverse("category-list")
    blank = manager_client.post(list_url, {"name": "  "}, format="json")
    assert blank.status_code == status.HTTP_400_BAD_REQUEST
    assert "name" in blank.json()

    missing_parent = manager_client.post(
        list_url,
        {"name": "Orphan", "parent": 999999},
        format="json",
    )
    assert missing_parent.status_code == status.HTTP_400_BAD_REQUEST
    assert "parent" in missing_parent.json()

    category = _create(manager_client, "Avionics")
    detail_url = reverse("category-detail", args=[category["id"]])
    missing_put = manager_client.put(detail_url, {}, format="json")
    assert missing_put.status_code == status.HTTP_400_BAD_REQUEST
    assert "name" in missing_put.json()

    updated = manager_client.put(
        detail_url,
        {"name": "Updated", "parent": None},
        format="json",
    )
    assert updated.status_code == status.HTTP_200_OK
    assert updated.json()["name"] == "Updated"
    assert updated.json()["parent"] is None

    blank_patch = manager_client.patch(detail_url, {"name": ""}, format="json")
    assert blank_patch.status_code == status.HTTP_400_BAD_REQUEST
    assert "name" in blank_patch.json()

    missing_url = reverse("category-detail", args=[999999])
    assert manager_client.get(missing_url).status_code == status.HTTP_404_NOT_FOUND
    assert (
        manager_client.patch(
            missing_url,
            {"name": "Missing"},
            format="json",
        ).status_code
        == status.HTTP_404_NOT_FOUND
    )
    assert (
        manager_client.post(
            reverse("category-deactivate", args=[999999])
        ).status_code
        == status.HTTP_404_NOT_FOUND
    )


@pytest.mark.django_db
def test_category_api_requires_authentication_and_permissions(client):
    list_url = reverse("category-list")
    assert client.get(list_url).status_code == status.HTTP_401_UNAUTHORIZED
    assert (
        client.post(list_url, {"name": "Denied"}, format="json").status_code
        == status.HTTP_401_UNAUTHORIZED
    )

    root = CategoryHierarchyService.create_category(name="Avionics")
    child = CategoryHierarchyService.create_category(name="Radios", parent=root)
    detail_url = reverse("category-detail", args=[child.pk])
    deactivate_url = reverse("category-deactivate", args=[child.pk])

    viewer = User.objects.create_user(
        username="category-viewer",
        password="category-viewer-password",
    )
    _grant(viewer, "inventory:view")
    client.force_authenticate(user=viewer)
    assert client.get(list_url).status_code == status.HTTP_200_OK
    assert client.get(detail_url).status_code == status.HTTP_200_OK
    denied_payload = {"name": "Denied", "parent": root.pk}
    assert client.post(list_url, denied_payload, format="json").status_code == 403
    assert client.patch(detail_url, {"name": "Denied"}, format="json").status_code == 403
    assert client.put(
        detail_url,
        {"name": "Denied", "parent": None},
        format="json",
    ).status_code == 403
    assert client.post(deactivate_url).status_code == status.HTTP_403_FORBIDDEN

    curator = User.objects.create_user(
        username="category-curator",
        password="category-curator-password",
    )
    _grant(curator, "inventory:manage")
    client.force_authenticate(user=curator)
    assert client.get(list_url).status_code == status.HTTP_403_FORBIDDEN
    assert client.get(detail_url).status_code == status.HTTP_403_FORBIDDEN
    created = client.post(list_url, {"name": "Managed"}, format="json")
    assert created.status_code == status.HTTP_201_CREATED
    created_id = created.json()["id"]
    created_url = reverse("category-detail", args=[created_id])
    assert client.patch(
        created_url,
        {"name": "Managed Updated"},
        format="json",
    ).status_code == status.HTTP_200_OK
    assert client.post(
        reverse("category-deactivate", args=[created_id])
    ).status_code == status.HTTP_200_OK
