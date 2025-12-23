"""
HubSpot CRM connector.
"""
import requests
import logging
from typing import Dict, Any, Optional
from django.conf import settings
from core.models.lead import Lead
from core.models.oauth import OAuthToken, OAuthProvider
from connectors.base import CRMConnectorBase

logger = logging.getLogger(__name__)


class HubSpotCRMConnector(CRMConnectorBase):
    """HubSpot CRM API connector."""
    
    def __init__(self):
        super().__init__("hubspot")
        self.api_url = self._get_api_url()
    
    def _get_access_token(self) -> str:
        """Get OAuth access token or API key."""
        # Try OAuth token first
        token = OAuthToken.objects.filter(provider=OAuthProvider.HUBSPOT).first()
        if token and not token.is_expired:
            return token.access_token
        
        # Fall back to API key (for backward compatibility)
        api_key = getattr(settings, "HUBSPOT_API_KEY", None)
        if api_key:
            return api_key
        
        raise ValueError("HubSpot OAuth token or API key not available")
    
    def _get_api_url(self) -> str:
        """Get base API URL."""
        return "https://api.hubapi.com/crm/v3/objects/contacts"
    
    def _get_auth_headers(self) -> Dict[str, str]:
        """Get authentication headers."""
        # HubSpot uses Bearer token for OAuth or API key
        return {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }
    
    def _lead_to_crm_format(self, lead: Lead) -> Dict[str, Any]:
        """Convert Lead to HubSpot contact format."""
        # Map lead status to HubSpot lifecycle stage
        lifecycle_stage_map = {
            "new": "lead",
            "contacted": "lead",
            "qualified": "marketingqualifiedlead",
            "site_visit": "marketingqualifiedlead",
            "converted": "customer",
            "unqualified": "lead",
        }
        
        properties = {
            "email": lead.email,
            "firstname": lead.first_name,
            "lastname": lead.last_name,
            "phone": lead.phone,
            "company": lead.company,
            "lead_source": lead.source,
            "lifecyclestage": lifecycle_stage_map.get(lead.status, "lead"),
        }
        
        # Remove empty values
        return {k: v for k, v in properties.items() if v}
    
    def _crm_to_lead_format(self, crm_data: Dict[str, Any]) -> Dict[str, Any]:
        """Convert HubSpot contact data to Lead format."""
        properties = crm_data.get("properties", {})
        
        # Map HubSpot lifecycle stage to lead status
        lifecycle_stage = properties.get("lifecyclestage", "")
        status_map = {
            "lead": "new",
            "marketingqualifiedlead": "qualified",
            "customer": "converted",
        }
        
        return {
            "email": properties.get("email", ""),
            "phone": properties.get("phone", ""),
            "first_name": properties.get("firstname", ""),
            "last_name": properties.get("lastname", ""),
            "company": properties.get("company", ""),
            "source": properties.get("lead_source", ""),
            "status": status_map.get(lifecycle_stage, "new"),
        }
    
    def create_contact(self, lead: Lead) -> Optional[str]:
        """Create a new contact in HubSpot."""
        url = self.api_url
        properties = self._lead_to_crm_format(lead)
        headers = self._get_auth_headers()
        
        payload = {"properties": properties}
        
        try:
            response = requests.post(url, json=payload, headers=headers)
            response.raise_for_status()
            
            result = response.json()
            return result.get("id")
        except Exception as exc:
            logger.error(f"Error creating contact in HubSpot: {exc}")
            raise
    
    def update_contact(self, lead: Lead, external_id: str) -> bool:
        """Update an existing contact in HubSpot."""
        url = f"{self.api_url}/{external_id}"
        properties = self._lead_to_crm_format(lead)
        headers = self._get_auth_headers()
        
        payload = {"properties": properties}
        
        try:
            response = requests.patch(url, json=payload, headers=headers)
            response.raise_for_status()
            return True
        except Exception as exc:
            logger.error(f"Error updating contact in HubSpot: {exc}")
            raise
    
    def find_contact_by_email(self, email: str) -> Optional[str]:
        """Find contact by email in HubSpot."""
        url = f"{self.api_url}/{email}"
        url = url.replace("/objects/contacts/", "/objects/contacts/")
        # HubSpot search by email
        search_url = "https://api.hubapi.com/crm/v3/objects/contacts/search"
        headers = self._get_auth_headers()
        
        payload = {
            "filterGroups": [
                {
                    "filters": [
                        {
                            "propertyName": "email",
                            "operator": "EQ",
                            "value": email,
                        }
                    ]
                }
            ],
            "properties": ["email", "firstname", "lastname"],
        }
        
        try:
            response = requests.post(search_url, json=payload, headers=headers)
            response.raise_for_status()
            
            result = response.json()
            if result.get("results") and len(result["results"]) > 0:
                return result["results"][0]["id"]
            return None
        except Exception as exc:
            logger.error(f"Error searching contact in HubSpot: {exc}")
            return None





