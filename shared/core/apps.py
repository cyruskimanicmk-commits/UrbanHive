"""
Django app configuration for shared core components.
Initializes service registry and unified components on startup.
"""
from django.apps import AppConfig
import logging

logger = logging.getLogger(__name__)


class SharedCoreConfig(AppConfig):
    """Configuration for shared core components."""
    
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'shared.core'
    verbose_name = 'Shared Core Components'
    
    def ready(self):
        """Initialize shared components when Django starts."""
        try:
            # Initialize service registry
            from shared.core.service_registry import get_service_registry
            registry = get_service_registry()
            logger.info("Service registry initialized successfully")
            
            # Initialize unified config
            from shared.core.unified_config import get_config
            config = get_config()
            logger.info("Unified configuration loaded successfully")
            
        except Exception as e:
            # Log error but don't fail app startup
            logger.warning(f"Failed to initialize shared core components: {e}")







