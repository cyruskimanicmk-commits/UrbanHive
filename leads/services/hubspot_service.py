"""
HubSpot API service for syncing leads to HubSpot CRM.

This module provides functionality to create and update contacts in HubSpot
via their REST API.
"""
import logging
import requests
from typing import Optional, Dict, Any
from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)


class HubSpotService:
    """
    Service class for interacting with HubSpot CRM API.
    """

    BASE_URL = "https://api.hubapi.com"
    CONTACTS_ENDPOINT = "/crm/v3/objects/contacts"

    def __init__(self):
        """Initialize the HubSpot service."""
        self.api_key = getattr(settings, "HUBSPOT_API_KEY", None)
        if not self.api_key:
            logger.warning("HUBSPOT_API_KEY is not configured. HubSpot sync will fail.")

    def _get_headers(self) -> Dict[str, str]:
        """Get HTTP headers for HubSpot API requests."""
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def create_contact(
        self,
        email: str,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
        phone: Optional[str] = None,
        company: Optional[str] = None,
        lead_source: Optional[str] = None,
        lifecycle_stage: Optional[str] = None,
        custom_properties: Optional[Dict[str, Any]] = None,
    ) -> Optional[str]:
        """
        Create a new contact in HubSpot.

        Args:
            email: Contact email address (required)
            first_name: First name
            last_name: Last name
            phone: Phone number
            company: Company name
            lead_source: Source of the lead
            lifecycle_stage: Lifecycle stage (e.g., 'lead', 'customer')
            custom_properties: Additional custom properties

        Returns:
            HubSpot contact ID if successful, None otherwise
        """
        if not self.api_key:
            logger.error("HUBSPOT_API_KEY is not configured. Cannot create contact.")
            return None

        # Prepare properties
        properties = {
            "email": email,
        }

        # Add first and last name
        if first_name:
            properties["firstname"] = first_name
        if last_name:
            properties["lastname"] = last_name
        else:
            # Try to split name if only full name provided
            if first_name and " " in first_name:
                parts = first_name.split(" ", 1)
                properties["firstname"] = parts[0]
                if len(parts) > 1:
                    properties["lastname"] = parts[1]

        # Add phone
        if phone:
            properties["phone"] = phone

        # Add company
        if company:
            properties["company"] = company

        # Add lead source
        if lead_source:
            properties["hs_lead_status"] = lead_source

        # Map lifecycle stage
        lifecycle_mapping = {
            "new": "lead",
            "contacted": "lead",
            "qualified": "marketingqualifiedlead",
            "converted": "customer",
            "lost": "other",
        }
        if lifecycle_stage:
            mapped_stage = lifecycle_mapping.get(lifecycle_stage.lower(), "lead")
            properties["lifecyclestage"] = mapped_stage

        # Add custom properties
        if custom_properties:
            properties.update(custom_properties)

        # Prepare request payload
        payload = {
            "properties": properties,
        }

        try:
            url = f"{self.BASE_URL}{self.CONTACTS_ENDPOINT}"
            response = requests.post(
                url,
                json=payload,
                headers=self._get_headers(),
                timeout=30,
            )

            if response.status_code == 201:
                data = response.json()
                contact_id = data.get("id")
                logger.info(
                    f"Successfully created HubSpot contact {contact_id} for email {email}"
                )
                return str(contact_id)
            elif response.status_code == 409:
                # Contact already exists, try to update instead
                logger.info(
                    f"Contact with email {email} already exists in HubSpot. Attempting to find and update."
                )
                # Try to find existing contact by email
                existing_contact_id = self._find_contact_by_email(email)
                if existing_contact_id:
                    return self.update_contact(
                        contact_id=existing_contact_id,
                        email=email,
                        first_name=first_name,
                        last_name=last_name,
                        phone=phone,
                        company=company,
                        lead_source=lead_source,
                        lifecycle_stage=lifecycle_stage,
                        custom_properties=custom_properties,
                    )
                else:
                    logger.error(
                        f"Contact exists but could not find contact ID for email {email}"
                    )
                    return None
            else:
                error_msg = f"Failed to create HubSpot contact: {response.status_code} - {response.text}"
                logger.error(error_msg)
                return None

        except requests.exceptions.RequestException as e:
            logger.error(f"Error creating HubSpot contact for {email}: {str(e)}", exc_info=True)
            return None

    def update_contact(
        self,
        contact_id: str,
        email: Optional[str] = None,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
        phone: Optional[str] = None,
        company: Optional[str] = None,
        lead_source: Optional[str] = None,
        lifecycle_stage: Optional[str] = None,
        custom_properties: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """
        Update an existing contact in HubSpot.

        Args:
            contact_id: HubSpot contact ID
            email: Email address
            first_name: First name
            last_name: Last name
            phone: Phone number
            company: Company name
            lead_source: Source of the lead
            lifecycle_stage: Lifecycle stage
            custom_properties: Additional custom properties

        Returns:
            True if successful, False otherwise
        """
        if not self.api_key:
            logger.error("HUBSPOT_API_KEY is not configured. Cannot update contact.")
            return False

        # Prepare properties
        properties = {}

        if email:
            properties["email"] = email
        if first_name:
            properties["firstname"] = first_name
        if last_name:
            properties["lastname"] = last_name
        if phone:
            properties["phone"] = phone
        if company:
            properties["company"] = company
        if lead_source:
            properties["hs_lead_status"] = lead_source

        # Map lifecycle stage
        lifecycle_mapping = {
            "new": "lead",
            "contacted": "lead",
            "qualified": "marketingqualifiedlead",
            "converted": "customer",
            "lost": "other",
        }
        if lifecycle_stage:
            mapped_stage = lifecycle_mapping.get(lifecycle_stage.lower(), "lead")
            properties["lifecyclestage"] = mapped_stage

        # Add custom properties
        if custom_properties:
            properties.update(custom_properties)

        if not properties:
            logger.warning(f"No properties to update for contact {contact_id}")
            return True  # Nothing to update, consider it successful

        # Prepare request payload
        payload = {
            "properties": properties,
        }

        try:
            url = f"{self.BASE_URL}{self.CONTACTS_ENDPOINT}/{contact_id}"
            response = requests.patch(
                url,
                json=payload,
                headers=self._get_headers(),
                timeout=30,
            )

            if response.status_code == 200:
                logger.info(f"Successfully updated HubSpot contact {contact_id}")
                return True
            else:
                error_msg = (
                    f"Failed to update HubSpot contact {contact_id}: "
                    f"{response.status_code} - {response.text}"
                )
                logger.error(error_msg)
                return False

        except requests.exceptions.RequestException as e:
            logger.error(
                f"Error updating HubSpot contact {contact_id}: {str(e)}", exc_info=True
            )
            return False

    def _find_contact_by_email(self, email: str) -> Optional[str]:
        """
        Find a HubSpot contact by email address.

        Args:
            email: Email address to search for

        Returns:
            HubSpot contact ID if found, None otherwise
        """
        if not self.api_key:
            return None

        try:
            url = f"{self.BASE_URL}{self.CONTACTS_ENDPOINT}/search"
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
                "properties": ["id", "email"],
            }

            response = requests.post(
                url,
                json=payload,
                headers=self._get_headers(),
                timeout=30,
            )

            if response.status_code == 200:
                data = response.json()
                results = data.get("results", [])
                if results:
                    contact_id = results[0].get("id")
                    logger.info(f"Found existing HubSpot contact {contact_id} for email {email}")
                    return str(contact_id)
            else:
                logger.warning(
                    f"Failed to search for contact by email {email}: "
                    f"{response.status_code} - {response.text}"
                )

        except requests.exceptions.RequestException as e:
            logger.error(f"Error searching for HubSpot contact by email {email}: {str(e)}")

        return None

    def sync_lead_to_hubspot(self, lead) -> tuple:
        """
        Sync a Lead instance to HubSpot.

        This method handles both creating new contacts and updating existing ones.

        Args:
            lead: Lead model instance

        Returns:
            Tuple of (success: bool, contact_id: str or None)
        """
        if not lead.email:
            logger.warning(f"Lead ID {lead.id} has no email address. Cannot sync to HubSpot.")
            return False, None

        # Parse name into first and last name
        name_parts = lead.name.split(" ", 1) if lead.name else ["", ""]
        first_name = name_parts[0] if name_parts else ""
        last_name = name_parts[1] if len(name_parts) > 1 else ""

        # Get company name if available
        company_name = None
        if lead.company:
            company_name = lead.company.name

        # Determine if we should create or update
        if lead.hubspot_contact_id:
            # Update existing contact
            success = self.update_contact(
                contact_id=lead.hubspot_contact_id,
                email=lead.email,
                first_name=first_name,
                last_name=last_name,
                phone=lead.phone or None,
                company=company_name,
                lead_source=lead.lead_source,
                lifecycle_stage=lead.status,
            )
            return success, lead.hubspot_contact_id
        else:
            # Create new contact
            contact_id = self.create_contact(
                email=lead.email,
                first_name=first_name,
                last_name=last_name,
                phone=lead.phone or None,
                company=company_name,
                lead_source=lead.lead_source,
                lifecycle_stage=lead.status,
            )
            return contact_id is not None, contact_id


# Singleton instance
_hubspot_service = None


def get_hubspot_service() -> HubSpotService:
    """
    Get the singleton HubSpot service instance.

    Returns:
        HubSpotService instance
    """
    global _hubspot_service
    if _hubspot_service is None:
        _hubspot_service = HubSpotService()
    return _hubspot_service

