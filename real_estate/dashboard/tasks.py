"""
Celery tasks for broadcasting real-time KPI updates.
"""
import logging
from celery import shared_task
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from .services import calculate_realtime_kpis

logger = logging.getLogger(__name__)


@shared_task(name="real_estate.dashboard.broadcast_kpi_updates")
def broadcast_kpi_updates():
    """
    Celery task to calculate and broadcast KPI updates to connected clients.
    
    This task:
    - Calculates current KPIs
    - Broadcasts to all connected WebSocket clients
    - Runs periodically (every minute via Celery Beat)
    """
    try:
        # Calculate KPIs
        kpis = calculate_realtime_kpis(time_window_minutes=60)
        
        # Get channel layer
        channel_layer = get_channel_layer()
        
        if channel_layer:
            # Broadcast to dashboard group
            async_to_sync(channel_layer.group_send)(
                "dashboard_kpis",
                {
                    "type": "kpi_update",
                    "data": kpis,
                    "timestamp": kpis.get("timestamp"),
                }
            )
            
            logger.debug(f"Broadcasted KPI update to dashboard group")
        else:
            logger.warning("Channel layer not configured. Cannot broadcast KPI updates.")
            
    except Exception as e:
        logger.error(f"Error broadcasting KPI updates: {str(e)}", exc_info=True)


@shared_task(name="real_estate.dashboard.broadcast_kpi_updates_realtime")
def broadcast_kpi_updates_realtime():
    """
    Task for more frequent updates (every 10 seconds).
    Only calculates KPIs for last 5 minutes.
    """
    try:
        # Calculate KPIs for shorter time window
        kpis = calculate_realtime_kpis(time_window_minutes=5)
        
        # Get channel layer
        channel_layer = get_channel_layer()
        
        if channel_layer:
            # Broadcast to dashboard group
            async_to_sync(channel_layer.group_send)(
                "dashboard_kpis",
                {
                    "type": "kpi_update",
                    "data": kpis,
                    "timestamp": kpis.get("timestamp"),
                }
            )
            
    except Exception as e:
        logger.error(f"Error broadcasting realtime KPI updates: {str(e)}", exc_info=True)


@shared_task(name="real_estate.dashboard.publish_domain_event")
def publish_domain_event(event_type: str, payload: dict, user_id: int | None = None, group: str | None = None):
    """Publish a domain event to Channels groups for realtime UX and fan-out to analytics/CRM.

    - Sends to user room (user_{id}) if user_id provided
    - Sends to named group if provided (e.g., parcel_{id}, portal_broadcast)
    - Also emits a generic stream (events_stream) for any subscribers
    """
    try:
        channel_layer = get_channel_layer()
        if not channel_layer:
            logger.warning("Channel layer not configured; skipping event publish")
            return
        message = {"type": "domain_event", "event": event_type, "payload": payload}
        # Generic stream
        async_to_sync(channel_layer.group_send)("events_stream", message)
        # User room
        if user_id:
            async_to_sync(channel_layer.group_send)(f"user_{user_id}", message)
        # Named group
        if group:
            async_to_sync(channel_layer.group_send)(group, message)
        # TODO: fan-out to analytics/CRM/email as needed
    except Exception as e:
        logger.error(f"Error publishing domain event {event_type}: {e}", exc_info=True)