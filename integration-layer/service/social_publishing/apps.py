"""
Django app configuration for Social Publishing Service.
"""
from django.apps import AppConfig


class SocialPublishingConfig(AppConfig):
    """Configuration for the social publishing Django app."""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'integration_layer.social_publishing'
    label = 'social_publishing'
    verbose_name = 'Social Publishing Service'

    def ready(self):
        """Initialize the app when Django starts."""
        # Import signals or perform initialization here
        from .permissions.permissions import SocialPublishingPermissionManager

        # Create permissions on app ready
        try:
            SocialPublishingPermissionManager.create_permissions()
        except Exception as e:
            # Log error but don't fail app startup
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(f"Failed to create permissions: {e}")

        # Import signals
        from . import signals  # noqa
