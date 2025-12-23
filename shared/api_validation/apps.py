from django.apps import AppConfig


class ApiValidationConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "shared.api_validation"
    verbose_name = "API Contract Validation"

