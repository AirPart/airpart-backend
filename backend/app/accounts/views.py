import os

from app.accounts.models import AuthAuditLog
from app.accounts.serializers import (
    AuditedTokenObtainPairSerializer,
    ChangePasswordSerializer,
)
from app.accounts.services.audit import record_auth_event
from app.authz.permissions import CasbinPermission
from app.authz.services.enforcement import PermissionEnforcementService
from django.conf import settings
from django.db import transaction
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

REFRESH_COOKIE_NAME = "refresh_token"
REFRESH_COOKIE_PATH = "/api/auth/"


def _refresh_cookie_secure() -> bool:
    configured = os.environ.get("REFRESH_COOKIE_SECURE")
    if configured is not None:
        return configured.strip().lower() in {"1", "true", "yes", "on"}
    return not settings.DEBUG


def _refresh_cookie_max_age() -> int:
    return int(settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds())


def _set_refresh_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        REFRESH_COOKIE_NAME,
        token,
        max_age=_refresh_cookie_max_age(),
        path=REFRESH_COOKIE_PATH,
        secure=_refresh_cookie_secure(),
        httponly=True,
        samesite="Lax",
    )


def _clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(
        REFRESH_COOKIE_NAME,
        path=REFRESH_COOKIE_PATH,
        samesite="Lax",
    )


class LoginView(TokenObtainPairView):
    """POST /api/auth/login -> {"access": ...} plus HttpOnly refresh cookie."""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"
    serializer_class = AuditedTokenObtainPairSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        refresh_token = data.pop("refresh", None)
        response = Response(data, status=status.HTTP_200_OK)
        if refresh_token:
            _set_refresh_cookie(response, refresh_token)
        return response


class RefreshView(TokenRefreshView):
    """POST rotates refresh cookie; DELETE clears the session."""

    def post(self, request, *args, **kwargs):
        data = (
            request.data.copy()
            if hasattr(request.data, "copy")
            else dict(request.data)
        )
        cookie_token = request.COOKIES.get(REFRESH_COOKIE_NAME)
        if cookie_token:
            data["refresh"] = cookie_token

        serializer = self.get_serializer(data=data)
        try:
            serializer.is_valid(raise_exception=True)
        except TokenError as exc:
            raise InvalidToken(exc.args[0]) from exc
        validated_data = dict(serializer.validated_data)
        refresh_token = validated_data.pop("refresh", None)
        response = Response(
            {"access": validated_data["access"]},
            status=status.HTTP_200_OK,
        )
        if refresh_token:
            _set_refresh_cookie(response, refresh_token)
        return response

    def delete(self, request, *args, **kwargs):
        refresh_token = request.COOKIES.get(REFRESH_COOKIE_NAME)
        if refresh_token:
            try:
                RefreshToken(refresh_token).blacklist()
            except TokenError:
                pass

        response = Response(status=status.HTTP_204_NO_CONTENT)
        _clear_refresh_cookie(response)
        return response


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def me(request):
    """GET /api/me -> the current user."""
    user = request.user
    permissions = sorted(
        PermissionEnforcementService().get_user_permissions(user)
    )
    return Response(
        {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "role": user.role,
            "permissions": permissions,
            "domain": user.domain,
            "is_superuser": user.is_superuser,
        }
    )


class InvoiceListView(APIView):
    """GET /api/invoices -> invoices visible in the user's domain.

    The payload is a stub; the point of the endpoint is that access is decided
    by Casbin policy, not by view code.
    """

    permission_classes = [IsAuthenticated, CasbinPermission]
    casbin_obj = "invoice"
    casbin_act = "read"

    def get(self, request):
        return Response(
            {
                "domain": request.user.domain,
                "invoices": [],
            }
        )


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        serializer = ChangePasswordSerializer(
            data=request.data,
            context={"request": request},
        )

        if not serializer.is_valid():
            self._record_failed_attempt(request, serializer)
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = request.user
        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password"])

        transaction.on_commit(
            lambda: record_auth_event(
                request=request,
                event_type=AuthAuditLog.EventType.PASSWORD_CHANGED,
                user=user,
                source="api",
            )
        )

        return Response(status=status.HTTP_204_NO_CONTENT)

    @staticmethod
    def _record_failed_attempt(request, serializer):
        errors = serializer.errors
        provided_fields = request.data.keys()

        if not {"old_password", "new_password"}.issubset(provided_fields):
            return

        if "old_password" in errors:
            reason = "wrong_old_password"
        elif "new_password" in errors:
            reason = "invalid_new_password"
        else:
            return

        record_auth_event(
            request=request,
            event_type="password_change_failed",
            username=request.user.username,
            reason=reason,
        )
