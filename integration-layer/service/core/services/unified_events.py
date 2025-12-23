"""
Unified Event Tracking System.

Standardizes event names across web, ads, email, and SMS.
Runs Meta Pixel and Google Tag on client-side, with server-side
event gateway for Meta CAPI and Google Analytics.

AFMS-confirmed milestones trigger true conversion events to prevent
inflated ROAS.
"""
import uuid
import hashlib
import json
from typing import Optional, Dict, List, Any
from decimal import Decimal
from datetime import datetime

from django.conf import settings
from django.utils import timezone
from django.core.cache import cache

from celery import shared_task
import requests
import logging

logger = logging.getLogger(__name__)


class StandardEventNames:
    """
    Canonical event names enforced across all platforms.
    """
    
    # Discovery Events
    LISTING_VIEW = 'ListingView'
    LISTING_SEARCH = 'ListingSearch'
    LISTING_SAVE = 'ListingSave'
    PROJECT_VIEW = 'ProjectView'
    LOCATION_VIEW = 'LocationView'
    
    # Engagement Events
    FORM_START = 'FormStart'
    FORM_COMPLETE = 'FormComplete'
    MAP_CLICK = 'MapClick'
    PHONE_TAP = 'PhoneTap'
    WHATSAPP_CLICK = 'WhatsAppClick'
    CHAT_START = 'ChatStart'
    
    # Lead Events
    LEAD_SUBMIT = 'LeadSubmit'
    VISIT_BOOK = 'VisitBook'
    CALLBACK_REQUEST = 'CallbackRequest'
    
    # Reservation Events
    RESERVATION_REQUEST = 'ReservationRequest'
    PAYMENT_PLAN_VIEW = 'PaymentPlanView'
    
    # AFMS-Confirmed Milestones (True Conversions)
    DEPOSIT_CLEARED = 'DepositCleared'
    FINAL_PAYMENT_CLEARED = 'FinalPaymentCleared'
    TRANSFER_COMPLETED = 'TransferCompleted'
    
    # After-Sales Events
    RECEIPT_DOWNLOADED = 'ReceiptDownloaded'
    DOCUMENT_ACCESSED = 'DocumentAccessed'
    REFERRAL_SUBMITTED = 'ReferralSubmitted'


class EventMapping:
    """
    Maps standard event names to platform-specific event names.
    """
    
    MAPPINGS = {
        StandardEventNames.LISTING_VIEW: {
            'meta': 'ViewContent',
            'google_analytics': 'view_item',
            'google_ads': 'view_item'
        },
        StandardEventNames.LISTING_SEARCH: {
            'meta': 'Search',
            'google_analytics': 'search',
            'google_ads': 'search'
        },
        StandardEventNames.LEAD_SUBMIT: {
            'meta': 'Lead',
            'google_analytics': 'generate_lead',
            'google_ads': 'generate_lead'
        },
        StandardEventNames.VISIT_BOOK: {
            'meta': 'Schedule',
            'google_analytics': 'book_appointment',
            'google_ads': 'schedule'
        },
        StandardEventNames.RESERVATION_REQUEST: {
            'meta': 'InitiateCheckout',
            'google_analytics': 'begin_checkout',
            'google_ads': 'begin_checkout'
        },
        StandardEventNames.DEPOSIT_CLEARED: {
            'meta': 'Purchase',
            'google_analytics': 'purchase',
            'google_ads': 'purchase'
        },
        StandardEventNames.FINAL_PAYMENT_CLEARED: {
            'meta': 'Purchase',
            'google_analytics': 'purchase',
            'google_ads': 'purchase'
        },
        StandardEventNames.TRANSFER_COMPLETED: {
            'meta': 'Purchase',
            'google_analytics': 'purchase',
            'google_ads': 'purchase'
        }
    }
    
    @classmethod
    def get_platform_event(cls, standard_event: str, platform: str) -> str:
        """Get platform-specific event name."""
        mapping = cls.MAPPINGS.get(standard_event, {})
        return mapping.get(platform, standard_event)


class AFMSGatedEvents:
    """
    Enforces that only AFMS-confirmed milestones can trigger true
    conversion events like DepositCleared and FinalPaymentCleared.
    """
    
    GATED_EVENTS = [
        StandardEventNames.DEPOSIT_CLEARED,
        StandardEventNames.FINAL_PAYMENT_CLEARED,
        StandardEventNames.TRANSFER_COMPLETED
    ]
    
    @classmethod
    def is_gated(cls, event_name: str) -> bool:
        """Check if event is AFMS-gated."""
        return event_name in cls.GATED_EVENTS
    
    @classmethod
    def validate_source(cls, event_name: str, source: str) -> bool:
        """
        Validate that gated events only come from AFMS.
        Raises PermissionError if validation fails.
        """
        if cls.is_gated(event_name):
            if source != 'afms':
                raise PermissionError(
                    f"Event '{event_name}' can only be emitted by AFMS. "
                    f"Source '{source}' is not authorized. "
                    f"This prevents inflated ROAS from unconfirmed reservations."
                )
        return True


class PIIHasher:
    """
    Hashes PII data (email, phone) before sending to ad platforms.
    Uses SHA256 as required by Meta CAPI and Google.
    """
    
    @staticmethod
    def hash_email(email: str) -> str:
        """Hash email for CAPI (lowercase, trim, SHA256)."""
        if not email:
            return ''
        normalized = email.lower().strip()
        return hashlib.sha256(normalized.encode('utf-8')).hexdigest()
    
    @staticmethod
    def hash_phone(phone: str) -> str:
        """Hash phone for CAPI (E.164 format, SHA256)."""
        if not phone:
            return ''
        # Normalize to digits only, ensure starts with country code
        normalized = ''.join(filter(str.isdigit, phone))
        if not normalized.startswith('254'):
            if normalized.startswith('0'):
                normalized = '254' + normalized[1:]
            else:
                normalized = '254' + normalized
        return hashlib.sha256(normalized.encode('utf-8')).hexdigest()
    
    @staticmethod
    def hash_name(name: str) -> str:
        """Hash name for CAPI (lowercase, trim, SHA256)."""
        if not name:
            return ''
        normalized = name.lower().strip()
        return hashlib.sha256(normalized.encode('utf-8')).hexdigest()


class EventGateway:
    """
    Server-side event gateway for unified tracking.
    Sends events to Meta CAPI and Google Analytics Measurement Protocol.
    """
    
    def __init__(self):
        self.meta_pixel_id = getattr(settings, 'META_PIXEL_ID', '')
        self.meta_access_token = getattr(settings, 'META_CAPI_ACCESS_TOKEN', '')
        self.meta_api_version = getattr(settings, 'META_API_VERSION', 'v18.0')
        
        self.ga4_measurement_id = getattr(settings, 'GA4_MEASUREMENT_ID', '')
        self.ga4_api_secret = getattr(settings, 'GA4_API_SECRET', '')
        
        self.google_ads_customer_id = getattr(settings, 'GOOGLE_ADS_CUSTOMER_ID', '')
        self.google_ads_conversion_action_id = getattr(settings, 'GOOGLE_ADS_CONVERSION_ACTION_ID', '')
    
    def track_event(
        self,
        event_name: str,
        source: str = 'web',
        listing_id: str = None,
        lead_id: str = None,
        deal_id: str = None,
        location_id: str = None,
        session_id: str = None,
        user_data: Dict = None,
        custom_data: Dict = None,
        event_source_url: str = None
    ) -> Dict[str, Any]:
        """
        Track event through the unified gateway.
        
        Validates AFMS-gated events, then fans out to Meta CAPI
        and Google Analytics.
        """
        # Validate AFMS-gated events
        AFMSGatedEvents.validate_source(event_name, source)
        
        # Create event record
        from core.models.events import EventGatewayEvent
        
        event_time = timezone.now()
        dedup_key = f"{event_name}-{session_id or 'nosession'}-{event_time.timestamp()}"
        
        # Check for duplicate
        if EventGatewayEvent.objects.filter(dedup_key=dedup_key).exists():
            return {'status': 'duplicate', 'dedup_key': dedup_key}
        
        event_record = EventGatewayEvent.objects.create(
            name=event_name,
            source=source,
            listing_id=listing_id,
            lead_id=lead_id,
            deal_id=deal_id,
            location_id=location_id,
            session_id=session_id or '',
            payload={
                'user_data': user_data or {},
                'custom_data': custom_data or {},
                'event_source_url': event_source_url
            },
            dedup_key=dedup_key,
            status='accepted'
        )
        
        # Fan out to platforms asynchronously
        fanout_to_platforms.delay(str(event_record.id))
        
        return {
            'status': 'accepted',
            'event_id': str(event_record.id),
            'dedup_key': dedup_key
        }
    
    def send_to_meta_capi(self, event_record) -> Dict:
        """Send event to Meta Conversions API."""
        if not self.meta_pixel_id or not self.meta_access_token:
            return {'status': 'skipped', 'reason': 'Meta CAPI not configured'}
        
        payload = event_record.payload
        user_data = payload.get('user_data', {})
        custom_data = payload.get('custom_data', {})
        
        # Build CAPI event
        capi_event = {
            'event_name': EventMapping.get_platform_event(event_record.name, 'meta'),
            'event_time': int(event_record.created_at.timestamp()),
            'event_source_url': payload.get('event_source_url', ''),
            'action_source': 'website',
            'user_data': {
                'em': [PIIHasher.hash_email(user_data.get('email', ''))],
                'ph': [PIIHasher.hash_phone(user_data.get('phone', ''))],
                'fn': [PIIHasher.hash_name(user_data.get('first_name', ''))],
                'ln': [PIIHasher.hash_name(user_data.get('last_name', ''))],
                'external_id': [user_data.get('external_id', str(event_record.lead_id) if event_record.lead_id else '')],
                'client_ip_address': user_data.get('ip_address', ''),
                'client_user_agent': user_data.get('user_agent', ''),
                'fbc': user_data.get('fbc', ''),
                'fbp': user_data.get('fbp', ''),
            },
            'custom_data': {
                'content_type': 'listing',
                'content_ids': [str(event_record.listing_id)] if event_record.listing_id else [],
                'value': custom_data.get('value', 0),
                'currency': custom_data.get('currency', 'KES'),
                **{k: v for k, v in custom_data.items() if k not in ['value', 'currency']}
            }
        }
        
        # Clean empty values
        capi_event['user_data'] = {k: v for k, v in capi_event['user_data'].items() if v and v != ['']}
        
        try:
            url = f"https://graph.facebook.com/{self.meta_api_version}/{self.meta_pixel_id}/events"
            response = requests.post(
                url,
                json={
                    'data': [capi_event],
                    'access_token': self.meta_access_token
                },
                timeout=10
            )
            response.raise_for_status()
            
            return {
                'status': 'success',
                'response': response.json()
            }
        
        except requests.RequestException as e:
            logger.error(f"Meta CAPI error: {e}")
            return {
                'status': 'error',
                'error': str(e)
            }
    
    def send_to_ga4(self, event_record) -> Dict:
        """Send event to GA4 Measurement Protocol."""
        if not self.ga4_measurement_id or not self.ga4_api_secret:
            return {'status': 'skipped', 'reason': 'GA4 not configured'}
        
        payload = event_record.payload
        user_data = payload.get('user_data', {})
        custom_data = payload.get('custom_data', {})
        
        # Build GA4 event
        ga4_event = {
            'name': EventMapping.get_platform_event(event_record.name, 'google_analytics'),
            'params': {
                'session_id': event_record.session_id or '',
                'engagement_time_msec': 1,
                'listing_id': str(event_record.listing_id) if event_record.listing_id else '',
                'location_id': str(event_record.location_id) if event_record.location_id else '',
                **{k: v for k, v in custom_data.items() if isinstance(v, (str, int, float))}
            }
        }
        
        # Add value for conversion events
        if event_record.name in AFMSGatedEvents.GATED_EVENTS:
            ga4_event['params']['value'] = custom_data.get('value', 0)
            ga4_event['params']['currency'] = custom_data.get('currency', 'KES')
        
        try:
            url = f"https://www.google-analytics.com/mp/collect"
            params = {
                'measurement_id': self.ga4_measurement_id,
                'api_secret': self.ga4_api_secret
            }
            
            response = requests.post(
                url,
                params=params,
                json={
                    'client_id': user_data.get('client_id', event_record.session_id or str(uuid.uuid4())),
                    'user_id': user_data.get('external_id', ''),
                    'events': [ga4_event]
                },
                timeout=10
            )
            
            return {
                'status': 'success' if response.status_code == 204 else 'error',
                'status_code': response.status_code
            }
        
        except requests.RequestException as e:
            logger.error(f"GA4 error: {e}")
            return {
                'status': 'error',
                'error': str(e)
            }
    
    def upload_google_ads_conversion(
        self,
        gclid: str,
        conversion_action: str,
        conversion_value: Decimal,
        currency_code: str = 'KES',
        conversion_date_time: datetime = None
    ) -> Dict:
        """Upload offline conversion to Google Ads."""
        if not self.google_ads_customer_id:
            return {'status': 'skipped', 'reason': 'Google Ads not configured'}
        
        # This would use the Google Ads API
        # For now, return placeholder
        return {
            'status': 'queued',
            'gclid': gclid,
            'conversion_action': conversion_action,
            'value': float(conversion_value)
        }


# Celery Tasks
@shared_task
def fanout_to_platforms(event_id: str):
    """Fan out event to Meta CAPI and Google Analytics."""
    from core.models.events import EventGatewayEvent
    
    try:
        event_record = EventGatewayEvent.objects.get(id=event_id)
    except EventGatewayEvent.DoesNotExist:
        return
    
    gateway = EventGateway()
    
    # Send to Meta CAPI
    meta_result = gateway.send_to_meta_capi(event_record)
    event_record.meta_receipt = meta_result
    
    # Send to GA4
    google_result = gateway.send_to_ga4(event_record)
    event_record.google_receipt = google_result
    
    # Update status
    if meta_result.get('status') == 'success' and google_result.get('status') in ['success', 'skipped']:
        event_record.status = 'fanned_out'
    elif meta_result.get('status') == 'error' or google_result.get('status') == 'error':
        event_record.status = 'failed'
        event_record.retries += 1
        
        # Retry up to 3 times
        if event_record.retries < 3:
            fanout_to_platforms.apply_async(args=[event_id], countdown=60 * event_record.retries)
    
    event_record.save()


@shared_task
def emit_afms_conversion(
    event_name: str,
    deal_id: str,
    listing_id: str,
    lead_id: str,
    amount: float,
    currency: str = 'KES',
    gclid: str = None,
    fbclid: str = None
):
    """
    Emit AFMS-confirmed conversion event.
    Called only by AFMS after payment confirmation.
    """
    from core.models.lead import Lead
    
    # Get lead data for attribution
    try:
        lead = Lead.objects.get(id=lead_id)
        user_data = {
            'email': lead.email,
            'phone': lead.phone,
            'first_name': lead.first_name,
            'last_name': lead.last_name,
            'external_id': str(lead.id),
            'fbc': lead.fbclid or fbclid,
            'fbp': lead.fbp,
            'ip_address': lead.ip_address,
            'user_agent': lead.user_agent,
            'client_id': lead.session_id
        }
    except Lead.DoesNotExist:
        user_data = {'external_id': lead_id}
    
    gateway = EventGateway()
    result = gateway.track_event(
        event_name=event_name,
        source='afms',  # AFMS source for gated events
        listing_id=listing_id,
        lead_id=lead_id,
        deal_id=deal_id,
        user_data=user_data,
        custom_data={
            'value': amount,
            'currency': currency,
            'deal_id': deal_id
        }
    )
    
    # Also upload to Google Ads if gclid available
    if gclid:
        gateway.upload_google_ads_conversion(
            gclid=gclid,
            conversion_action=EventMapping.get_platform_event(event_name, 'google_ads'),
            conversion_value=Decimal(str(amount)),
            currency_code=currency
        )
    
    return result


class ClientSideTrackingConfig:
    """
    Configuration for client-side tracking (Meta Pixel, Google Tag).
    Returns config for website SDK.
    """
    
    @classmethod
    def get_tracking_config(cls) -> Dict:
        """Get tracking configuration for website."""
        return {
            'meta_pixel': {
                'pixel_id': getattr(settings, 'META_PIXEL_ID', ''),
                'enabled': bool(getattr(settings, 'META_PIXEL_ID', '')),
                'events': {
                    'page_view': True,
                    'listing_view': 'ViewContent',
                    'listing_search': 'Search',
                    'lead_submit': 'Lead',
                    'visit_book': 'Schedule',
                    'reservation_request': 'InitiateCheckout'
                }
            },
            'google_tag': {
                'measurement_id': getattr(settings, 'GA4_MEASUREMENT_ID', ''),
                'enabled': bool(getattr(settings, 'GA4_MEASUREMENT_ID', '')),
                'events': {
                    'page_view': True,
                    'listing_view': 'view_item',
                    'listing_search': 'search',
                    'lead_submit': 'generate_lead',
                    'visit_book': 'book_appointment',
                    'reservation_request': 'begin_checkout'
                }
            },
            'event_gateway': {
                'endpoint': '/api/v1/events/gateway',
                'enabled': True,
                'batch_size': 10,
                'flush_interval_ms': 5000
            },
            'standard_events': {
                name: getattr(StandardEventNames, name)
                for name in dir(StandardEventNames)
                if not name.startswith('_')
            }
        }









