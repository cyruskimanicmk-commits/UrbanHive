"""
HubSpot Projects connector (using HubSpot Tasks/Deals).
"""
import requests
import logging
from typing import Optional
from django.conf import settings
from core.models.lead import Lead
from core.models.oauth import OAuthToken, OAuthProvider
from connectors.base import ProjectManagementConnectorBase

logger = logging.getLogger(__name__)


class HubSpotProjectsConnector(ProjectManagementConnectorBase):
    """HubSpot Projects connector (using HubSpot Tasks API)."""
    
    def __init__(self):
        super().__init__("hubspot_projects")
        self.api_url = "https://api.hubapi.com/crm/v3/objects/tasks"
    
    def _get_access_token(self) -> str:
        """Get OAuth access token or API key."""
        token = OAuthToken.objects.filter(provider=OAuthProvider.HUBSPOT).first()
        if token and not token.is_expired:
            return token.access_token
        
        api_key = getattr(settings, "HUBSPOT_API_KEY", None)
        if api_key:
            return api_key
        
        raise ValueError("HubSpot OAuth token or API key not available")
    
    def create_onboarding_tasks(self, lead: Lead) -> list:
        """Create onboarding tasks for a new lead."""
        task_ids = []
        
        # Create contact follow-up task
        task_id = self.create_followup_task(
            lead,
            f"Contact lead: {lead.email}",
            f"Follow up with {lead.full_name} regarding property inquiry"
        )
        if task_id:
            task_ids.append(task_id)
        
        # Create qualification task
        task_id = self.create_followup_task(
            lead,
            f"Qualify lead: {lead.email}",
            "Qualify the lead based on requirements and budget"
        )
        if task_id:
            task_ids.append(task_id)
        
        return task_ids
    
    def create_followup_task(self, lead: Lead, task_name: str, description: str) -> Optional[str]:
        """Create a follow-up task in HubSpot."""
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }
        
        # Find contact ID
        from connectors.hubspot.crm import HubSpotCRMConnector
        crm_connector = HubSpotCRMConnector()
        contact_id = crm_connector.find_contact_by_email(lead.email)
        
        if not contact_id:
            logger.warning(f"Contact not found for lead {lead.email}, cannot create task")
            return None
        
        payload = {
            "properties": {
                "hs_timestamp": "2024-01-15T10:00:00Z",  # Would use current time
                "hs_task_type": "FOLLOW_UP",
                "hs_task_status": "NOT_STARTED",
                "hs_task_priority": "MEDIUM",
                "hs_task_subject": task_name,
                "hs_task_body": description,
                "hubspot_owner_id": None,  # Would assign to owner
            },
            "associations": [
                {
                    "to": {"id": contact_id},
                    "types": [{"associationCategory": "HUBSPOT_DEFINED", "associationTypeId": 1}],
                }
            ],
        }
        
        try:
            response = requests.post(self.api_url, json=payload, headers=headers)
            response.raise_for_status()
            
            result = response.json()
            return result.get("id")
        except Exception as exc:
            logger.error(f"Error creating task in HubSpot: {exc}")
            return None





