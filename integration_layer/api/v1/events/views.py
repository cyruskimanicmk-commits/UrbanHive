"""
Event tracking API views.
"""
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from core.services.event_service import EventService


class EventTrackView(APIView):
    """Track an event."""
    permission_classes = [AllowAny]  # Public endpoint
    
    def post(self, request):
        event_name = request.data.get("event_name")
        if not event_name:
            return Response(
                {"error": "event_name is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        event_service = EventService()
        event = event_service.track_event(
            event_name=event_name,
            event_type=request.data.get("event_type", "custom"),
            user_id=request.data.get("user_id"),
            session_id=request.data.get("session_id"),
            lead_id=request.data.get("lead_id"),
            properties=request.data.get("properties", {}),
            utm_params={
                "utm_source": request.data.get("utm_source", ""),
                "utm_medium": request.data.get("utm_medium", ""),
                "utm_campaign": request.data.get("utm_campaign", ""),
            },
            gclid=request.data.get("gclid"),
            fbclid=request.data.get("fbclid"),
            ip_address=self._get_client_ip(request),
            user_agent=request.META.get("HTTP_USER_AGENT", ""),
        )
        
        return Response(
            {"event_id": str(event.id), "status": "tracked"},
            status=status.HTTP_201_CREATED
        )
    
    def _get_client_ip(self, request):
        x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if x_forwarded_for:
            ip = x_forwarded_for.split(",")[0]
        else:
            ip = request.META.get("REMOTE_ADDR")
        return ip


