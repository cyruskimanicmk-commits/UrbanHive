"""Webhook service for sending outbound webhooks."""
import json
import logging
import requests
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)


class WebhookService:
    """Service for sending outbound webhooks to external systems."""

    @staticmethod
    def send_webhook(event_type: str, payload: dict, webhook_url: str = None, secret: str = None):
        """
        Send a webhook to an external system.

        Args:
            event_type: Type of event being sent
            payload: Event payload data
            webhook_url: URL to send webhook to (optional, uses settings if not provided)
            secret: Secret for HMAC signature (optional, uses settings if not provided)
        """
        if not webhook_url:
            webhook_url = getattr(settings, 'WEBHOOK_OUTBOUND_URL', None)
        if not webhook_url:
            logger.warning(f"No webhook URL configured for event {event_type}")
            return

        if not secret:
            secret = getattr(settings, 'WEBHOOK_OUTBOUND_SECRET', None)

        # Prepare payload
        webhook_payload = {
            "event_type": event_type,
            "timestamp": payload.get("emitted_at"),
            "data": payload.get("data", {}),
        }

        headers = {
            "Content-Type": "application/json",
            "User-Agent": "UrbanHive-Webhook/1.0",
        }

        # Add HMAC signature if secret is configured
        if secret:
            import hmac
            import hashlib
            import base64

            payload_str = json.dumps(webhook_payload, sort_keys=True)
            signature = hmac.new(
                secret.encode(),
                payload_str.encode(),
                hashlib.sha256
            ).hexdigest()

            headers["X-Signature"] = signature
            headers["X-Idempotency-Key"] = payload.get("idempotency_key", "")

        try:
            response = requests.post(
                webhook_url,
                json=webhook_payload,
                headers=headers,
                timeout=30
            )

            if response.status_code in [200, 201, 202]:
                logger.info(f"Webhook sent successfully for {event_type}")
            else:
                logger.error(f"Webhook failed for {event_type}: {response.status_code} - {response.text}")

        except requests.RequestException as e:
            logger.error(f"Webhook request failed for {event_type}: {str(e)}")

    @staticmethod
    def send_finance_event_webhook(event_type: str, payload: dict):
        """
        Send webhook for finance-related events.

        Uses FINANCE_WEBHOOK_URL and FINANCE_WEBHOOK_SECRET from settings.
        """
        webhook_url = getattr(settings, 'FINANCE_WEBHOOK_URL', None)
        secret = getattr(settings, 'FINANCE_WEBHOOK_SECRET', None)

        WebhookService.send_webhook(event_type, payload, webhook_url, secret)

    @staticmethod
    def send_rems_finance_event(event_type: str, payload: dict):
        """
        Forward finance events to REMS service webhook endpoint.

        Uses REMS_FINANCE_WEBHOOK_URL and REMS_FINANCE_WEBHOOK_SECRET env vars.
        """
        webhook_url = getattr(settings, 'REMS_FINANCE_WEBHOOK_URL', None)
        secret = getattr(settings, 'REMS_FINANCE_WEBHOOK_SECRET', None)
        WebhookService.send_webhook(event_type, payload, webhook_url, secret)
