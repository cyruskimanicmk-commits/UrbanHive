"""
Base connector interface for CRM systems.
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import logging
from core.models.lead import Lead, ExternalIdentity
from core.models.oauth import OAuthToken

logger = logging.getLogger(__name__)


class CRMConnectorBase(ABC):
    """Abstract base class for all CRM connectors."""
    
    def __init__(self, provider_name: str):
        self.provider_name = provider_name
        self.token = self._get_access_token()
    
    @abstractmethod
    def _get_access_token(self) -> str:
        """Get OAuth access token for the CRM."""
        pass
    
    @abstractmethod
    def _get_api_url(self) -> str:
        """Get base API URL for the CRM."""
        pass
    
    @abstractmethod
    def _get_auth_headers(self) -> Dict[str, str]:
        """Get authentication headers for API requests."""
        pass
    
    @abstractmethod
    def _lead_to_crm_format(self, lead: Lead) -> Dict[str, Any]:
        """Convert Lead model to CRM-specific format."""
        pass
    
    @abstractmethod
    def _crm_to_lead_format(self, crm_data: Dict[str, Any]) -> Dict[str, Any]:
        """Convert CRM data format to Lead model format."""
        pass
    
    @abstractmethod
    def create_contact(self, lead: Lead) -> Optional[str]:
        """Create a new contact in the CRM. Returns external ID."""
        pass
    
    @abstractmethod
    def update_contact(self, lead: Lead, external_id: str) -> bool:
        """Update an existing contact in the CRM. Returns success status."""
        pass
    
    @abstractmethod
    def find_contact_by_email(self, email: str) -> Optional[str]:
        """Find contact by email. Returns external ID if found."""
        pass
    
    def sync_lead(self, lead: Lead) -> bool:
        """
        Sync lead to CRM (create or update).
        This is the main entry point that handles both create and update.
        """
        try:
            # Check if lead already has external identity
            external_identity = ExternalIdentity.objects.filter(
                lead=lead,
                provider=self.provider_name
            ).first()
            
            if external_identity:
                # Update existing contact
                success = self.update_contact(lead, external_identity.external_id)
                if success:
                    self._update_sync_status(lead, external_identity.external_id)
                return success
            else:
                # Try to find existing contact by email
                external_id = self.find_contact_by_email(lead.email)
                
                if external_id:
                    # Contact exists, create external identity and update
                    ExternalIdentity.objects.create(
                        lead=lead,
                        provider=self.provider_name,
                        external_id=external_id,
                    )
                    success = self.update_contact(lead, external_id)
                else:
                    # Create new contact
                    external_id = self.create_contact(lead)
                    if external_id:
                        ExternalIdentity.objects.create(
                            lead=lead,
                            provider=self.provider_name,
                            external_id=external_id,
                        )
                        success = True
                    else:
                        success = False
                
                if success:
                    self._update_sync_status(lead, external_id)
                
                return success
                
        except Exception as exc:
            logger.error(f"Error syncing lead {lead.id} to {self.provider_name}: {exc}")
            self._update_sync_error(lead, str(exc))
            return False
    
    def _update_sync_status(self, lead: Lead, external_id: str):
        """Update lead sync status after successful sync."""
        from django.utils import timezone
        lead.last_synced_at = timezone.now()
        lead.sync_status = "synced"
        lead.sync_errors = []
        lead.save()
    
    def _update_sync_error(self, lead: Lead, error_message: str):
        """Update lead sync status after error."""
        from django.utils import timezone
        lead.sync_status = "error"
        if not lead.sync_errors:
            lead.sync_errors = []
        lead.sync_errors.append({
            "provider": self.provider_name,
            "error": error_message,
            "timestamp": timezone.now().isoformat(),
        })
        lead.save()
    
    def refresh_token_if_needed(self) -> bool:
        """Refresh OAuth token if expired. Returns True if refreshed."""
        # Default implementation - override in subclasses if needed
        return False


class ProjectManagementConnectorBase(ABC):
    """Abstract base class for project management connectors."""
    
    def __init__(self, provider_name: str):
        self.provider_name = provider_name
        self.token = self._get_access_token()
    
    @abstractmethod
    def _get_access_token(self) -> str:
        """Get OAuth access token."""
        pass
    
    @abstractmethod
    def create_onboarding_tasks(self, lead: Lead) -> list:
        """Create onboarding tasks for a new lead. Returns list of task IDs."""
        pass
    
    @abstractmethod
    def create_followup_task(self, lead: Lead, task_name: str, description: str) -> Optional[str]:
        """Create a follow-up task. Returns task ID."""
        pass





