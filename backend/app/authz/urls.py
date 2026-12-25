from django.urls import path
from app.authz.views import AssignRoleAPIView

app_name = "authz"

urlpatterns = [
    path("users/<int:user_id>/roles/", AssignRoleAPIView.as_view(), name="assign-role"),
]
