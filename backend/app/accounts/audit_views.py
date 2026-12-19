"""Read-only DRF endpoint for viewing the authentication audit log."""

from datetime import datetime, time

from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime
from rest_framework.exceptions import ValidationError
from rest_framework.generics import ListAPIView
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import BasePermission, IsAuthenticated

from app.accounts.models import AuthAuditLog
from app.accounts.serializers import AuthAuditLogSerializer
from app.authz.constants import PermissionCode
from app.authz.services.enforcement import PermissionEnforcementService

EVENT_TYPES = {choice.value for choice in AuthAuditLog.EventType}


class CanViewAuthAuditLog(BasePermission):
    """Allow staff users or holders of the ``audit:view`` permission."""

    message = "You do not have permission to view authentication audit logs."

    def has_permission(self, request, view) -> bool:
        user = getattr(request, "user", None)
        if user is None or not user.is_authenticated:
            return False
        if user.is_staff:
            return True
        return PermissionEnforcementService().has_permission(
            user, PermissionCode.AUDIT_VIEW
        )


class AuthAuditLogPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100


def _parse_moment(value: str, *, end_of_day: bool = False) -> datetime:
    parsed_datetime = parse_datetime(value)
    if parsed_datetime is not None:
        if timezone.is_naive(parsed_datetime):
            return timezone.make_aware(parsed_datetime)
        return parsed_datetime

    parsed_date = parse_date(value)
    if parsed_date is None:
        raise ValidationError(
            {"detail": f"Invalid date or datetime value: '{value}'."}
        )

    combined = datetime.combine(parsed_date, time.max if end_of_day else time.min)
    return timezone.make_aware(combined)


def _filter_audit_logs(queryset, params):
    event_type = params.get("event_type")
    if event_type:
        if event_type not in EVENT_TYPES:
            choices = ", ".join(sorted(EVENT_TYPES))
            raise ValidationError(
                {"event_type": f"Invalid event_type. Expected one of: {choices}."}
            )
        queryset = queryset.filter(event_type=event_type)

    user = params.get("user") or params.get("user_id")
    if user:
        if user.isdigit():
            queryset = queryset.filter(user_id=int(user))
        else:
            queryset = queryset.filter(user__username=user)

    date_from = (
        params.get("date_from")
        or params.get("start_date")
        or params.get("from")
    )
    date_to = (
        params.get("date_to")
        or params.get("end_date")
        or params.get("to")
    )

    if date_from:
        queryset = queryset.filter(timestamp__gte=_parse_moment(date_from))
    if date_to:
        queryset = queryset.filter(
            timestamp__lte=_parse_moment(date_to, end_of_day=True)
        )

    return queryset


class AuthAuditLogListView(ListAPIView):
    """GET /api/auth/audit-logs -> paginated, read-only audit records.

    Access requires staff status or the ``audit:view`` permission.
    Supported filters: event_type, user (id or username), date_from/date_to
    (aliases: start_date/end_date, from/to).
    """

    permission_classes = [IsAuthenticated, CanViewAuthAuditLog]
    serializer_class = AuthAuditLogSerializer
    pagination_class = AuthAuditLogPagination
    http_method_names = ["get", "head", "options"]

    def get_queryset(self):
        queryset = (
            AuthAuditLog.objects.select_related("user")
            .order_by("-timestamp", "-id")
        )
        return _filter_audit_logs(queryset, self.request.query_params)
