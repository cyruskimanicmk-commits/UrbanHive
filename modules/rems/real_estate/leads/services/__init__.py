from .email_service import SendGridEmailService
from .hubspot_service import HubSpotService
from .google_ads_service import GoogleAdsService
from .segment_service import SegmentService
import os

_email_service_instance = None
_hubspot_service_instance = None
_google_ads_service_instance = None
_segment_service_instance = None

def get_email_service():
    """Get email service instance - uses singleton from email_service module."""
    # Use the singleton from email_service module to avoid duplicate instances
    from .email_service import get_email_service as _get_email_service
    return _get_email_service()

def get_hubspot_service():
    global _hubspot_service_instance
    if _hubspot_service_instance is None:
        _hubspot_service_instance = HubSpotService(
            api_key=os.getenv("HUBSPOT_API_KEY")
        )
    return _hubspot_service_instance

def get_google_ads_service():
    global _google_ads_service_instance
    if _google_ads_service_instance is None:
        _google_ads_service_instance = GoogleAdsService()
    return _google_ads_service_instance

def get_segment_service():
    global _segment_service_instance
    if _segment_service_instance is None:
        _segment_service_instance = SegmentService()
    return _segment_service_instance
