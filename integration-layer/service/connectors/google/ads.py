"""
Google Ads connector.
"""
import requests
import logging
from django.conf import settings
from core.models.events import Event, EventLog

logger = logging.getLogger(__name__)


class GoogleAdsConnector:
    """Google Ads API connector."""
    
    def __init__(self):
        self.api_url = settings.GOOGLE_ADS_API_URL
        self.access_token = self._get_access_token()
        self.customer_id = settings.GOOGLE_ADS_CUSTOMER_ID
    
    def _get_access_token(self):
        """Get Google Ads access token."""
        from core.models.oauth import OAuthToken, OAuthProvider
        token = OAuthToken.objects.filter(provider=OAuthProvider.GOOGLE_ADS).first()
        if not token or token.is_expired:
            raise ValueError("Google Ads OAuth token not available or expired")
        return token.access_token
    
    def send_conversion(self, event: Event):
        """Send conversion to Google Ads."""
        if not event.gclid:
            logger.warning(f"Event {event.id} has no GCLID, skipping Google Ads conversion")
            return
        
        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json",
        }
        
        data = {
            "conversion_action": settings.GOOGLE_ADS_CONVERSION_ACTION,
            "gclid": event.gclid,
            "conversion_date_time": event.event_time.isoformat(),
            "conversion_value": event.properties.get("value", 0),
        }
        
        try:
            url = f"{self.api_url}/customers/{self.customer_id}/conversionUploads:uploadClickConversions"
            response = requests.post(url, json=data, headers=headers)
            response.raise_for_status()
            
            EventLog.objects.create(
                event=event,
                destination="google_ads",
                status="forwarded",
                response_data=response.json(),
            )
        except Exception as exc:
            logger.error(f"Error sending conversion to Google Ads: {exc}")
            EventLog.objects.create(
                event=event,
                destination="google_ads",
                status="failed",
                error_message=str(exc),
            )
            raise





