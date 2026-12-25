from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError

from app.accounts.models import AuthAuditLog
from app.accounts.services import record_auth_event
from app.authz.models import Role, UserRole

User = get_user_model()


class RoleAssignmentService:
    """Service responsible for assigning roles to users and recording audit logs."""

    @staticmethod
    def assign_role_to_user(
        target_user_id: str,
        role_name: str,
        assigned_by,
        request=None,
    ) -> UserRole:
        """Assign a role to a user, recording a ``role_assigned`` audit event.

        Duplicate assignments are idempotent: the existing ``UserRole`` row is
        returned and no additional audit event is written.
        """
        try:
            target_user = User.objects.get(pk=target_user_id)
        except User.DoesNotExist as exc:
            raise ValidationError(
                f"User with id {target_user_id} does not exist."
            ) from exc

        try:
            role = Role.objects.get(name=role_name)
        except Role.DoesNotExist as exc:
            raise ValidationError(
                f"Role with name '{role_name}' does not exist."
            ) from exc

        user_role, created = UserRole.objects.get_or_create(
            user=target_user,
            role=role,
        )

        if created:
            record_auth_event(
                AuthAuditLog.EventType.ROLE_ASSIGNED,
                request=request,
                user=target_user,
                metadata={
                    "role": role.name,
                    "assigned_by": assigned_by.username,
                },
            )

        return user_role
