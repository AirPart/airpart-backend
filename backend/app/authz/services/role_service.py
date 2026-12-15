from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from app.authz.models import Role, UserRole
from app.accounts.services import record_auth_event
from app.accounts.models import AuthAuditLog

User = get_user_model()


class RoleAssignmentService:
    """Service responsible for assigning roles to users and recording audit logs."""

    @staticmethod
    def assign_role_to_user(target_user_id: str, role_name: str, assigned_by) -> UserRole:
        """
        Assigns a role to a user securely, prevents duplicates using get_or_create,
        and records an auth audit log using the role name.
        """
        # 1. Fetch target user
        try:
            target_user = User.objects.get(pk=target_user_id)
        except User.DoesNotExist:
            raise ValidationError(f"User with id {target_user_id} does not exist.")

        # 2. Fetch role by name
        try:
            role = Role.objects.get(name=role_name)
        except Role.DoesNotExist:
            raise ValidationError(f"Role with name '{role_name}' does not exist.")

        # 3. Assign role with duplicate handling (get_or_create)
        user_role, created = UserRole.objects.get_or_create(
            user=target_user,
            role=role
        )

        # 4. Record audit log using correct event_type signature
        event_type = getattr(AuthAuditLog.EventType, "ROLE_ASSIGNED", AuthAuditLog.EventType.LOGIN_SUCCESS) # بسته به مقادیر موجود در AuthAuditLog.EventType
        
        record_auth_event(
            event_type=event_type,
            user=assigned_by,
            metadata={
                "target_user_id": str(target_user.id),
                "target_username": getattr(target_user, "username", str(target_user)),
                "role_name": role.name,
                "assigned_by_id": str(getattr(assigned_by, "id", "system")),
                "created": created,
            }
        )

        return user_role
