"""Tests for permission enforcement service, signals, cache, and DRF guards."""

import pytest
from app.accounts.models import User
from app.authz.models import Permission, Role, RolePermission, UserRole
from app.authz.permissions import HasPermissionCode, require_permission
from app.authz.services.enforcement import PermissionEnforcementService
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory, force_authenticate
from rest_framework.views import APIView


class DummyCodeView(APIView):
    permission_classes = [IsAuthenticated, HasPermissionCode]
    required_permission = "parts:view"

    def get(self, request):
        return Response({"status": "allowed"})


class DummyDecoratorView(APIView):
    permission_classes = [IsAuthenticated]

    @require_permission("parts:create")
    def post(self, request):
        return Response({"status": "created"}, status=status.HTTP_201_CREATED)


@pytest.fixture
def authz_setup(db):
    user = User.objects.create_user(
        username="guard_user",
        email="guard@airpart.local",
        password="secretpassword123",
    )
    role = Role.objects.create(name="MECHANIC")
    perm_view = Permission.objects.create(code="parts:view", name="View Parts")
    perm_create = Permission.objects.create(code="parts:create", name="Create Parts")

    return {
        "user": user,
        "role": role,
        "perm_view": perm_view,
        "perm_create": perm_create,
        "service": PermissionEnforcementService(),
    }


@pytest.mark.django_db
def test_enforcement_service_resolution_and_cache(authz_setup):
    service = authz_setup["service"]
    user = authz_setup["user"]
    role = authz_setup["role"]
    perm_view = authz_setup["perm_view"]

    # Initial check (no role assigned)
    assert service.has_permission(user, "parts:view") is False

    # Assign role and permission
    RolePermission.objects.create(role=role, permission=perm_view)
    user_role = UserRole.objects.create(user=user, role=role)

    # Cache should be invalidated by signal, now returns True
    assert service.has_permission(user, "parts:view") is True

    # Soft-delete assignment
    user_role.soft_delete()
    assert service.has_permission(user, "parts:view") is False


@pytest.mark.django_db
def test_superuser_always_has_permission(authz_setup):
    service = authz_setup["service"]
    superuser = User.objects.create_superuser(
        username="super_mechanic",
        email="super@airpart.local",
        password="secretpassword123",
    )
    assert service.has_permission(superuser, "non_existent:action") is True


@pytest.mark.django_db
def test_has_permission_code_guard_blocks_and_allows(authz_setup):
    factory = APIRequestFactory()
    user = authz_setup["user"]
    view = DummyCodeView.as_view()

    # 1. Authenticated user without permission -> 403 Forbidden
    request = factory.get("/dummy/")
    force_authenticate(request, user=user)
    response = view(request)
    assert response.status_code == status.HTTP_403_FORBIDDEN

    # 2. Grant permission
    RolePermission.objects.create(
        role=authz_setup["role"], permission=authz_setup["perm_view"]
    )
    UserRole.objects.create(user=user, role=authz_setup["role"])

    # 3. Authenticated user with permission -> 200 OK
    request = factory.get("/dummy/")
    force_authenticate(request, user=user)
    response = view(request)
    assert response.status_code == status.HTTP_200_OK
    assert response.data == {"status": "allowed"}


@pytest.mark.django_db
def test_require_permission_decorator_blocks_and_allows(authz_setup):
    factory = APIRequestFactory()
    user = authz_setup["user"]
    view = DummyDecoratorView.as_view()

    # 1. Authenticated user without permission -> 403 Forbidden
    request = factory.post("/dummy/")
    force_authenticate(request, user=user)
    response = view(request)
    assert response.status_code == status.HTTP_403_FORBIDDEN

    # 2. Grant permission
    RolePermission.objects.create(
        role=authz_setup["role"], permission=authz_setup["perm_create"]
    )
    UserRole.objects.create(user=user, role=authz_setup["role"])

    # 3. Authenticated user with permission -> 201 Created
    request = factory.post("/dummy/")
    force_authenticate(request, user=user)
    response = view(request)
    assert response.status_code == status.HTTP_201_CREATED
    assert response.data == {"status": "created"}

@pytest.mark.django_db
def test_superuser_gets_all_active_permission_codes(authz_setup):
    inactive_permission = Permission.objects.create(
        code="parts:deleted",
        name="Deleted Permission",
    )
    inactive_permission.soft_delete()

    superuser = User.objects.create_superuser(
        username="super_mechanic",
        email="super@airpart.local",
        password="secretpassword123",
    )

    assert authz_setup["service"].get_user_permissions(superuser) == {
        "parts:view",
        "parts:create",
    }