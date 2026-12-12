"""Database-backed authorization service."""

from app.authz.models import Permission, RolePermission, UserRole
from django.core.cache import cache


class PermissionEnforcementService:
    """Resolve and evaluate permissions for an authenticated user with caching."""

    CACHE_TIMEOUT = 300
    CACHE_KEY_PREFIX = "authz:user_perms:"

    def _get_cache_key(self, user_id) -> str:
        return f"{self.CACHE_KEY_PREFIX}{user_id}"

    def get_user_permissions(self, user) -> set[str]:
        """Resolve all granted permission codes for the active user, utilizing cache."""
        if (
            not user
            or not user.is_authenticated
            or not getattr(user, "is_active", False)
        ):
            return set()

        cache_key = self._get_cache_key(user.id)
        cached_permissions = cache.get(cache_key)
        if cached_permissions is not None:
            return cached_permissions

        # If user is a superuser, grant all active permissions defined in the system
        if getattr(user, "is_superuser", False):
            permissions = set(
                Permission.objects.filter(
                    deleted_at__isnull=True
                ).values_list("code", flat=True)
            )
        else:
            # Filter out soft-deleted records (deleted_at__isnull=True)
            active_role_ids = UserRole.objects.filter(
                user=user,
                deleted_at__isnull=True,
                role__deleted_at__isnull=True,
            ).values_list("role_id", flat=True)

            permissions = set(
                RolePermission.objects.filter(
                    role_id__in=active_role_ids,
                    deleted_at__isnull=True,
                    permission__deleted_at__isnull=True,
                ).values_list("permission__code", flat=True)
            )

        cache.set(cache_key, permissions, timeout=self.CACHE_TIMEOUT)
        return permissions


    def has_permission(self, user, permission_code: str) -> bool:
        """Return whether ``user`` has the requested permission code."""
        if (
            not user
            or not user.is_authenticated
            or not getattr(user, "is_active", False)
        ):
            return False

        if getattr(user, "is_superuser", False):
            return True

        user_permissions = self.get_user_permissions(user)
        return permission_code in user_permissions

    def invalidate_user_cache(self, user_id) -> None:
        """Invalidate cached permissions for a specific user."""
        cache.delete(self._get_cache_key(user_id))
