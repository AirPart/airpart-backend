from django.apps import AppConfig


class AuthzConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "app.authz"
    label = "authz"

    def ready(self) -> None:
        import app.authz.signals
