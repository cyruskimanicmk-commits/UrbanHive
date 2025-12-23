"""
Core app configuration.
"""
from django.apps import AppConfig


class CoreConfig(AppConfig):
    """Core app configuration."""
    
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'core'  # Keep as 'core' since directory is 'core'
    label = 'rems_core'  # Use unique label to avoid conflict with shared.core
    verbose_name = 'Core Business Logic'
    
    def ready(self):
        """Import signals when app is ready."""
        try:
            import core.signals  # noqa
        except ImportError:
            pass





