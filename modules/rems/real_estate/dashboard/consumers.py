"""
WebSocket consumers for real-time dashboard updates.
"""
import json
import logging
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth import get_user_model

logger = logging.getLogger(__name__)

User = get_user_model()


class KPIConsumer(AsyncWebsocketConsumer):
    """
    WebSocket consumer for streaming real-time KPI updates.
    
    Handles:
    - Connection/disconnection
    - Joining/leaving dashboard groups
    - Broadcasting KPI updates
    """
    
    async def connect(self):
        """Handle WebSocket connection."""
        # Get user from scope (if authenticated)
        self.user = self.scope.get("user")
        self.group_name = "dashboard_kpis"
        self.dynamic_groups = set()
        
        # Join dashboard group
        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name
        )
        
        await self.accept()
        
        logger.info(f"WebSocket connected: {self.channel_name}, User: {self.user}")
        
        # Send initial KPI data on connection
        await self.send_initial_kpis()
    
    async def disconnect(self, close_code):
        """Handle WebSocket disconnection."""
        # Leave dashboard group
        await self.channel_layer.group_discard(
            self.group_name,
            self.channel_name
        )
        
        logger.info(f"WebSocket disconnected: {self.channel_name}, Code: {close_code}")
    
    async def receive(self, text_data):
        """Handle messages received from WebSocket."""
        try:
            data = json.loads(text_data)
            message_type = data.get("type")
            
            if message_type == "subscribe":
                # KPI filter subscription
                await self.handle_subscribe(data)
            elif message_type == "join_groups":
                # Join dynamic groups: ["user_123", "parcel_45", "booking_67"]
                await self.join_groups(data.get("groups", []))
            elif message_type == "leave_groups":
                await self.leave_groups(data.get("groups", []))
            elif message_type == "ping":
                # Keep-alive ping
                await self.send(text_data=json.dumps({
                    "type": "pong",
                    "timestamp": data.get("timestamp"),
                }))
            else:
                logger.warning(f"Unknown message type: {message_type}")
                
        except json.JSONDecodeError:
            logger.error(f"Invalid JSON received: {text_data}")
        except Exception as e:
            logger.error(f"Error handling WebSocket message: {str(e)}", exc_info=True)
    
    async def handle_subscribe(self, data):
        """Handle subscription to specific KPIs."""
        kpis = data.get("kpis", [])
        # Store subscribed KPIs (could be used for filtering)
        self.subscribed_kpis = kpis
        logger.info(f"Client subscribed to KPIs: {kpis}")
        
        # Send initial data for subscribed KPIs
        await self.send_initial_kpis(kpis)
    
    async def send_initial_kpis(self, kpi_types=None):
        """Send initial KPI data when client connects."""
        from dashboard.services import calculate_realtime_kpis
        
        try:
            kpis = await database_sync_to_async(calculate_realtime_kpis)()
            
            # Filter by subscribed KPIs if specified
            if kpi_types:
                kpis = {k: v for k, v in kpis.items() if k in kpi_types}
            
            await self.send(text_data=json.dumps({
                "type": "kpi_update",
                "data": kpis,
                "timestamp": kpis.get("timestamp"),
            }))
        except Exception as e:
            logger.error(f"Error sending initial KPIs: {str(e)}", exc_info=True)
    
    async def kpi_update(self, event):
        """
        Handler for KPI update events from channel layer.
        Receives broadcasted KPI updates and sends to WebSocket.
        """
        try:
            # Send message to WebSocket
            await self.send(text_data=json.dumps({
                "type": "kpi_update",
                "data": event["data"],
                "timestamp": event.get("timestamp"),
            }))
        except Exception as e:
            logger.error(f"Error sending KPI update to WebSocket: {str(e)}", exc_info=True)

    async def domain_event(self, event):
        """Forward domain events to the client."""
        try:
            await self.send(text_data=json.dumps({
                "type": "domain_event",
                "event": event.get("event"),
                "payload": event.get("payload", {}),
            }))
        except Exception as e:
            logger.error(f"Error sending domain_event: {e}", exc_info=True)

    async def join_groups(self, groups):
        for grp in groups or []:
            await self.channel_layer.group_add(grp, self.channel_name)
            self.dynamic_groups.add(grp)

    async def leave_groups(self, groups):
        for grp in groups or []:
            await self.channel_layer.group_discard(grp, self.channel_name)
            self.dynamic_groups.discard(grp)

