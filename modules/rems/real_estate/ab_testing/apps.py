from django.apps import AppConfig


class AbTestingConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "real_estate.ab_testing"
    verbose_name = "A/B Testing"

