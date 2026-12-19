"""Signal receivers for invalidating authz cache on permission/role changes."""

from app.authz.models import RolePermission, UserRole
from app.authz.services.enforcement import PermissionEnforcementService
from django.db import transaction
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

_service = PermissionEnforcementService()


@receiver([post_save, post_delete], sender=UserRole)
def invalidate_user_role_cache(sender, instance: UserRole, **kwargs) -> None:
    """Invalidate permissions cache when a user's role assignment changes."""
    if instance.user_id:
        _service.invalidate_user_cache(instance.user_id)


@receiver([post_save, post_delete], sender=RolePermission)
def invalidate_role_permission_cache(
    sender, instance: RolePermission, **kwargs
) -> None:
    """Invalidate permissions cache for all users assigned to the affected role."""
    if instance.role_id:
        user_ids = (
            UserRole.objects.filter(
                role_id=instance.role_id,
                deleted_at__isnull=True,
            )
            .values_list("user_id", flat=True)
            .distinct()
        )
        for user_id in user_ids:
            _service.invalidate_user_cache(user_id)


@receiver([post_save, post_delete], sender=UserRole)
def regenerate_policy_on_user_role_change(sender, instance: UserRole, **kwargs) -> None:
    """
    Regenerate Casbin policy when user role assignments change.

    Uses transaction.on_commit() to ensure policy is regenerated only after
    the database transaction successfully completes, preventing inconsistencies.
    """
    from app.authz.services.policy_sync import PolicySyncService

    def on_commit_callback():
        PolicySyncService.regenerate_policy()

    transaction.on_commit(on_commit_callback)


@receiver([post_save, post_delete], sender=RolePermission)
def regenerate_policy_on_role_permission_change(
    sender, instance: RolePermission, **kwargs
) -> None:
    """
    Regenerate Casbin policy when role permissions change.

    Uses transaction.on_commit() to ensure policy is regenerated only after
    the database transaction successfully completes, preventing inconsistencies.
    """
    from app.authz.services.policy_sync import PolicySyncService

    def on_commit_callback():
        PolicySyncService.regenerate_policy()

    transaction.on_commit(on_commit_callback)
