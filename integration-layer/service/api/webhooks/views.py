"""
Webhook receiver views.
"""
import hmac
import hashlib
import json
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from django.conf import settings
from django.core.cache import cache
from integration_queue.tasks import process_zoho_webhook_task


class ZohoWebhookView(APIView):
    """Zoho webhook receiver."""
    permission_classes = []  # Public endpoint
    
    def post(self, request):
        # Verify signature
        signature = request.META.get("HTTP_X_SIGNATURE", "")
        if not self._verify_signature(request.body, signature):
            return Response(
                {"error": "Invalid signature"},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        # Check idempotency
        idempotency_key = request.META.get("HTTP_X_IDEMPOTENCY_KEY", "")
        if idempotency_key:
            cache_key = f"webhook_idempotency:zoho:{idempotency_key}"
            if cache.get(cache_key):
                return Response({"status": "already_processed"})
            cache.set(cache_key, True, timeout=3600)  # 1 hour
        
        # Queue async task
        process_zoho_webhook_task.delay(json.dumps(request.data))
        
        return Response({"status": "accepted"}, status=status.HTTP_202_ACCEPTED)
    
    def _verify_signature(self, payload, signature):
        """Verify HMAC SHA256 signature."""
        secret = settings.WEBHOOK_SECRET_ZOHO
        if not secret:
            return False
        
        expected_signature = hmac.new(
            secret.encode(),
            payload,
            hashlib.sha256
        ).hexdigest()
        
        return hmac.compare_digest(expected_signature, signature)


class HubSpotWebhookView(APIView):
    """HubSpot webhook receiver."""
    permission_classes = []  # Public endpoint
    
    def post(self, request):
        # HubSpot uses different signature verification
        # Verify signature
        signature = request.META.get("HTTP_X_HUBSPOT_SIGNATURE_V3", "")
        if not self._verify_signature(request.body, signature):
            return Response(
                {"error": "Invalid signature"},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        # Check idempotency
        event_id = request.data.get("eventId")
        if event_id:
            cache_key = f"webhook_idempotency:hubspot:{event_id}"
            if cache.get(cache_key):
                return Response({"status": "already_processed"})
            cache.set(cache_key, True, timeout=3600)  # 1 hour
        
        # Queue async task
        from integration_queue.tasks import process_hubspot_webhook_task
        process_hubspot_webhook_task.delay(json.dumps(request.data))
        
        return Response({"status": "accepted"}, status=status.HTTP_202_ACCEPTED)
    
    def _verify_signature(self, payload, signature):
        """Verify HubSpot signature."""
        secret = getattr(settings, "WEBHOOK_SECRET_HUBSPOT", "")
        if not secret:
            return False
        
        import hmac
        import hashlib
        
        expected_signature = hmac.new(
            secret.encode(),
            payload,
            hashlib.sha256
        ).hexdigest()
        
        return hmac.compare_digest(expected_signature, signature)

