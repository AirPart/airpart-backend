from pathlib import Path
from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("app.accounts.urls")),
    re_path(
        r"^static/(?P<path>.*)$",
        serve,
        {"document_root": str(settings.STATIC_ROOT)},
    ),
    path("api/authz/", include("app.authz.urls")),
    path("api/", include("app.inventory.api")),
    path("api/", include("app.inventory.category_api")),
    path("api/", include("app.inventory.inbound_receipt_api")),
]
