"""
Event tracking service.
"""
from typing import Optional, Dict, Any
from django.utils import timezone
from core.models.events import Event, EventLog
from core.models.lead import Lead


class EventService:
    """Service for event tracking."""
    
    def track_event(
        self,
        event_name: str,
        event_type: str = "custom",
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
        lead_id: Optional[str] = None,
        properties: Optional[Dict[str, Any]] = None,
        utm_params: Optional[Dict[str, str]] = None,
        gclid: Optional[str] = None,
        fbclid: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> Event:
        """Track an event."""
        event = Event(
            event_name=event_name,
            event_type=event_type,
            event_time=timezone.now(),
            user_id=user_id,
            session_id=session_id or "",
            properties=properties or {},
        )
        
        if lead_id:
            try:
                event.lead = Lead.objects.get(id=lead_id)
            except Lead.DoesNotExist:
                pass
        
        if utm_params:
            event.utm_source = utm_params.get("utm_source", "")
            event.utm_medium = utm_params.get("utm_medium", "")
            event.utm_campaign = utm_params.get("utm_campaign", "")
        
        if gclid:
            event.gclid = gclid
        if fbclid:
            event.fbclid = fbclid
        
        if ip_address:
            event.ip_address = ip_address
        if user_agent:
            event.user_agent = user_agent
        
        event.save()
        
        # Queue for forwarding to external services
        from integration_queue.tasks import forward_event_task
        forward_event_task.delay(str(event.id))
        
        return event





