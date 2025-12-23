"""
CRM connector registry for dynamic connector loading.
"""
from typing import Dict, Type, Optional
from django.conf import settings
from connectors.base import CRMConnectorBase, ProjectManagementConnectorBase
import logging

logger = logging.getLogger(__name__)


class ConnectorRegistry:
    """Registry for managing CRM and project management connectors."""
    
    _crm_connectors: Dict[str, Type[CRMConnectorBase]] = {}
    _pm_connectors: Dict[str, Type[ProjectManagementConnectorBase]] = {}
    
    @classmethod
    def register_crm(cls, provider_name: str, connector_class: Type[CRMConnectorBase]):
        """Register a CRM connector."""
        cls._crm_connectors[provider_name] = connector_class
        logger.info(f"Registered CRM connector: {provider_name}")
    
    @classmethod
    def register_pm(cls, provider_name: str, connector_class: Type[ProjectManagementConnectorBase]):
        """Register a project management connector."""
        cls._pm_connectors[provider_name] = connector_class
        logger.info(f"Registered PM connector: {provider_name}")
    
    @classmethod
    def get_crm_connector(cls, provider_name: str) -> Optional[CRMConnectorBase]:
        """
        Get a CRM connector instance by provider name.
        Returns None if provider not configured or not found.
        """
        # Check if provider is enabled in settings
        enabled_crms = getattr(settings, "ENABLED_CRM_PROVIDERS", [])
        if enabled_crms and provider_name not in enabled_crms:
            logger.warning(f"CRM provider {provider_name} is not enabled")
            return None
        
        connector_class = cls._crm_connectors.get(provider_name)
        if not connector_class:
            logger.warning(f"CRM connector not found for provider: {provider_name}")
            return None
        
        try:
            return connector_class()
        except Exception as exc:
            logger.error(f"Error instantiating CRM connector {provider_name}: {exc}")
            return None
    
    @classmethod
    def get_pm_connector(cls, provider_name: str) -> Optional[ProjectManagementConnectorBase]:
        """Get a project management connector instance by provider name."""
        enabled_pms = getattr(settings, "ENABLED_PM_PROVIDERS", [])
        if enabled_pms and provider_name not in enabled_pms:
            logger.warning(f"PM provider {provider_name} is not enabled")
            return None
        
        connector_class = cls._pm_connectors.get(provider_name)
        if not connector_class:
            logger.warning(f"PM connector not found for provider: {provider_name}")
            return None
        
        try:
            return connector_class()
        except Exception as exc:
            logger.error(f"Error instantiating PM connector {provider_name}: {exc}")
            return None
    
    @classmethod
    def get_all_crm_connectors(cls) -> list:
        """Get all enabled CRM connector instances."""
        enabled_crms = getattr(settings, "ENABLED_CRM_PROVIDERS", [])
        if not enabled_crms:
            # If not specified, try all registered connectors
            enabled_crms = list(cls._crm_connectors.keys())
        
        connectors = []
        for provider_name in enabled_crms:
            connector = cls.get_crm_connector(provider_name)
            if connector:
                connectors.append(connector)
        
        return connectors
    
    @classmethod
    def get_all_pm_connectors(cls) -> list:
        """Get all enabled PM connector instances."""
        enabled_pms = getattr(settings, "ENABLED_PM_PROVIDERS", [])
        if not enabled_pms:
            enabled_pms = list(cls._pm_connectors.keys())
        
        connectors = []
        for provider_name in enabled_pms:
            connector = cls.get_pm_connector(provider_name)
            if connector:
                connectors.append(connector)
        
        return connectors


# Auto-register connectors on import
def register_connectors():
    """Register all available connectors."""
    try:
        from connectors.zoho.crm import ZohoCRMConnector
        from connectors.zoho.projects import ZohoProjectsConnector
        ConnectorRegistry.register_crm("zoho_crm", ZohoCRMConnector)
        ConnectorRegistry.register_pm("zoho_projects", ZohoProjectsConnector)
    except ImportError:
        pass
    
    try:
        from connectors.hubspot.crm import HubSpotCRMConnector
        from connectors.hubspot.projects import HubSpotProjectsConnector
        ConnectorRegistry.register_crm("hubspot", HubSpotCRMConnector)
        ConnectorRegistry.register_pm("hubspot_projects", HubSpotProjectsConnector)
    except ImportError:
        pass


# Register on module load
register_connectors()





