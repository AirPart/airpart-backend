import importlib
import sys

import pytest
from django.conf import settings
from django.test import Client, override_settings
from django.urls import clear_url_caches, reverse


@pytest.mark.django_db
class TestAdminAndStaticRoutes:
    """Suite testing admin accessibility and static assets routing."""

    def test_admin_login_page_renders_successfully(self, client: Client) -> None:
        """Ensure admin login URL is reachable and returns HTTP 200."""
        admin_login_url = reverse("admin:login")
        response = client.get(admin_login_url)

        assert response.status_code == 200
        assert b"username" in response.content.lower()

    def test_static_files_served_successfully(self, client: Client) -> None:
        """Verify static CSS route serves file from staticfiles without 404."""
        static_url = f"{settings.STATIC_URL}admin/css/base.css"
        response = client.get(static_url)

        assert response.status_code == 200
        assert "text/css" in response.headers.get("Content-Type", "")

    def test_static_non_existent_file_returns_404(self, client: Client) -> None:
        """Verify requests for non-existent static assets return HTTP 404."""
        missing_url = f"{settings.STATIC_URL}admin/css/non_existent_ghost.css"
        response = client.get(missing_url)

        assert response.status_code == 404