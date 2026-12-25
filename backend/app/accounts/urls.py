from django.urls import path

from . import audit_views, views

urlpatterns = [
    path("health/", views.HealthCheckView.as_view(), name="health"),
    path("auth/login", views.LoginView.as_view(), name="auth-login"),
    path("auth/refresh", views.RefreshView.as_view(), name="auth-refresh"),
    path("auth/change-password", views.ChangePasswordView.as_view(), name="change-password"),
    path(
        "auth/audit-logs",
        audit_views.AuthAuditLogListView.as_view(),
        name="auth-audit-log-list",
    ),
    path("me", views.me, name="me"),
    path("invoices", views.InvoiceListView.as_view(), name="invoice-list"),
]
