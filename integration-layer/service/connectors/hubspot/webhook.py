"""
HubSpot webhook processing.
"""
import logging
from core.models.lead import Lead, ExternalIdentity

logger = logging.getLogger(__name__)


def process_hubspot_webhook(payload):
    """Process HubSpot webhook payload."""
    subscription_type = payload.get("subscriptionType")
    event_type = payload.get("eventType")
    
    if subscription_type == "contact.creation" or event_type == "contact.creation":
        # New contact created in HubSpot
        contact_data = payload.get("properties", {})
        email = contact_data.get("email")
        
        if email:
            # Find lead by email
            try:
                lead = Lead.objects.get(email=email.lower().strip())
                
                # Create external identity if doesn't exist
                external_id = payload.get("objectId")
                if external_id:
                    ExternalIdentity.objects.get_or_create(
                        lead=lead,
                        provider="hubspot",
                        defaults={"external_id": external_id}
                    )
                
                logger.info(f"Created external identity for lead {lead.id} from HubSpot webhook")
            except Lead.DoesNotExist:
                logger.warning(f"Lead not found for HubSpot contact {email}")
    
    elif subscription_type == "contact.propertyChange" or event_type == "contact.propertyChange":
        # Contact property changed in HubSpot
        contact_id = payload.get("objectId")
        property_name = payload.get("propertyName")
        property_value = payload.get("propertyValue")
        
        # Find lead by external identity
        external_identity = ExternalIdentity.objects.filter(
            provider="hubspot",
            external_id=contact_id
        ).first()
        
        if external_identity:
            lead = external_identity.lead
            
            # Update lead based on property change
            if property_name == "lifecyclestage":
                # Map HubSpot lifecycle stage to lead status
                status_map = {
                    "lead": "new",
                    "marketingqualifiedlead": "qualified",
                    "customer": "converted",
                }
                lead.status = status_map.get(property_value.lower(), lead.status)
                lead.save()
                
                logger.info(f"Updated lead {lead.id} status from HubSpot webhook")
            elif property_name == "email":
                lead.email = property_value
                lead.save()
            elif property_name == "phone":
                lead.phone = property_value
                lead.save()
            elif property_name == "firstname":
                lead.first_name = property_value
                lead.save()
            elif property_name == "lastname":
                lead.last_name = property_value
                lead.save()





