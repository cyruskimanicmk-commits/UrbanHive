"""
Meta Conversions API connector.
"""
import requests
import hashlib
import logging
from django.conf import settings
from core.models.events import Event, EventLog

logger = logging.getLogger(__name__)


class MetaConversionsAPI:
    """Meta Conversions API for server-side event tracking."""
    
    def __init__(self):
        self.api_url = f"{settings.META_API_URL}/<PIXEL_ID>/events"
        self.access_token = self._get_access_token()
        self.pixel_id = settings.META_PIXEL_ID
    
    def _get_access_token(self):
        """Get Meta access token."""
        from core.models.oauth import OAuthToken, OAuthProvider
        token = OAuthToken.objects.filter(provider=OAuthProvider.META).first()
        if not token or token.is_expired:
            raise ValueError("Meta OAuth token not available or expired")
        return token.access_token
    
    def send_event(self, event: Event):
        """Send event to Meta Conversions API."""
        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json",
        }
        
        # Hash PII
        hashed_email = self._hash_pii(event.lead.email if event.lead else "")
        hashed_phone = self._hash_pii(event.lead.phone if event.lead else "")
        
        data = {
            "data": [{
                "event_name": event.event_name,
                "event_time": int(event.event_time.timestamp()),
                "action_source": "website",
                "user_data": {
                    "em": hashed_email,
                    "ph": hashed_phone,
                },
                "custom_data": event.properties,
            }],
            "access_token": self.access_token,
        }
        
        try:
            response = requests.post(self.api_url, json=data, headers=headers)
            response.raise_for_status()
            
            # Log success
            EventLog.objects.create(
                event=event,
                destination="meta_capi",
                status="forwarded",
                response_data=response.json(),
            )
        except Exception as exc:
            logger.error(f"Error sending event to Meta CAPI: {exc}")
            EventLog.objects.create(
                event=event,
                destination="meta_capi",
                status="failed",
                error_message=str(exc),
            )
            raise
    
    def _hash_pii(self, value: str) -> str:
        """Hash PII using SHA256."""
        if not value:
            return ""
        return hashlib.sha256(value.lower().strip().encode()).hexdigest()





