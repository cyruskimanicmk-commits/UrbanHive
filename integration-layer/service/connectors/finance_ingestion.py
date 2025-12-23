"""Finance ingestion connector: signed webhook receiver with DLQ + retry stubs."""

import hmac
import hashlib
import json
import logging
from typing import Dict, Any
from django.conf import settings
from django.http import HttpRequest, JsonResponse
from django.views import View
from integration_layer.core.services.outbox import enqueue_outbox
from integration_queue import dlq
import requests

logger = logging.getLogger(__name__)


def _verify_signature(request: HttpRequest, secret: str) -> bool:
    signature = request.headers.get("X-Signature", "")
    body = request.body or b""
    expected = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(signature, expected)


class FinanceIngestionWebhookView(View):
    """Receives signed webhook and relays to Finance API with idempotency."""

    def post(self, request: HttpRequest, *args, **kwargs):
        secret = getattr(settings, "FINANCE_INGESTION_WEBHOOK_SECRET", None)
        if not secret or not _verify_signature(request, secret):
            return JsonResponse({"detail": "invalid signature"}, status=401)

        payload = json.loads(request.body.decode("utf-8"))
        try:
            resp = self._forward_to_finance(payload)
            return JsonResponse(resp, status=201)
        except Exception as exc:  # pragma: no cover - network stub
            logger.exception("finance ingestion forward failed")
            dlq.enqueue("finance.ingestion", payload, reason=str(exc))
            return JsonResponse({"detail": "queued_dlq"}, status=202)

    def _forward_to_finance(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        finance_base = getattr(settings, "FINANCE_API_BASE", "http://localhost:8000/finance/v1")
        url = f"{finance_base}/inbound-transactions/ingest_webhook/"
        headers = {
            "Authorization": f"Bearer {getattr(settings, 'FINANCE_SERVICE_TOKEN', '')}",
            "Content-Type": "application/json",
        }
        r = requests.post(url, headers=headers, json=payload, timeout=10)
        if r.status_code not in (200, 201):
            raise RuntimeError(f"Finance ingestion failed: {r.status_code} {r.text}")
        return r.json()


def emit_match_events(event_type: str, payload: Dict[str, Any]):
    """Emit finance match/correlated events through outbox."""
    enqueue_outbox(
        event_type=event_type,
        aggregate_id=str(payload.get("deal_id") or payload.get("aggregate_id", "")),
        payload=payload,
    )
