from collections.abc import Callable
from functools import wraps
from typing import Any

from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView

from .enforcer import is_allowed
from .services.enforcement import PermissionEnforcementService

_service = PermissionEnforcementService()


class CasbinPermission(BasePermission):
    """DRF permission backed by Casbin (legacy PoC, maintained for compatibility)."""

    def has_permission(self, request: Request, view: APIView) -> bool:
        obj = getattr(view, "casbin_obj", None)
        if obj is None:
            return True

        act = getattr(view, "casbin_act", None) or request.method.lower()
        return is_allowed(request.user, obj, act)


class HasPermissionCode(BasePermission):
    """DRF permission class evaluating required permission codes against the database."""

    message = "You do not have permission to perform this action."

    def has_permission(self, request: Request, view: APIView) -> bool:
        required_permission = getattr(view, "required_permission", None)
        if not required_permission:
            return True

        user = getattr(request, "user", None)
        if user is None or not user.is_authenticated:
            return False

        return _service.has_permission(user, required_permission)


def require_permission(permission_code: str) -> Callable:
    """Decorator for DRF API views or method actions to enforce a permission code."""

    def decorator(view_func: Callable) -> Callable:
        @wraps(view_func)
        def wrapper(self, request: Request, *args: Any, **kwargs: Any) -> Any:
            user = getattr(request, "user", None)
            if (
                user is None
                or not user.is_authenticated
                or not _service.has_permission(user, permission_code)
            ):
                raise PermissionDenied(
                    "You do not have permission to perform this action."
                )
            return view_func(self, request, *args, **kwargs)

        # Store metadata on the function for documentation/introspection
        wrapper.required_permission = permission_code
        return wrapper

    return decorator
