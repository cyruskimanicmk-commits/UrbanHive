from django.apps import AppConfig


class SalesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "real_estate.sales"
    verbose_name = "Sales & Payments"

    def ready(self):
        # Import signals
        try:
            from . import signals  # noqa: F401
        except Exception:
            pass


