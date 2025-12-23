"""
Server-Side Event Gateway.

Forwards identical events to Meta and Google with:
- Signed webhooks
- Idempotency keys
- Outbox dispatch
- Retries with exponential backoff
- DLQ routing
- Connector health scoring
"""
import uuid
import json
import hashlib
import hmac
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List, Tuple
from dataclasses import dataclass
from enum import Enum

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from core.models.events import EventGatewayEvent
from core.models.outbox import OutboxMessage

logger = logging.getLogger(__name__)


class ConnectorType(str, Enum):
    """Supported event destinations."""
    META_CAPI = "meta_capi"
    GOOGLE_MEASUREMENT = "google_measurement"
    LINKEDIN_CAPI = "linkedin_capi"
    TIKTOK_EVENTS = "tiktok_events"


class ConnectorStatus(str, Enum):
    """Connector health status."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    CIRCUIT_OPEN = "circuit_open"


@dataclass
class ConnectorHealth:
    """Health metrics for a connector."""
    connector_type: ConnectorType
    status: ConnectorStatus
    success_rate: float  # 0.0 to 1.0
    avg_latency_ms: float
    last_success_at: Optional[datetime]
    last_failure_at: Optional[datetime]
    failure_count: int
    circuit_breaker_until: Optional[datetime]
    
    def is_available(self) -> bool:
        """Check if connector is available for requests."""
        if self.circuit_breaker_until and timezone.now() < self.circuit_breaker_until:
            return False
        return self.status != ConnectorStatus.CIRCUIT_OPEN


class EventGatewayService:
    """
    Central event gateway for server-side tracking.
    
    Implements:
    - Idempotent event acceptance
    - Fan-out to multiple destinations (Meta, Google)
    - Outbox pattern for reliability
    - Health scoring and circuit breaking
    - DLQ routing for failed events
    """
    
    # Circuit breaker configuration
    FAILURE_THRESHOLD = 5
    CIRCUIT_OPEN_DURATION = timedelta(minutes=5)
    RETRY_DELAYS = [30, 60, 120, 300, 600]  # seconds
    MAX_RETRIES = 5
    
    def __init__(self):
        self._connector_health: Dict[ConnectorType, ConnectorHealth] = {}
        self._initialize_health_metrics()
    
    def _initialize_health_metrics(self):
        """Initialize health metrics for all connectors."""
        for connector in ConnectorType:
            self._connector_health[connector] = ConnectorHealth(
                connector_type=connector,
                status=ConnectorStatus.HEALTHY,
                success_rate=1.0,
                avg_latency_ms=0.0,
                last_success_at=None,
                last_failure_at=None,
                failure_count=0,
                circuit_breaker_until=None,
            )
    
    def ingest_event(
        self,
        event_data: Dict[str, Any],
        source_signature: Optional[str] = None,
    ) -> Tuple[bool, str]:
        """
        Ingest an event with idempotent deduplication.
        
        Args:
            event_data: Canonical event payload
            source_signature: HMAC signature from source for verification
            
        Returns:
            Tuple of (success, event_id or error message)
        """
        # Validate signature if provided
        if source_signature:
            if not self._verify_signature(event_data, source_signature):
                logger.warning("Invalid signature for event")
                return False, "Invalid signature"
        
        # Generate dedup key
        dedup_key = self._generate_dedup_key(event_data)
        
        # Check for duplicate
        existing = EventGatewayEvent.objects.filter(dedup_key=dedup_key).first()
        if existing:
            logger.info(f"Duplicate event detected: {dedup_key}")
            return True, str(existing.id)  # Idempotent success
        
        # Create event record and outbox messages atomically
        with transaction.atomic():
            event = EventGatewayEvent.objects.create(
                name=event_data.get("eventName", "Unknown"),
                source=event_data.get("source", "unknown"),
                listing_id=event_data.get("entityContext", {}).get("listing_id"),
                lead_id=event_data.get("entityContext", {}).get("lead_id"),
                deal_id=event_data.get("entityContext", {}).get("deal_id"),
                location_id=event_data.get("entityContext", {}).get("location_id"),
                session_id=event_data.get("userContext", {}).get("session_id", ""),
                payload=event_data,
                dedup_key=dedup_key,
                signature=source_signature or "",
                status="accepted",
            )
            
            # Create outbox messages for fan-out
            self._create_outbox_messages(event, event_data)
        
        logger.info(f"Event ingested: {event.id} ({event.name})")
        return True, str(event.id)
    
    def _generate_dedup_key(self, event_data: Dict[str, Any]) -> str:
        """Generate deterministic deduplication key."""
        idempotency_key = event_data.get("idempotencyKey", str(uuid.uuid4()))
        event_name = event_data.get("eventName", "Unknown")
        event_time = event_data.get("eventTime", datetime.utcnow().isoformat())
        
        components = f"{event_name}|{idempotency_key}|{event_time}"
        return hashlib.sha256(components.encode()).hexdigest()[:64]
    
    def _verify_signature(self, payload: Dict[str, Any], signature: str) -> bool:
        """Verify HMAC signature from source webhook."""
        secret = getattr(settings, "WEBHOOK_SECRET", "").encode()
        if not secret:
            logger.warning("WEBHOOK_SECRET not configured")
            return True  # Skip verification if not configured
        
        payload_bytes = json.dumps(payload, sort_keys=True).encode()
        expected = hmac.new(secret, payload_bytes, hashlib.sha256).hexdigest()
        return hmac.compare_digest(signature, expected)
    
    def _create_outbox_messages(
        self,
        event: EventGatewayEvent,
        event_data: Dict[str, Any]
    ):
        """Create outbox messages for each active connector."""
        destinations = self._determine_destinations(event_data)
        
        for connector_type in destinations:
            health = self._connector_health.get(connector_type)
            if health and not health.is_available():
                logger.warning(f"Connector {connector_type.value} unavailable, skipping")
                continue
            
            OutboxMessage.objects.create(
                event_type=f"event_gateway.{connector_type.value}",
                payload={
                    "event_id": str(event.id),
                    "connector": connector_type.value,
                    "event_data": event_data,
                },
                status="pending",
            )
    
    def _determine_destinations(self, event_data: Dict[str, Any]) -> List[ConnectorType]:
        """Determine which connectors should receive the event."""
        destinations = []
        
        event_name = event_data.get("eventName", "")
        attribution = event_data.get("attribution") or {}
        
        # Meta CAPI for Facebook-attributed events and conversions
        if attribution.get("fbclid") or event_name in [
            "LeadSubmit", "DepositCleared", "FinalPaymentCleared",
            "ListingView", "VisitBooked", "ReservationRequested"
        ]:
            destinations.append(ConnectorType.META_CAPI)
        
        # Google Measurement for Google-attributed events and conversions
        if attribution.get("gclid") or event_name in [
            "LeadSubmit", "DepositCleared", "FinalPaymentCleared",
            "ListingView", "VisitBooked", "ReservationRequested"
        ]:
            destinations.append(ConnectorType.GOOGLE_MEASUREMENT)
        
        # LinkedIn for professional audience events
        if attribution.get("li_fat_id"):
            destinations.append(ConnectorType.LINKEDIN_CAPI)
        
        # TikTok for TikTok-attributed events
        if attribution.get("ttclid"):
            destinations.append(ConnectorType.TIKTOK_EVENTS)
        
        return destinations
    
    def dispatch_to_connector(
        self,
        connector_type: ConnectorType,
        event_data: Dict[str, Any],
        event_id: str,
    ) -> Tuple[bool, Optional[Dict[str, Any]]]:
        """
        Dispatch event to specific connector.
        
        Returns:
            Tuple of (success, response_data)
        """
        start_time = timezone.now()
        
        try:
            if connector_type == ConnectorType.META_CAPI:
                response = self._send_to_meta(event_data)
            elif connector_type == ConnectorType.GOOGLE_MEASUREMENT:
                response = self._send_to_google(event_data)
            elif connector_type == ConnectorType.LINKEDIN_CAPI:
                response = self._send_to_linkedin(event_data)
            elif connector_type == ConnectorType.TIKTOK_EVENTS:
                response = self._send_to_tiktok(event_data)
            else:
                raise ValueError(f"Unknown connector: {connector_type}")
            
            # Update health metrics
            latency_ms = (timezone.now() - start_time).total_seconds() * 1000
            self._record_success(connector_type, latency_ms)
            
            # Update event record
            self._update_event_receipt(event_id, connector_type, response)
            
            return True, response
            
        except Exception as e:
            logger.error(f"Error dispatching to {connector_type.value}: {e}")
            self._record_failure(connector_type)
            return False, {"error": str(e)}
    
    def _send_to_meta(self, event_data: Dict[str, Any]) -> Dict[str, Any]:
        """Send event to Meta Conversions API."""
        from connectors.meta.conversions_api import MetaConversionsAPI
        
        api = MetaConversionsAPI()
        return api.send_server_event(event_data)
    
    def _send_to_google(self, event_data: Dict[str, Any]) -> Dict[str, Any]:
        """Send event to Google Measurement Protocol."""
        from connectors.google.measurement import GoogleMeasurementAPI
        
        api = GoogleMeasurementAPI()
        return api.send_event(event_data)
    
    def _send_to_linkedin(self, event_data: Dict[str, Any]) -> Dict[str, Any]:
        """Send event to LinkedIn Conversions API."""
        from connectors.linkedin.publisher import LinkedInPublisher
        
        publisher = LinkedInPublisher()
        return publisher.send_conversion_event(event_data)
    
    def _send_to_tiktok(self, event_data: Dict[str, Any]) -> Dict[str, Any]:
        """Send event to TikTok Events API."""
        # Stub for TikTok integration
        logger.info("TikTok Events API not yet implemented")
        return {"status": "stub"}
    
    def _update_event_receipt(
        self,
        event_id: str,
        connector_type: ConnectorType,
        response: Dict[str, Any]
    ):
        """Update event record with connector response."""
        try:
            event = EventGatewayEvent.objects.get(id=event_id)
            
            if connector_type == ConnectorType.META_CAPI:
                event.meta_receipt = response
            elif connector_type == ConnectorType.GOOGLE_MEASUREMENT:
                event.google_receipt = response
            
            event.status = "fanned_out"
            event.save()
        except EventGatewayEvent.DoesNotExist:
            logger.error(f"Event not found: {event_id}")
    
    def _record_success(self, connector_type: ConnectorType, latency_ms: float):
        """Record successful request for health scoring."""
        health = self._connector_health[connector_type]
        health.last_success_at = timezone.now()
        health.failure_count = 0
        health.circuit_breaker_until = None
        health.status = ConnectorStatus.HEALTHY
        
        # Update rolling average latency
        if health.avg_latency_ms == 0:
            health.avg_latency_ms = latency_ms
        else:
            health.avg_latency_ms = (health.avg_latency_ms * 0.9) + (latency_ms * 0.1)
        
        # Update success rate
        health.success_rate = min(1.0, health.success_rate * 0.95 + 0.05)
    
    def _record_failure(self, connector_type: ConnectorType):
        """Record failed request for health scoring."""
        health = self._connector_health[connector_type]
        health.last_failure_at = timezone.now()
        health.failure_count += 1
        
        # Update success rate
        health.success_rate = max(0.0, health.success_rate * 0.95)
        
        # Check for circuit breaker
        if health.failure_count >= self.FAILURE_THRESHOLD:
            health.status = ConnectorStatus.CIRCUIT_OPEN
            health.circuit_breaker_until = timezone.now() + self.CIRCUIT_OPEN_DURATION
            logger.warning(f"Circuit breaker opened for {connector_type.value}")
        elif health.failure_count >= 3:
            health.status = ConnectorStatus.DEGRADED
        else:
            health.status = ConnectorStatus.UNHEALTHY
    
    def route_to_dlq(self, event_id: str, reason: str):
        """Route failed event to Dead Letter Queue."""
        try:
            event = EventGatewayEvent.objects.get(id=event_id)
            event.status = "dlq"
            event.dlq_ref = reason
            event.save()
            
            logger.warning(f"Event {event_id} routed to DLQ: {reason}")
        except EventGatewayEvent.DoesNotExist:
            logger.error(f"Cannot route to DLQ, event not found: {event_id}")
    
    def get_connector_health(self) -> Dict[str, Dict[str, Any]]:
        """Get health status of all connectors."""
        return {
            connector.value: {
                "status": health.status.value,
                "success_rate": health.success_rate,
                "avg_latency_ms": health.avg_latency_ms,
                "last_success_at": health.last_success_at.isoformat() if health.last_success_at else None,
                "last_failure_at": health.last_failure_at.isoformat() if health.last_failure_at else None,
                "failure_count": health.failure_count,
                "is_available": health.is_available(),
            }
            for connector, health in self._connector_health.items()
        }
    
    def sign_outbound_webhook(self, payload: Dict[str, Any]) -> str:
        """Generate HMAC signature for outbound webhook."""
        secret = getattr(settings, "OUTBOUND_WEBHOOK_SECRET", "").encode()
        if not secret:
            return ""
        
        payload_bytes = json.dumps(payload, sort_keys=True).encode()
        return hmac.new(secret, payload_bytes, hashlib.sha256).hexdigest()


# Singleton instance
event_gateway = EventGatewayService()









