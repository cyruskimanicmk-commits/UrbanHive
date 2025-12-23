"""Finance app configuration."""

from django.apps import AppConfig


class FinanceConfig(AppConfig):
    """Configuration for the Finance application."""
    
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'finance'
    verbose_name = 'Finance & Accounting'
    
    def ready(self):
        """Import signal handlers when app is ready."""
        import finance.signals  # noqa





