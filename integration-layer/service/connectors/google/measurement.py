"""
Google Measurement Protocol API Connector.

Server-side event tracking to Google Analytics 4.
"""
import requests
import hashlib
import logging
from typing import Dict, Any, Optional
from django.conf import settings

logger = logging.getLogger(__name__)


class GoogleMeasurementAPI:
    """
    Google Measurement Protocol for server-side event tracking.
    
    Sends events to GA4 for attribution and conversion tracking.
    """
    
    MEASUREMENT_URL = "https://www.google-analytics.com/mp/collect"
    DEBUG_URL = "https://www.google-analytics.com/debug/mp/collect"
    
    def __init__(self, debug: bool = False):
        self.measurement_id = getattr(settings, 'GA_MEASUREMENT_ID', '')
        self.api_secret = getattr(settings, 'GA_API_SECRET', '')
        self.debug = debug
        
        if not self.measurement_id or not self.api_secret:
            logger.warning("Google Measurement API credentials not configured")
    
    def send_event(self, event_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Send event to Google Analytics 4.
        
        Args:
            event_data: Canonical event payload
            
        Returns:
            Response from GA4
        """
        # Transform canonical event to GA4 format
        ga4_payload = self._transform_to_ga4(event_data)
        
        url = self.DEBUG_URL if self.debug else self.MEASUREMENT_URL
        params = {
            "measurement_id": self.measurement_id,
            "api_secret": self.api_secret,
        }
        
        try:
            response = requests.post(
                url,
                params=params,
                json=ga4_payload,
                timeout=10
            )
            
            result = {
                "status_code": response.status_code,
                "success": response.status_code == 204,
            }
            
            if self.debug:
                result["validation_messages"] = response.json().get("validationMessages", [])
            
            return result
            
        except Exception as e:
            logger.error(f"Error sending event to GA4: {e}")
            raise
    
    def _transform_to_ga4(self, event_data: Dict[str, Any]) -> Dict[str, Any]:
        """Transform canonical event to GA4 Measurement Protocol format."""
        entity_context = event_data.get("entityContext", {})
        user_context = event_data.get("userContext", {})
        properties = event_data.get("properties", {})
        attribution = event_data.get("attribution", {})
        
        # Map event names
        event_name_map = {
            "ListingView": "view_item",
            "LeadSubmit": "generate_lead",
            "VisitBooked": "schedule_visit",
            "ReservationRequested": "begin_checkout",
            "DepositCleared": "purchase",
            "FinalPaymentCleared": "purchase",
        }
        
        ga4_event_name = event_name_map.get(
            event_data.get("eventName", ""),
            event_data.get("eventName", "custom_event")
        )
        
        # Build GA4 payload
        payload = {
            "client_id": user_context.get("sessionId") or self._generate_client_id(event_data),
            "events": [{
                "name": ga4_event_name,
                "params": {
                    "engagement_time_msec": 100,
                    "session_id": user_context.get("sessionId", ""),
                }
            }]
        }
        
        # Add user_id if available
        if user_context.get("userId"):
            payload["user_id"] = user_context["userId"]
        
        # Add event parameters
        event_params = payload["events"][0]["params"]
        
        # Entity context as parameters
        if entity_context.get("listingId"):
            event_params["item_id"] = entity_context["listingId"]
            event_params["listing_id"] = entity_context["listingId"]
        
        if entity_context.get("locationId"):
            event_params["location_id"] = entity_context["locationId"]
        
        if entity_context.get("dealId"):
            event_params["transaction_id"] = entity_context["dealId"]
        
        # Value for conversion events
        if properties.get("amount") or properties.get("conversion_value"):
            event_params["value"] = float(properties.get("amount") or properties.get("conversion_value", 0))
            event_params["currency"] = properties.get("currency", "KES")
        
        # Campaign attribution
        if attribution:
            event_params["campaign"] = attribution.get("utmCampaign") or attribution.get("utm_campaign", "")
            event_params["source"] = attribution.get("utmSource") or attribution.get("utm_source", "")
            event_params["medium"] = attribution.get("utmMedium") or attribution.get("utm_medium", "")
            
            if attribution.get("gclid"):
                event_params["gclid"] = attribution["gclid"]
        
        return payload
    
    def _generate_client_id(self, event_data: Dict[str, Any]) -> str:
        """Generate a client_id from event data."""
        user_context = event_data.get("userContext", {})
        
        seed = (
            user_context.get("deviceFingerprint", "") or
            user_context.get("ipAddress", "") or
            event_data.get("idempotencyKey", "")
        )
        
        return hashlib.sha256(seed.encode()).hexdigest()[:32]
    
    def upload_offline_conversion(
        self,
        transaction_id: str,
        value: float,
        currency: str = "KES",
        gclid: Optional[str] = None,
        conversion_time: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Upload offline conversion for Google Ads.
        
        Used for AFMS-confirmed payment milestones.
        """
        payload = {
            "client_id": transaction_id,
            "events": [{
                "name": "purchase",
                "params": {
                    "transaction_id": transaction_id,
                    "value": value,
                    "currency": currency,
                    "engagement_time_msec": 100,
                }
            }]
        }
        
        if gclid:
            payload["events"][0]["params"]["gclid"] = gclid
        
        return self.send_event({"events": [payload]})
    
    def verify_credentials(self) -> bool:
        """Verify API credentials are valid."""
        if not self.measurement_id or not self.api_secret:
            return False
        
        # Send debug event to validate
        test_payload = {
            "client_id": "test_client",
            "events": [{
                "name": "test_event",
                "params": {"engagement_time_msec": 1}
            }]
        }
        
        try:
            response = requests.post(
                self.DEBUG_URL,
                params={
                    "measurement_id": self.measurement_id,
                    "api_secret": self.api_secret,
                },
                json=test_payload,
                timeout=5
            )
            
            result = response.json()
            return len(result.get("validationMessages", [])) == 0
            
        except Exception as e:
            logger.error(f"Credential verification failed: {e}")
            return False









