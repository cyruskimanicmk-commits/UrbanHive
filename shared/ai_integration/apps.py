"""
Django app configuration for AI integration.
"""
from django.apps import AppConfig


class AiIntegrationConfig(AppConfig):
    """Configuration for AI integration app."""
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'shared.ai_integration'
    verbose_name = 'AI Integration'

    def ready(self):
        """Initialize app when ready."""
        from . import signals  # noqa: F401





