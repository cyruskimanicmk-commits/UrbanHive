"""
Event tracking API views.
"""
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework.throttling import ScopedRateThrottle
from core.services.event_service import EventService
from core.services.event_gateway_service import EventGatewayService


class EventTrackView(APIView):
    """Track an event."""
    permission_classes = [AllowAny]  # Public endpoint
    throttle_scope = "event_gateway"
    throttle_classes = [ScopedRateThrottle]
    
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


class EventGatewayIngestView(APIView):
    """
    Server-side event gateway ingress.

    Accepts normalized events with dedup_key and signature, writes to EventGatewayEvent,
    and fans out via outbox for downstream connectors (Meta/Google) with retries/DLQ.
    """

    permission_classes = [AllowAny]  # guarded by signature + rate limiting externally
    throttle_scope = "event_gateway"
    throttle_classes = [ScopedRateThrottle]

    def post(self, request):
        body = request.data or {}
        name = body.get("name")
        if not name:
            return Response({"error": "name is required"}, status=status.HTTP_400_BAD_REQUEST)

        dedup_key = body.get("dedup_key") or body.get("idempotency_key")
        if not dedup_key:
            return Response({"error": "dedup_key is required"}, status=status.HTTP_400_BAD_REQUEST)

        service = EventGatewayService()
        try:
            event = service.ingest_event(
                name=name,
                source=body.get("source", "web"),
                listing_id=body.get("listing_id"),
                lead_id=body.get("lead_id"),
                deal_id=body.get("deal_id"),
                location_id=body.get("location_id"),
                session_id=body.get("session_id", ""),
                payload=body.get("payload", {}),
                dedup_key=dedup_key,
                signature=request.headers.get("X-Signature", ""),
                raw_body=request.body,
            )
        except EventGatewayService.DuplicateEvent:
            return Response({"status": "duplicate", "dedup_key": dedup_key}, status=status.HTTP_200_OK)
        except EventGatewayService.InvalidSignature:
            return Response({"error": "invalid signature"}, status=status.HTTP_401_UNAUTHORIZED)

        return Response({"id": str(event.id), "status": "accepted", "dedup_key": dedup_key}, status=status.HTTP_201_CREATED)





