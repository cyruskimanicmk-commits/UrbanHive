from django.apps import AppConfig


class LeadsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "real_estate.leads"

    def ready(self):
        """Import signals when the app is ready."""
        from . import signals  # noqa: F401