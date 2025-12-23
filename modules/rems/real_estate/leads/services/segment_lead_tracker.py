"""
Functions to send lead data to Segment.
"""
import logging
from typing import Optional, Dict, Any
from django.utils import timezone
from real_estate.leads.models import Lead
from real_estate.leads.services.segment_service import SegmentService

logger = logging.getLogger(__name__)


def send_lead_to_segment(lead: Lead, event_name: str = "Lead Created") -> bool:
    """
    Send lead data to Segment as an event.

    Args:
        lead: Lead instance to send
        event_name: Name of the event (default: "Lead Created")

    Returns:
        True if successful, False otherwise
    """
    # Initialize Segment service
    segment_service = SegmentService()

    if not segment_service.write_key:
        logger.warning("Segment not configured. Skipping lead event.")
        return False

    # Prepare lead properties
    properties: Dict[str, Any] = {
        "lead_id": lead.id,
        "lead_name": lead.name,
        "lead_email": lead.email,
        "lead_phone": lead.phone or "",
        "lead_source": lead.lead_source,
        "lead_status": lead.status,
        "consent_status": lead.consent_status,
        "created_at": lead.created_at.isoformat() if lead.created_at else None,
    }

    # Add company information if available
    if lead.company:
        properties["company_name"] = lead.company.name
        properties["company_id"] = lead.company.id

    # Add campaign information if available
    if lead.campaign:
        properties["campaign_name"] = lead.campaign.name
        properties["campaign_id"] = lead.campaign.id

    # Add GCLID if available
    if lead.gclid:
        properties["gclid"] = lead.gclid

    # Add HubSpot contact ID if available
    if lead.hubspot_contact_id:
        properties["hubspot_contact_id"] = lead.hubspot_contact_id

    # Prepare context
    context: Dict[str, Any] = {
        "library": {
            "name": "django-marketing-site",
            "version": "1.0.0",
        },
        "source": "django-backend",
    }

    # Use email as user_id, fallback to lead ID
    user_id = lead.email if lead.email else f"lead-{lead.id}"

    # Send track event
    success = segment_service.track(
        user_id=user_id,
        event=event_name,
        properties=properties,
        timestamp=lead.created_at or timezone.now(),
        context=context,
    )

    if success:
        logger.info(f"Successfully sent lead {lead.id} to Segment as '{event_name}' event")
    else:
        logger.error(f"Failed to send lead {lead.id} to Segment")

    return success


def identify_lead_in_segment(lead: Lead) -> bool:
    """
    Send identify event to Segment for a lead.

    This helps Segment build user profiles by associating traits with the user.

    Args:
        lead: Lead instance to identify

    Returns:
        True if successful, False otherwise
    """
    # Initialize Segment service
    segment_service = SegmentService()

    if not segment_service.write_key:
        logger.warning("Segment not configured. Skipping lead identify.")
        return False

    # Prepare user traits
    traits: Dict[str, Any] = {
        "email": lead.email,
        "name": lead.name,
        "phone": lead.phone or "",
        "lead_source": lead.lead_source,
        "lead_status": lead.status,
        "consent_status": lead.consent_status,
    }

    # Add company information
    if lead.company:
        traits["company"] = lead.company.name
        traits["company_id"] = lead.company.id

    # Add campaign information
    if lead.campaign:
        traits["campaign"] = lead.campaign.name
        traits["campaign_id"] = lead.campaign.id

    # Use email as user_id, fallback to lead ID
    user_id = lead.email if lead.email else f"lead-{lead.id}"

    # Send identify event
    success = segment_service.identify(
        user_id=user_id,
        traits=traits,
        timestamp=lead.created_at or timezone.now(),
    )

    if success:
        logger.info(f"Successfully identified lead {lead.id} in Segment")
    else:
        logger.error(f"Failed to identify lead {lead.id} in Segment")

    return success


def send_lead_lifecycle_event(lead: Lead, event_type: str = "created") -> bool:
    """
    Send lead lifecycle events to Segment.

    Event types:
    - "created": When lead is first created
    - "updated": When lead is updated
    - "converted": When lead status changes to converted
    - "deleted": When lead is soft deleted

    Args:
        lead: Lead instance
        event_type: Type of lifecycle event

    Returns:
        True if successful, False otherwise
    """
    event_name_map = {
        "created": "Lead Created",
        "updated": "Lead Updated",
        "converted": "Lead Converted",
        "deleted": "Lead Deleted",
    }

    event_name = event_name_map.get(event_type, "Lead Event")

    # Add lifecycle-specific properties
    properties: Dict[str, Any] = {
        "lifecycle_event": event_type,
        "previous_status": None,  # Can be populated from signal context
    }

    return send_lead_to_segment(lead, event_name=event_name)

