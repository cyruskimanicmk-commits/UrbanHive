"""
Zoho CRM connector.
"""
import requests
import logging
from typing import Dict, Any, Optional
from django.conf import settings
from core.models.lead import Lead, ExternalIdentity
from core.models.oauth import OAuthToken, OAuthProvider
from connectors.base import CRMConnectorBase

logger = logging.getLogger(__name__)


class ZohoCRMConnector(CRMConnectorBase):
    """Zoho CRM API connector."""
    
    def __init__(self):
        super().__init__("zoho_crm")
        self.api_url = self._get_api_url()
    
    def _get_access_token(self) -> str:
        """Get OAuth access token."""
        token = OAuthToken.objects.filter(provider=OAuthProvider.ZOHO).first()
        if not token or token.is_expired:
            # Refresh token logic would go here
            raise ValueError("Zoho OAuth token not available or expired")
        return token.access_token
    
    def _get_api_url(self) -> str:
        """Get base API URL."""
        return getattr(settings, "ZOHO_CRM_API_URL", "https://www.zohoapis.com/crm/v2")
    
    def _get_auth_headers(self) -> Dict[str, str]:
        """Get authentication headers."""
        return {
            "Authorization": f"Zoho-oauthtoken {self.token}",
            "Content-Type": "application/json",
        }
    
    def _lead_to_crm_format(self, lead: Lead) -> Dict[str, Any]:
        """Convert Lead to Zoho CRM contact format."""
        return {
            "Email": lead.email,
            "Phone": lead.phone,
            "First_Name": lead.first_name,
            "Last_Name": lead.last_name,
            "Company": lead.company,
            "Lead_Source": lead.source,
            "Lead_Status": lead.status,
        }
    
    def _crm_to_lead_format(self, crm_data: Dict[str, Any]) -> Dict[str, Any]:
        """Convert Zoho CRM data to Lead format."""
        return {
            "email": crm_data.get("Email", ""),
            "phone": crm_data.get("Phone", ""),
            "first_name": crm_data.get("First_Name", ""),
            "last_name": crm_data.get("Last_Name", ""),
            "company": crm_data.get("Company", ""),
            "source": crm_data.get("Lead_Source", ""),
            "status": crm_data.get("Lead_Status", ""),
        }
    
    def create_contact(self, lead: Lead) -> Optional[str]:
        """Create a new contact in Zoho CRM."""
        url = f"{self.api_url}/Contacts"
        data = self._lead_to_crm_format(lead)
        headers = self._get_auth_headers()
        
        try:
            response = requests.post(url, json={"data": [data]}, headers=headers)
            response.raise_for_status()
            
            result = response.json()
            if result.get("data"):
                zoho_id = result["data"][0]["details"]["id"]
                return zoho_id
            return None
        except Exception as exc:
            logger.error(f"Error creating contact in Zoho CRM: {exc}")
            raise
    
    def update_contact(self, lead: Lead, external_id: str) -> bool:
        """Update an existing contact in Zoho CRM."""
        url = f"{self.api_url}/Contacts/{external_id}"
        data = self._lead_to_crm_format(lead)
        headers = self._get_auth_headers()
        
        try:
            response = requests.put(url, json=data, headers=headers)
            response.raise_for_status()
            return True
        except Exception as exc:
            logger.error(f"Error updating contact in Zoho CRM: {exc}")
            raise
    
    def find_contact_by_email(self, email: str) -> Optional[str]:
        """Find contact by email in Zoho CRM."""
        url = f"{self.api_url}/Contacts/search"
        headers = self._get_auth_headers()
        params = {"criteria": f"Email:equals:{email}"}
        
        try:
            response = requests.get(url, params=params, headers=headers)
            response.raise_for_status()
            
            result = response.json()
            if result.get("data") and len(result["data"]) > 0:
                return result["data"][0]["id"]
            return None
        except Exception as exc:
            logger.error(f"Error searching contact in Zoho CRM: {exc}")
            return None

