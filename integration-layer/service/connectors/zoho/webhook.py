"""
Zoho webhook processing.
"""
import logging
from core.models.lead import Lead, ExternalIdentity

logger = logging.getLogger(__name__)


def process_zoho_webhook(payload):
    """Process Zoho webhook payload."""
    event = payload.get("event")
    data = payload.get("data", {})
    
    if event == "contact.updated":
        zoho_id = data.get("contact_id")
        
        # Find lead by external identity
        external_identity = ExternalIdentity.objects.filter(
            provider="zoho_crm",
            external_id=zoho_id
        ).first()
        
        if external_identity:
            lead = external_identity.lead
            
            # Update lead from Zoho data
            if "email" in data:
                lead.email = data["email"]
            if "phone" in data:
                lead.phone = data["phone"]
            if "status" in data:
                lead.status = data["status"]
            
            lead.save()
            
            logger.info(f"Updated lead {lead.id} from Zoho webhook")
        else:
            logger.warning(f"Lead not found for Zoho contact {zoho_id}")





